"""FastAPI main application with all endpoints."""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.database import get_db, init_db
from backend.models import Project, Design, GeneratedFile
from backend.schemas import (
    DesignRequest,
    DesignResponse,
    ApproveRequest,
    ApproveResponse,
    GenerateRequest,
    GenerateResponse,
    ProjectResponse,
    ProjectListResponse,
    FileResponse,
    FileListResponse,
)
from backend.services.design_generator import generate_design
from backend.services.impl_generator import generate_service_impl


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown logic."""
    init_db()
    yield


app = FastAPI(
    title="Multi-Service System Design Agent",
    description="AI-powered system design and code generation platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://frontend:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Stream manager — shared event bus for SSE progress
# ---------------------------------------------------------------------------
_project_streams: dict[int, list[asyncio.Queue]] = {}


async def _broadcast(project_id: int, event: str, data: object):
    """Push an SSE event to all subscribers for a given project."""
    payload = {"event": event, "data": data}
    queues = _project_streams.get(project_id, [])
    dead: list[asyncio.Queue] = []
    for q in queues:
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            dead.append(q)
    for q in dead:
        queues.remove(q)
    if project_id in _project_streams and not _project_streams[project_id]:
        del _project_streams[project_id]


async def _subscribe(project_id: int) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=128)
    _project_streams.setdefault(project_id, []).append(q)
    return q


def _unsubscribe(project_id: int, q: asyncio.Queue):
    queues = _project_streams.get(project_id, [])
    if q in queues:
        queues.remove(q)
    if project_id in _project_streams and not _project_streams[project_id]:
        del _project_streams[project_id]


async def _progress_callback(project_id: int):
    """Return a callable that broadcasts progress messages."""

    async def callback(message: str):
        await _broadcast(project_id, "progress", {"message": message})

    return callback


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _project_to_response(p: Project) -> ProjectResponse:
    return ProjectResponse(
        id=p.id,
        title=p.title,
        product_idea=p.product_idea,
        design_json=p.design_json,
        design_approved=bool(p.design_approved),
        status=p.status,
        created_at=p.created_at.isoformat() if p.created_at else "",
        updated_at=p.updated_at.isoformat() if p.updated_at else "",
    )


def _get_project_or_404(project_id: int, db: Session) -> Project:
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return proj


# ---------------------------------------------------------------------------
# POST /api/design — generate a system design from a product idea
# ---------------------------------------------------------------------------
@app.post("/api/design", response_model=DesignResponse, status_code=201)
async def create_design(req: DesignRequest, db: Session = Depends(get_db)):
    """Submit a product idea and get a generated system design."""
    if not req.product_idea.strip():
        raise HTTPException(status_code=400, detail="Product idea cannot be empty")

    # Create project record
    project = Project(
        title=req.product_idea[:50],
        product_idea=req.product_idea,
        status="idea_submitted",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    try:
        # Update status
        project.status = "generating_design"
        db.commit()

        # Call Claude
        design = await generate_design(req.product_idea)

        # Store design
        project.design_json = design
        project.status = "design_generated"
        project.title = design.get("title", project.title)

        # Save design version
        design_record = Design(
            project_id=project.id,
            design_data=design,
            version=1,
            approved=0,
        )
        db.add(design_record)
        db.commit()
        db.refresh(project)

        return DesignResponse(
            project_id=project.id,
            design=design,
            message="Design generated successfully",
        )

    except ValueError as e:
        db.rollback()
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        db.rollback()
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=502, detail=f"AI service error: {e}")
    except Exception as e:
        db.rollback()
        project.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Unexpected error: {e}")


# ---------------------------------------------------------------------------
# POST /api/design/approve — approve or request regeneration of a design
# ---------------------------------------------------------------------------
@app.post("/api/design/approve", response_model=ApproveResponse)
async def approve_or_regen_design(req: ApproveRequest, db: Session = Depends(get_db)):
    """Approve the current design or request regeneration with edits."""
    project = _get_project_or_404(req.project_id, db)

    if req.action == "approve":
        project.design_approved = 1
        project.status = "design_approved"

        # Mark latest design as approved
        latest_design = (
            db.query(Design)
            .filter(Design.project_id == req.project_id)
            .order_by(Design.version.desc())
            .first()
        )
        if latest_design:
            latest_design.approved = 1

        db.commit()
        return ApproveResponse(
            project_id=req.project_id,
            status="approved",
            message="Design approved — ready for code generation",
        )

    elif req.action == "regen":
        if not req.design:
            raise HTTPException(status_code=400, detail="Design data required for regeneration")

        project.design_json = req.design
        project.design_approved = 0
        project.status = "design_generated"

        # Save new design version
        latest = (
            db.query(Design)
            .filter(Design.project_id == req.project_id)
            .order_by(Design.version.desc())
            .first()
        )
        new_version = (latest.version + 1) if latest else 1
        design_record = Design(
            project_id=req.project_id,
            design_data=req.design,
            version=new_version,
            approved=0,
        )
        db.add(design_record)
        db.commit()

        return ApproveResponse(
            project_id=req.project_id,
            status="regenerated",
            message="Design updated — awaiting approval",
        )

    raise HTTPException(status_code=400, detail="Invalid action. Use 'approve' or 'regen'.")


# ---------------------------------------------------------------------------
# POST /api/generate — generate implementation code for all services
# ---------------------------------------------------------------------------
@app.post("/api/generate", response_model=GenerateResponse)
async def generate_code(req: GenerateRequest, db: Session = Depends(get_db)):
    """Generate implementation code for all services in the design."""
    project = _get_project_or_404(req.project_id, db)

    if not project.design_approved:
        raise HTTPException(status_code=400, detail="Design must be approved before code generation")

    if not project.design_json:
        raise HTTPException(status_code=400, detail="No design found for this project")

    services = project.design_json.get("services", [])
    if not services:
        raise HTTPException(status_code=400, detail="No services found in the design")

    project.status = "generating"
    db.commit()

    await _broadcast(req.project_id, "status", {"message": f"Starting code generation for {len(services)} services..."})

    progress = await _progress_callback(req.project_id)
    total_files = 0

    try:
        # Generate code for each service in parallel BEFORE deleting old files
        tasks = []
        for svc in services:
            svc_name = svc.get("name", "unknown-service")
            task = generate_service_impl(
                service_name=svc_name,
                service_def=svc,
                full_design=project.design_json,
                on_progress=progress,
            )
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Check whether at least some results succeeded before touching existing data
        successful_results = [
            (svc, result)
            for svc, result in zip(services, results)
            if not isinstance(result, Exception)
        ]
        failed_results = [
            (svc, result)
            for svc, result in zip(services, results)
            if isinstance(result, Exception)
        ]

        for svc, result in failed_results:
            await _broadcast(
                req.project_id,
                "error",
                {"message": f"Failed to generate {svc.get('name')}: {result}"},
            )

        if not successful_results:
            # All services failed — leave existing files intact, mark failed
            project.status = "failed"
            db.commit()
            raise HTTPException(
                status_code=500,
                detail="Code generation failed for all services; existing files preserved.",
            )

        # At least one service succeeded — now safely replace old files
        db.query(GeneratedFile).filter(GeneratedFile.project_id == req.project_id).delete()

        for svc, result in successful_results:
            svc_name = svc.get("name", "unknown-service")
            for file_data in result:
                gf = GeneratedFile(
                    project_id=req.project_id,
                    service_name=svc_name,
                    file_path=file_data["file_path"],
                    content=file_data["content"],
                    language=file_data.get("language", ""),
                )
                db.add(gf)
                total_files += 1

        db.commit()

        project.status = "completed"
        db.commit()

        await _broadcast(
            req.project_id,
            "complete",
            {"message": f"Generated {total_files} files across {len(services)} services"},
        )

        return GenerateResponse(
            project_id=req.project_id,
            files_count=total_files,
            message=f"Generated {total_files} files successfully",
        )

    except Exception as e:
        db.rollback()
        project.status = "failed"
        db.commit()
        await _broadcast(req.project_id, "error", {"message": str(e)})
        raise HTTPException(status_code=500, detail=f"Code generation failed: {e}")


# ---------------------------------------------------------------------------
# GET /api/projects/{project_id} — get project details
# ---------------------------------------------------------------------------
@app.get("/api/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    """Fetch a project by ID."""
    project = _get_project_or_404(project_id, db)
    return _project_to_response(project)


# ---------------------------------------------------------------------------
# GET /api/stream/{project_id} — SSE endpoint for real-time progress
# ---------------------------------------------------------------------------
@app.get("/api/stream/{project_id}")
async def stream_progress(project_id: int):
    """Server-Sent Events endpoint for real-time progress updates."""
    # Perform the DB lookup in a short-lived session, then release it
    # before entering the long-lived SSE loop.
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        _get_project_or_404(project_id, db)
    finally:
        db.close()

    queue = await _subscribe(project_id)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            # Send initial connection event
            yield f"event: connected\ndata: {json.dumps({'message': 'Connected'})}\n\n"
            while True:
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=30.0)
                    event = payload["event"]
                    data = json.dumps(payload["data"])
                    yield f"event: {event}\ndata: {data}\n\n"
                except asyncio.TimeoutError:
                    # Send keepalive
                    yield f"event: ping\ndata: {json.dumps({})}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            _unsubscribe(project_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# GET /api/projects/{project_id}/files — list generated files
# ---------------------------------------------------------------------------
@app.get("/api/projects/{project_id}/files", response_model=FileListResponse)
def list_project_files(project_id: int, db: Session = Depends(get_db)):
    """List all generated files for a project."""
    _get_project_or_404(project_id, db)
    files = (
        db.query(GeneratedFile)
        .filter(GeneratedFile.project_id == project_id)
        .order_by(GeneratedFile.service_name, GeneratedFile.file_path)
        .all()
    )
    return FileListResponse(
        files=[
            FileResponse(
                id=f.id,
                project_id=f.project_id,
                service_name=f.service_name,
                file_path=f.file_path,
                content=f.content,
                language=f.language,
            )
            for f in files
        ]
    )


# ---------------------------------------------------------------------------
# GET /api/files/{file_id} — get a single generated file
# ---------------------------------------------------------------------------
@app.get("/api/files/{file_id}", response_model=FileResponse)
def get_file(file_id: int, db: Session = Depends(get_db)):
    """Get a single generated file by ID."""
    file_record = db.query(GeneratedFile).filter(GeneratedFile.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=404, detail=f"File {file_id} not found")
    return FileResponse(
        id=file_record.id,
        project_id=file_record.project_id,
        service_name=file_record.service_name,
        file_path=file_record.file_path,
        content=file_record.content,
        language=file_record.language,
    )


# ---------------------------------------------------------------------------
# GET /api/projects — list all projects
# ---------------------------------------------------------------------------
@app.get("/api/projects", response_model=ProjectListResponse)
def list_projects(db: Session = Depends(get_db)):
    """List all projects."""
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return {"projects": [_project_to_response(p) for p in projects]}


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)