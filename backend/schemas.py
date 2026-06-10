"""Pydantic request/response schemas."""

from typing import Any
from pydantic import BaseModel, Field


class DesignRequest(BaseModel):
    product_idea: str = Field(..., min_length=1, description="The product idea to generate a design for")


class DesignResponse(BaseModel):
    project_id: int
    design: dict[str, Any]
    message: str = "Design generated successfully"


class ApproveRequest(BaseModel):
    project_id: int
    design: dict[str, Any] | None = None
    action: str = "approve"  # "approve" or "regen"


class ApproveResponse(BaseModel):
    project_id: int
    status: str
    message: str


class GenerateRequest(BaseModel):
    project_id: int


class GenerateResponse(BaseModel):
    project_id: int
    files_count: int
    message: str


class ProjectResponse(BaseModel):
    id: int
    title: str
    product_idea: str
    design_json: dict[str, Any] | None = None
    design_approved: bool
    status: str
    created_at: str
    updated_at: str


class ProjectListResponse(BaseModel):
    projects: list[ProjectResponse]


class FileResponse(BaseModel):
    id: int
    project_id: int
    service_name: str
    file_path: str
    content: str
    language: str


class FileListResponse(BaseModel):
    files: list[FileResponse]


class ErrorResponse(BaseModel):
    detail: str


class StatusMessage(BaseModel):
    type: str = "status"  # "status", "progress", "complete", "error"
    message: str
    data: dict[str, Any] | None = None