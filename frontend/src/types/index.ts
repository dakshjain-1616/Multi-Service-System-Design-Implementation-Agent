/** TypeScript type definitions for the Multi-Service System Design Agent. */

export interface Architecture {
  pattern: string;
  description: string;
}

export interface ApiEndpoint {
  method: string;
  path: string;
  description: string;
}

export interface ServiceDef {
  name: string;
  description: string;
  language: string;
  framework: string;
  dependencies: string[];
  api_endpoints: ApiEndpoint[];
  database_tables: string[];
  external_integrations: string[];
}

export interface Deployment {
  containerization: string;
  orchestration: string;
  ci_cd: string;
}

export interface SystemDesign {
  title: string;
  overview: string;
  architecture: Architecture;
  services: ServiceDef[];
  data_flow: string;
  deployment: Deployment;
  api_gateway: string;
  security: string[];
  scalability: string;
}

export interface Project {
  id: number;
  title: string;
  product_idea: string;
  design_json: SystemDesign | null;
  design_approved: boolean;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface GeneratedFile {
  id: number;
  project_id: number;
  service_name: string;
  file_path: string;
  content: string;
  language: string;
}

export interface SSEEvent {
  event: string;
  data: Record<string, unknown>;
}

export interface StatusMessage {
  type: 'status' | 'progress' | 'complete' | 'error';
  message: string;
  data?: Record<string, unknown>;
}

export interface ApiError {
  detail: string | Array<{ loc: string[]; msg: string; type: string }>;
}