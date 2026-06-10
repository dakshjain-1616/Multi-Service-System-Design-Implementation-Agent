# Multi-Service System Design & Implementation Agent

> Built autonomously using **[NEO](https://heyneo.com)** — Your Autonomous AI Engineering Agent
>
> [![VS Code Extension](https://img.shields.io/badge/VS%20Code-NEO%20Extension-007ACC?logo=visualstudiocode&logoColor=white)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)  [![Cursor Extension](https://img.shields.io/badge/Cursor-NEO%20Extension-000000?logo=cursor&logoColor=white)](https://marketplace.cursorapi.com/items/?itemName=NeoResearchInc.heyneo)  [![NEO MCP](https://img.shields.io/badge/NEO-MCP%20Docs-8B5CF6?logo=bookstack&logoColor=white)](https://docs.heyneo.com/neo-mcp)
>
> [![Open in VS Code](https://img.shields.io/badge/Open%20in-VS%20Code-007ACC?logo=visualstudiocode)](https://vscode.dev/)
> [![Open in Cursor](https://img.shields.io/badge/Open%20in-Cursor-000000?logo=cursor)](https://cursor.sh/)

Transform a plain product idea into a complete, multi-service architecture with generated code scaffolding — powered by Claude claude-sonnet-4-20250514. Enter a description like "collaborative document editor" and the platform produces a comprehensive system design, lets you review and edit it, then generates full service scaffoldings in parallel with live streaming progress.

---

## What This Platform Does

You describe a product in a sentence or two. Claude analyzes that description and produces a structured system design covering microservices, API contracts, database schemas, an infrastructure plan, security considerations, and integration patterns between services. That design lands in your browser in a collapsible review UI where you can edit any section inline — no round-trips, just direct modification in the text areas.

Once you approve the design, the backend fans out parallel Claude calls, one per service, each generating a full scaffold: entrypoint module, models, routes, Dockerfile, requirements, and a test file. Progress streams back to your browser via Server-Sent Events so you watch the generation happen in real time. When everything is ready, a file tree explorer lets you browse every generated file with syntax highlighting and download the whole project as a ZIP.

---

## Architecture

```mermaid
flowchart TB
    subgraph Browser["Browser (React + Tailwind)"]
        A[IdeaInput] -->|POST /api/design| B[DesignReview]
        B -->|POST /api/design/approve| C[ProgressStream]
        C -->|GET /api/stream SSE| C
        C -->|complete| D[ProjectExplorer]
    end

    subgraph Backend["FastAPI Backend (Python 3.11+)"]
        E[main.py — 9 endpoints]
        F[design_generator.py]
        G[impl_generator.py]
        H[(SQLite via SQLAlchemy)]
    end

    subgraph Claude["Anthropic API"]
        I[claude-sonnet-4-20250514]
    end

    Browser -->|HTTP / SSE| E
    E --> F
    E --> G
    F --> I
    G -->|asyncio.gather — parallel| I
    E <--> H
```

The backend exposes nine REST endpoints plus one SSE stream. Design generation and implementation generation both go through the Anthropic SDK using `AsyncAnthropic`, allowing non-blocking I/O while Claude processes requests. The parallel implementation step uses `asyncio.gather` to fan out all service scaffold requests simultaneously — a 5-service design runs all 5 Claude calls at once rather than sequentially.

SQLAlchemy manages three tables: `projects` (top-level container), `designs` (the JSON design artifact), and `generated_files` (each scaffold file content). The database initializes automatically on startup and uses SQLite for zero-config operation.

---

## Prerequisites

- Python 3.11 or newer
- Node.js 18 or newer (for the frontend)
- An Anthropic API key from [console.anthropic.com](https://console.anthropic.com/)

---

## Getting Started

### Set Up the Environment

Copy the example environment file and add your API key:

```bash
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### Run the Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

The API starts at `http://localhost:8000`. The OpenAPI docs are available at `http://localhost:8000/docs`.

### Run the Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The UI opens at `http://localhost:5173`. The Vite dev server proxies API requests to the backend automatically.

### Run with Docker (Production Mode)

```bash
cp .env.example .env
# Set ANTHROPIC_API_KEY in .env
docker compose up --build
```

Docker Compose builds the Python backend into a slim container on port 8000 and the React frontend into an Nginx container on port 5173. The backend has a healthcheck that gates the frontend startup.

---

## Running Tests

```bash
cd backend && python -m pytest tests/ -v
```

17 tests — design generation, implementation generation, schema validation, error handling. Runs in under a second.

---

## API Reference

The backend exposes these endpoints:

| Method | Path | What it does |
|--------|------|--------------|
| POST | `/api/design` | Submit a product idea, receive a structured JSON design |
| POST | `/api/design/approve` | Approve the design or request regeneration with edits |
| POST | `/api/generate` | Trigger parallel service scaffold generation |
| GET | `/api/projects` | List all projects |
| GET | `/api/projects/{id}` | Fetch a project with its design |
| GET | `/api/stream/{project_id}` | SSE stream — receive live generation progress events |
| GET | `/api/projects/{id}/files` | List all generated files for a project |
| GET | `/api/files/{id}` | Retrieve a single file's content |
| GET | `/health` | Health check |

All endpoints return proper HTTP status codes. Claude API errors (rate limits, invalid keys, network failures) are caught and surfaced as structured JSON error responses rather than 500s.

---

## Project Structure

```
multi-service-system-design/
├── backend/
│   ├── main.py                   # FastAPI app, all 9 endpoints
│   ├── models.py                 # Project, Design, GeneratedFile ORM models
│   ├── schemas.py                # Pydantic request/response validation
│   ├── database.py               # SQLAlchemy engine, session, init_db()
│   ├── services/
│   │   ├── design_generator.py   # Claude integration — idea → JSON design
│   │   └── impl_generator.py     # Claude integration — parallel code generation
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests/
│       ├── test_design.py        # 9 design generator tests
│       └── test_impl.py          # 8 implementation generator tests
├── frontend/
│   ├── src/
│   │   ├── App.tsx               # Page flow: input → review → generating → explore
│   │   ├── components/
│   │   │   ├── IdeaInput.tsx     # Product idea text area
│   │   │   ├── DesignReview.tsx  # Collapsible sections, inline editing
│   │   │   ├── ProgressStream.tsx # SSE real-time progress display
│   │   │   └── ProjectExplorer.tsx # File tree, syntax highlighting, ZIP download
│   │   ├── api/client.ts         # Typed fetch wrappers for all endpoints
│   │   └── types/index.ts        # TypeScript interfaces matching backend schemas
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
└── .env.example
```

---

## Key Design Decisions

**Parallel generation with asyncio.gather** — When the user approves a design, the implementation generator extracts the list of services and launches all Claude calls simultaneously using `asyncio.gather`. This means a 4-service design takes roughly as long as generating one service, not four.

**SSE for live progress** — Rather than polling, the frontend opens a persistent SSE connection to `/api/stream/{project_id}`. The backend emits an event for each service as it completes generation, giving users immediate feedback without page refreshes or polling overhead.

**Inline design editing** — The DesignReview component renders each section of the Claude-generated design in a `<textarea>` so users can directly modify architecture decisions before committing. The edited design is sent back on approve/regenerate, keeping the feedback loop tight.

**No hardcoded keys** — The Anthropic API key is read exclusively from the `ANTHROPIC_API_KEY` environment variable. The `.env.example` file contains a placeholder. Neither the key nor any credentials appear anywhere in the source code.

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Your Anthropic API key |
| `DATABASE_URL` | No | SQLite path (defaults to `sqlite:///./projects.db`) |
| `VITE_API_BASE` | No | Frontend API base URL (defaults to `http://localhost:8000/api`) |

---

## Verified Results

The backend ships with 17 tests covering design generation, implementation generation, schema validation, error handling, and markdown fence stripping from model responses. All Claude API calls are mocked, so the suite runs in under a second. The frontend builds cleanly to a 164 KB JS bundle.

**AI-powered design generation (DeepSeek V4 Flash via OpenRouter):** We gave the system the prompt: *"A real-time collaborative code review platform where AI agents annotate pull requests, track review cycles, and auto-approve low-risk changes."* The model produced a complete microservices architecture with six services — api-gateway, auth-service, pr-service, ai-service, real-time-service, and notification-service — each with a defined framework, API endpoints, and database tables. The data flow traced the full path from a developer push through webhook ingestion, PR record creation, AI annotation, and real-time broadcast to reviewers. Security considerations included TLS 1.3, OAuth 2.0 with JWT session tokens, and webhook secret verification. The output is structured JSON ready to feed directly into the implementation generator.