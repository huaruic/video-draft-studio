export type JobStatus = "pending" | "running" | "completed" | "failed";
export type LanguageMode = "zh" | "en" | "auto";

export interface DraftResult {
  title: string;
  summary: string;
  transcript: string;
  cleaned_transcript: string;
  article: string;
  frame_script: string;
}

export interface JobRecord {
  id: string;
  filename: string;
  status: JobStatus;
  progress: number;
  step: string;
  language_mode: LanguageMode;
  asr_provider: string;
  llm_provider: string;
  error: string | null;
  result: DraftResult | null;
  created_at: string;
  updated_at: string;
}
