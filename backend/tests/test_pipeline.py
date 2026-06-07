from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.main import app, get_settings


def test_create_job_with_mock_pipeline(tmp_path, monkeypatch):
    settings = Settings(data_dir=tmp_path, asr_provider="mock", llm_provider="rule_based")
    app.dependency_overrides[get_settings] = lambda: settings

    def fake_extract_audio(input_path: Path, output_path: Path) -> Path:
        output_path.write_bytes(b"fake wav")
        return output_path

    monkeypatch.setattr("backend.app.services.pipeline.extract_audio", fake_extract_audio)

    client = TestClient(app)
    response = client.post(
        "/api/jobs",
        files={"file": ("sample.mp4", b"fake video", "video/mp4")},
        data={"language_mode": "zh", "glossary": "Qwen, ASR"},
    )
    assert response.status_code == 200
    job_id = response.json()["id"]

    final_payload = None
    for _ in range(50):
        final_payload = client.get(f"/api/jobs/{job_id}").json()
        if final_payload["status"] in {"completed", "failed"}:
            break

    assert final_payload is not None
    assert final_payload["status"] == "completed"
    assert "ASR" in final_payload["result"]["transcript"]
    assert "视频内容整理稿" in final_payload["result"]["article"]

    app.dependency_overrides.clear()


def test_export_requires_completed_result(tmp_path):
    settings = Settings(data_dir=tmp_path, asr_provider="mock", llm_provider="rule_based")
    app.dependency_overrides[get_settings] = lambda: settings
    client = TestClient(app)
    response = client.get("/api/jobs/missing/export/article.md")
    assert response.status_code == 404
    app.dependency_overrides.clear()


def test_audio_output_path_does_not_overwrite_source(tmp_path, monkeypatch):
    settings = Settings(data_dir=tmp_path, asr_provider="mock", llm_provider="rule_based")
    app.dependency_overrides[get_settings] = lambda: settings
    seen_paths: dict[str, Path] = {}

    def fake_extract_audio(input_path: Path, output_path: Path) -> Path:
        seen_paths["input"] = input_path
        seen_paths["output"] = output_path
        output_path.write_bytes(b"fake wav")
        return output_path

    monkeypatch.setattr("backend.app.services.pipeline.extract_audio", fake_extract_audio)

    client = TestClient(app)
    response = client.post(
        "/api/jobs",
        files={"file": ("sample.wav", b"fake wav", "audio/wav")},
        data={"language_mode": "zh"},
    )
    assert response.status_code == 200
    job_id = response.json()["id"]
    for _ in range(50):
        payload = client.get(f"/api/jobs/{job_id}").json()
        if payload["status"] in {"completed", "failed"}:
            break

    assert seen_paths["input"].name == "sample.wav"
    assert seen_paths["output"].name == "audio.wav"
    assert seen_paths["input"] != seen_paths["output"]
    app.dependency_overrides.clear()
