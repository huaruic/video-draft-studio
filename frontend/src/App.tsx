import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Captions,
  Clipboard,
  Download,
  FileText,
  Film,
  Languages,
  Loader2,
  Mic2,
  PlaySquare,
  RefreshCw,
  UploadCloud
} from "lucide-react";
import { createJob, exportUrl, getJob, listJobs } from "./api";
import type { JobRecord, LanguageMode } from "./types";

const languageOptions: Array<{ value: LanguageMode; label: string; hint: string }> = [
  { value: "zh", label: "中文为主", hint: "保留英文术语" },
  { value: "auto", label: "自动检测", hint: "适合不确定语种" },
  { value: "en", label: "英文为主", hint: "英文材料优先" }
];

const tabs = [
  { key: "article", label: "文章稿" },
  { key: "frame", label: "逐帧稿" },
  { key: "cleaned", label: "整理稿" },
  { key: "transcript", label: "逐字稿" }
] as const;

type TabKey = (typeof tabs)[number]["key"];

export function App() {
  const [jobs, setJobs] = useState<JobRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [languageMode, setLanguageMode] = useState<LanguageMode>("zh");
  const [asrProvider, setAsrProvider] = useState("qwen");
  const [llmProvider, setLlmProvider] = useState("qwen_instruct");
  const [glossary, setGlossary] = useState("Qwen, ASR, LLM, workflow");
  const [outputStyle, setOutputStyle] = useState("platform_article");
  const [activeTab, setActiveTab] = useState<TabKey>("article");
  const [isUploading, setIsUploading] = useState(false);
  const [notice, setNotice] = useState("");

  const selectedJob = useMemo(
    () => jobs.find((job) => job.id === selectedId) ?? jobs[0] ?? null,
    [jobs, selectedId]
  );

  const refreshJobs = useCallback(async () => {
    const nextJobs = await listJobs();
    setJobs(nextJobs);
    if (!selectedId && nextJobs.length > 0) setSelectedId(nextJobs[0].id);
  }, [selectedId]);

  useEffect(() => {
    refreshJobs().catch(() => setNotice("后端暂未连接，确认 FastAPI 服务已启动。"));
  }, [refreshJobs]);

  useEffect(() => {
    const hasActiveJob = jobs.some((job) => job.status === "pending" || job.status === "running");
    if (!hasActiveJob) return;
    const timer = window.setInterval(async () => {
      const updated = await Promise.all(jobs.map((job) => getJob(job.id).catch(() => job)));
      setJobs(updated.sort((a, b) => b.created_at.localeCompare(a.created_at)));
    }, 1200);
    return () => window.clearInterval(timer);
  }, [jobs]);

  async function handleFiles(files: FileList | null) {
    const file = files?.[0];
    if (!file) return;
    setIsUploading(true);
    setNotice("");
    try {
      const job = await createJob({
        file,
        languageMode,
        asrProvider,
        llmProvider,
        glossary,
        outputStyle
      });
      setJobs((current) => [job, ...current]);
      setSelectedId(job.id);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "上传失败");
    } finally {
      setIsUploading(false);
    }
  }

  async function copyActiveText() {
    const text = getActiveText(selectedJob, activeTab);
    await navigator.clipboard.writeText(text);
    setNotice("已复制到剪贴板。");
  }

  return (
    <main className="app-shell" lang="zh">
      <section className="left-rail">
        <div className="brand-lockup">
          <div className="brand-mark">
            <Mic2 size={20} />
          </div>
          <div>
            <p className="eyebrow">本地视频成稿</p>
            <h1>Video Draft Studio</h1>
          </div>
        </div>

        <label className="drop-zone">
          <input
            type="file"
            accept="video/*,audio/*"
            onChange={(event) => handleFiles(event.target.files)}
          />
          {isUploading ? <Loader2 className="spin" size={30} /> : <UploadCloud size={32} />}
          <strong>{isUploading ? "正在创建任务" : "上传视频，产出完整稿件"}</strong>
          <span>抽音频、ASR、文章润色、逐帧稿会按队列完成。</span>
        </label>

        <div className="control-block">
          <div className="control-title">
            <Languages size={16} />
            语言策略
          </div>
          <div className="segmented">
            {languageOptions.map((option) => (
              <button
                className={languageMode === option.value ? "active" : ""}
                key={option.value}
                onClick={() => setLanguageMode(option.value)}
                type="button"
                title={option.hint}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        <div className="field-grid">
          <label>
            <span>ASR</span>
            <select value={asrProvider} onChange={(event) => setAsrProvider(event.target.value)}>
              <option value="qwen">Qwen3-ASR 本地</option>
              <option value="faster_whisper">faster-whisper</option>
            </select>
          </label>
          <label>
            <span>润色模型</span>
            <select value={llmProvider} onChange={(event) => setLlmProvider(event.target.value)}>
              <option value="qwen_instruct">Qwen3-4B-Instruct 本地</option>
              <option value="openai_compatible">OpenAI-compatible</option>
            </select>
          </label>
          <label>
            <span>输出风格</span>
            <select value={outputStyle} onChange={(event) => setOutputStyle(event.target.value)}>
              <option value="platform_article">平台文章</option>
              <option value="meeting_notes">会议纪要</option>
              <option value="course_notes">课程讲义</option>
            </select>
          </label>
        </div>

        <label className="glossary-box">
          <span>术语表</span>
          <textarea value={glossary} onChange={(event) => setGlossary(event.target.value)} />
        </label>
      </section>

      <section className="job-column">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Queue</p>
            <h2>处理任务</h2>
          </div>
          <button className="icon-button" onClick={refreshJobs} type="button" title="刷新任务">
            <RefreshCw size={18} />
          </button>
        </div>

        <div className="job-list">
          {jobs.length === 0 ? (
            <div className="empty-state">还没有任务。先上传一个视频，生成逐字稿、文章稿和逐帧稿。</div>
          ) : (
            jobs.map((job) => (
              <button
                className={`job-card ${selectedJob?.id === job.id ? "selected" : ""}`}
                key={job.id}
                onClick={() => setSelectedId(job.id)}
                type="button"
              >
                <div className="job-card-top">
                  <PlaySquare size={18} />
                  <strong>{job.filename}</strong>
                </div>
                <span>{job.step}</span>
                <div className="progress-track">
                  <div style={{ width: `${job.progress}%` }} />
                </div>
                <small>{job.status}</small>
              </button>
            ))
          )}
        </div>
      </section>

      <section className="workspace">
        <div className="workspace-top">
          <div>
            <p className="eyebrow">稿件产物</p>
            <h2>{selectedJob?.result?.title ?? selectedJob?.filename ?? "等待素材"}</h2>
          </div>
          <div className="action-row">
            <button className="ghost-button" onClick={copyActiveText} disabled={!selectedJob?.result}>
              <Clipboard size={16} />
              复制
            </button>
            <a
              className={`ghost-button ${!selectedJob?.result ? "disabled" : ""}`}
              href={selectedJob?.result ? exportUrl(selectedJob.id, "article.md") : undefined}
            >
              <Download size={16} />
              导出文章
            </a>
            <a
              className={`ghost-button ${!selectedJob?.result ? "disabled" : ""}`}
              href={selectedJob?.result ? exportUrl(selectedJob.id, "frame-script.md") : undefined}
            >
              <Captions size={16} />
              导出逐帧稿
            </a>
          </div>
        </div>

        {notice ? <div className="notice">{notice}</div> : null}

        <div className="summary-strip">
          <div>
            <span>ASR</span>
            <strong>{selectedJob?.asr_provider ?? "-"}</strong>
          </div>
          <div>
            <span>LLM</span>
            <strong>{selectedJob?.llm_provider ?? "-"}</strong>
          </div>
          <div>
            <span>进度</span>
            <strong>{selectedJob ? `${selectedJob.progress}%` : "-"}</strong>
          </div>
        </div>

        <div className="tab-row">
          {tabs.map((tab) => (
            <button
              className={activeTab === tab.key ? "active" : ""}
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              type="button"
            >
              {tab.key === "frame" ? <Film size={15} /> : <FileText size={15} />}
              {tab.label}
            </button>
          ))}
        </div>

        <article className="draft-surface">
          {selectedJob?.error ? (
            <pre className="error-copy">{selectedJob.error}</pre>
          ) : selectedJob?.result ? (
            <>
              <p className="summary">{selectedJob.result.summary}</p>
              <textarea value={getActiveText(selectedJob, activeTab)} readOnly />
            </>
          ) : (
            <div className="empty-draft">
              <Loader2 className={selectedJob ? "spin" : ""} size={26} />
              <span>{selectedJob ? selectedJob.step : "上传视频后，这里会出现稿件。"}</span>
            </div>
          )}
        </article>
      </section>
    </main>
  );
}

function getActiveText(job: JobRecord | null, activeTab: TabKey): string {
  if (!job?.result) return "";
  if (activeTab === "article") return job.result.article;
  if (activeTab === "frame") return job.result.frame_script;
  if (activeTab === "cleaned") return job.result.cleaned_transcript;
  return job.result.transcript;
}
