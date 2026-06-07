import shutil
import uuid
from pathlib import Path
from threading import Thread

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse

from backend.app.config import Settings, get_settings
from backend.app.schemas import JobCreateOptions, JobRecord, LanguageMode
from backend.app.services.pipeline import run_job
from backend.app.storage import JobStore

app = FastAPI(title="Video Draft Studio", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_store(settings: Settings = Depends(get_settings)) -> JobStore:
    return JobStore(settings)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/jobs", response_model=list[JobRecord])
def list_jobs(store: JobStore = Depends(get_store)) -> list[JobRecord]:
    return store.list()


@app.post("/api/jobs", response_model=JobRecord)
def create_job(
    file: UploadFile = File(...),
    language_mode: LanguageMode = Form(LanguageMode.zh),
    asr_provider: str | None = Form(None),
    llm_provider: str | None = Form(None),
    glossary: str = Form(""),
    output_style: str = Form("platform_article"),
    settings: Settings = Depends(get_settings),
    store: JobStore = Depends(get_store),
) -> JobRecord:
    options = JobCreateOptions(
        language_mode=language_mode,
        asr_provider=asr_provider or settings.asr_provider,
        llm_provider=llm_provider or settings.llm_provider,
        glossary=glossary,
        output_style=output_style,
    )
    job_id = uuid.uuid4().hex
    job_dir = store.job_dir(job_id)
    safe_name = Path(file.filename or "upload.bin").name
    source_path = job_dir / safe_name
    with source_path.open("wb") as output:
        shutil.copyfileobj(file.file, output)
    record = store.create(
        job_id=job_id,
        filename=safe_name,
        language_mode=options.language_mode,
        asr_provider=options.asr_provider or settings.asr_provider,
        llm_provider=options.llm_provider or settings.llm_provider,
    )
    thread = Thread(
        target=run_job,
        args=(job_id, source_path, settings, store, options.glossary, options.output_style),
        daemon=True,
    )
    thread.start()
    return record


@app.get("/api/jobs/{job_id}", response_model=JobRecord)
def get_job(job_id: str, store: JobStore = Depends(get_store)) -> JobRecord:
    try:
        return store.get(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc


@app.get("/api/jobs/{job_id}/export/{kind}")
def export_job(job_id: str, kind: str, store: JobStore = Depends(get_store)):
    try:
        record = store.get(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc
    if record.result is None:
        raise HTTPException(status_code=409, detail="Job has no result yet")
    if kind == "article.md":
        return PlainTextResponse(
            record.result.article,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="article.md"'},
        )
    if kind == "transcript.txt":
        return PlainTextResponse(
            record.result.transcript,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="transcript.txt"'},
        )
    if kind == "frame-script.md":
        return PlainTextResponse(
            record.result.frame_script,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="frame-script.md"'},
        )
    job_dir = store.job_dir(job_id)
    file_path = job_dir / kind
    if file_path.exists():
        return FileResponse(file_path)
    raise HTTPException(status_code=404, detail="Export not found")
