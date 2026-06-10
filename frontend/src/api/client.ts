/**
 * API client for the Multi-Service System Design Agent backend.
 */

import type { Project, SystemDesign, GeneratedFile, ApiError } from '../types';

const API_BASE = '/api';

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = await response.json() as { detail?: unknown };
      if (typeof errBody.detail === 'string') {
        detail = errBody.detail || detail;
      } else if (Array.isArray(errBody.detail)) {
        // FastAPI validation errors: detail is an array of {loc, msg, type}
        detail = errBody.detail
          .map((e: { loc?: unknown[]; msg?: string }) =>
            e.loc ? `${(e.loc as unknown[]).join('.')}: ${e.msg ?? ''}` : (e.msg ?? String(e))
          )
          .join('; ');
      }
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

/** Submit a product idea and get a generated system design. */
export async function createDesign(
  productIdea: string
): Promise<{ project_id: number; design: SystemDesign; message: string }> {
  const res = await fetch(`${API_BASE}/design`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_idea: productIdea }),
  });
  return handleResponse(res);
}

/** Approve or regenerate a design. */
export async function approveOrRegenDesign(
  projectId: number,
  action: 'approve' | 'regen',
  design?: SystemDesign
): Promise<{ project_id: number; status: string; message: string }> {
  const res = await fetch(`${API_BASE}/design/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      action,
      design: design || null,
    }),
  });
  return handleResponse(res);
}

/** Trigger code generation for all services in a design. */
export async function generateCode(
  projectId: number
): Promise<{ project_id: number; files_count: number; message: string }> {
  const res = await fetch(`${API_BASE}/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_id: projectId }),
  });
  return handleResponse(res);
}

/** Fetch a project by ID. */
export async function getProject(projectId: number): Promise<Project> {
  const res = await fetch(`${API_BASE}/projects/${projectId}`);
  return handleResponse(res);
}

/** List all projects. */
export async function listProjects(): Promise<{ projects: Project[] }> {
  const res = await fetch(`${API_BASE}/projects`);
  return handleResponse(res);
}

/** List generated files for a project. */
export async function listProjectFiles(
  projectId: number
): Promise<{ files: GeneratedFile[] }> {
  const res = await fetch(`${API_BASE}/projects/${projectId}/files`);
  return handleResponse(res);
}

/** Get a single generated file by ID. */
export async function getFile(fileId: number): Promise<GeneratedFile> {
  const res = await fetch(`${API_BASE}/files/${fileId}`);
  return handleResponse(res);
}

/**
 * Create an SSE stream connection for real-time progress updates.
 * Returns an EventSource that emits 'status', 'progress', 'complete',
 * 'error', and 'ping' events.
 */
export function streamProgress(
  projectId: number
): EventSource {
  return new EventSource(`${API_BASE}/stream/${projectId}`);
}