import json

from backend.app.providers.llm import _extract_json_object, _parse_draft_json


def test_extract_json_object_from_fenced_output():
    content = '```json\n{"title":"t","summary":"s"}\n```'
    assert _extract_json_object(content) == '{"title":"t","summary":"s"}'


def test_parse_draft_json_requires_frame_script():
    payload = {
        "title": "标题",
        "summary": "摘要",
        "cleaned_transcript": "整理稿",
        "article": "文章稿",
        "frame_script": "镜头 01：开场",
    }
    result = _parse_draft_json(json.dumps(payload, ensure_ascii=False), "逐字稿")
    assert result.transcript == "逐字稿"
    assert result.frame_script == "镜头 01：开场"
