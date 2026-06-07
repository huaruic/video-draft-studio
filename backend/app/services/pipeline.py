from pathlib import Path

from backend.app.config import Settings
from backend.app.providers.asr import get_asr_provider
from backend.app.providers.llm import get_llm_provider
from backend.app.schemas import JobStatus
from backend.app.services.media import extract_audio
from backend.app.storage import JobStore


def run_job(
    job_id: str,
    source_path: Path,
    settings: Settings,
    store: JobStore,
    glossary: str,
    output_style: str,
) -> None:
    record = store.get(job_id)
    try:
        store.update(job_id, status=JobStatus.running, progress=10, step="Extracting audio")
        audio_path = source_path.parent / "audio.wav"
        extract_audio(source_path, audio_path)

        store.update(job_id, progress=35, step="Transcribing audio")
        asr = get_asr_provider(record.asr_provider, settings)
        transcript = asr.transcribe(audio_path, record.language_mode, glossary)
        (source_path.parent / "transcript.txt").write_text(transcript, encoding="utf-8")

        store.update(job_id, progress=70, step="Generating drafts")
        llm = get_llm_provider(record.llm_provider, settings)
        result = llm.draft(transcript, record.language_mode, glossary, output_style)
        (source_path.parent / "article.md").write_text(result.article, encoding="utf-8")
        (source_path.parent / "frame-script.md").write_text(
            result.frame_script, encoding="utf-8"
        )

        store.update(
            job_id,
            status=JobStatus.completed,
            progress=100,
            step="Completed",
            result=result,
            error=None,
        )
    except Exception as exc:
        store.update(
            job_id,
            status=JobStatus.failed,
            step="Failed",
            error=str(exc),
        )
