import type { JobRecord, LanguageMode } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

export interface CreateJobInput {
  file: File;
  languageMode: LanguageMode;
  asrProvider: string;
  llmProvider: string;
  glossary: string;
  outputStyle: string;
}

export async function listJobs(): Promise<JobRecord[]> {
  const response = await fetch(`${API_BASE}/api/jobs`);
  if (!response.ok) throw new Error("Failed to load jobs");
  return response.json();
}

export async function getJob(id: string): Promise<JobRecord> {
  const response = await fetch(`${API_BASE}/api/jobs/${id}`);
  if (!response.ok) throw new Error("Failed to load job");
  return response.json();
}

export async function createJob(input: CreateJobInput): Promise<JobRecord> {
  const form = new FormData();
  form.append("file", input.file);
  form.append("language_mode", input.languageMode);
  form.append("asr_provider", input.asrProvider);
  form.append("llm_provider", input.llmProvider);
  form.append("glossary", input.glossary);
  form.append("output_style", input.outputStyle);
  const response = await fetch(`${API_BASE}/api/jobs`, {
    method: "POST",
    body: form
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export function exportUrl(
  jobId: string,
  kind: "article.md" | "transcript.txt" | "frame-script.md"
): string {
  return `${API_BASE}/api/jobs/${jobId}/export/${kind}`;
}
