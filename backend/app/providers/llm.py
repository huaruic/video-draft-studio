import json
import re
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any

import httpx

from backend.app.config import Settings
from backend.app.schemas import DraftResult, LanguageMode


class LLMProvider(ABC):
    @abstractmethod
    def draft(
        self,
        transcript: str,
        language_mode: LanguageMode,
        glossary: str,
        output_style: str,
    ) -> DraftResult:
        raise NotImplementedError


class QwenInstructLocalProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def draft(
        self,
        transcript: str,
        language_mode: LanguageMode,
        glossary: str,
        output_style: str,
    ) -> DraftResult:
        tokenizer, model = _load_text_model(
            self.settings.llm_model,
            self.settings.llm_device,
            self.settings.llm_dtype,
        )
        field_budget = max(128, min(self.settings.llm_max_new_tokens, 512))
        title = _generate_text(
            tokenizer,
            model,
            _field_prompt("title", transcript, language_mode, glossary, output_style),
            80,
        )
        summary = _generate_text(
            tokenizer,
            model,
            _field_prompt("summary", transcript, language_mode, glossary, output_style),
            160,
        )
        cleaned = _generate_text(
            tokenizer,
            model,
            _field_prompt("cleaned_transcript", transcript, language_mode, glossary, output_style),
            min(field_budget, 256),
        )
        article = _generate_text(
            tokenizer,
            model,
            _field_prompt("article", transcript, language_mode, glossary, output_style),
            field_budget,
        )
        frame_script = _generate_text(
            tokenizer,
            model,
            _field_prompt("frame_script", transcript, language_mode, glossary, output_style),
            min(field_budget, 256),
        )
        return DraftResult(
            title=title,
            summary=summary,
            transcript=transcript,
            cleaned_transcript=cleaned,
            article=article,
            frame_script=frame_script,
        )


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def draft(
        self,
        transcript: str,
        language_mode: LanguageMode,
        glossary: str,
        output_style: str,
    ) -> DraftResult:
        response = httpx.post(
            f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
            json={
                "model": self.settings.llm_model,
                "messages": [
                    {"role": "system", "content": "只输出可解析 JSON，不要输出 Markdown。"},
                    {
                        "role": "user",
                        "content": _draft_prompt(transcript, language_mode, glossary, output_style),
                    },
                ],
                "temperature": 0.2,
            },
            timeout=300,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return _parse_draft_json(content, transcript)


def get_llm_provider(name: str, settings: Settings) -> LLMProvider:
    if name == "qwen_instruct":
        return QwenInstructLocalProvider(settings)
    if name == "openai_compatible":
        return OpenAICompatibleProvider(settings)
    raise ValueError(f"Unsupported LLM provider: {name}")


def _draft_prompt(
    transcript: str,
    language_mode: LanguageMode,
    glossary: str,
    output_style: str,
) -> str:
    return (
        "请把下面的视频逐字稿整理成内容运营可直接校准和发布的完整产物。\n"
        "要求：\n"
        "1. 大量中文场景下保留英文术语，不要强行翻译品牌名、产品名、技术词。\n"
        "2. corrected transcript 要忠实，不得凭空补充事实。\n"
        "3. article 要成稿，有标题、摘要、正文和发布建议，但正文控制在 400 中文字以内。\n"
        "4. frame_script 是逐帧稿/分镜稿，用镜头序号组织；没有真实时间戳时用 镜头 01、镜头 02，控制在 2-4 个镜头。\n"
        "5. 只输出 JSON，对象字段必须包含 title, summary, cleaned_transcript, article, frame_script。\n"
        "6. 所有字段都要简洁，cleaned_transcript 不要超过原始逐字稿长度的 1.2 倍。\n"
        f"\n语言策略：{language_mode.value}"
        f"\n输出风格：{output_style}"
        f"\n术语表：{glossary or '无'}"
        f"\n逐字稿：\n{transcript}"
    )


def _field_prompt(
    field: str,
    transcript: str,
    language_mode: LanguageMode,
    glossary: str,
    output_style: str,
) -> str:
    instructions = {
        "title": "输出一个中文标题，20 字以内。只输出标题本身。",
        "summary": "输出一段摘要，80 中文字以内。只输出摘要本身。",
        "cleaned_transcript": "忠实整理逐字稿，去除口头停顿，不扩写事实。只输出整理稿。",
        "article": "输出可发布文章稿，包含小标题，400 中文字以内。只输出文章稿。",
        "frame_script": "输出逐帧稿/分镜稿，正好 2 个镜头。每个镜头只包含画面和字幕两行，用 镜头 01： 格式。只输出逐帧稿。",
    }
    return (
        f"{instructions[field]}\n"
        "大量中文场景下保留英文术语，不要强行翻译 Qwen、ASR、LLM、workflow 等词。\n"
        f"语言策略：{language_mode.value}\n"
        f"输出风格：{output_style}\n"
        f"术语表：{glossary or '无'}\n"
        f"逐字稿：\n{transcript}"
    )


def _generate_text(tokenizer: Any, model: Any, prompt: str, max_new_tokens: int) -> str:
    messages = [
        {"role": "system", "content": "你是严谨的内容运营编辑。按要求输出，不要解释。"},
        {"role": "user", "content": prompt},
    ]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer([text], return_tensors="pt")
    device = getattr(model, "device", None)
    if device is not None:
        inputs = inputs.to(device)
    outputs = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=False,
        pad_token_id=getattr(tokenizer, "eos_token_id", None),
    )
    generated_ids = outputs[0][len(inputs.input_ids[0]) :]
    content = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
    return _strip_code_fence(content)


def _strip_code_fence(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _parse_draft_json(content: str, transcript: str) -> DraftResult:
    parsed = json.loads(_extract_json_object(content))
    return DraftResult(
        title=str(parsed["title"]).strip(),
        summary=str(parsed["summary"]).strip(),
        transcript=transcript,
        cleaned_transcript=str(parsed["cleaned_transcript"]).strip(),
        article=str(parsed["article"]).strip(),
        frame_script=str(parsed["frame_script"]).strip(),
    )


def _extract_json_object(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.S)
    if fenced:
        return fenced.group(1)
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        return stripped[start : end + 1]
    preview = stripped[:500].replace("\n", "\\n")
    raise ValueError(f"LLM output did not contain a JSON object. Preview: {preview}")


@lru_cache(maxsize=1)
def _load_text_model(model_name: str, device: str, dtype_name: str) -> tuple[Any, Any]:
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "Local Qwen Instruct requires optional dependencies. Run: pip install -e '.[qwen]'"
        ) from exc

    dtype = _resolve_torch_dtype(torch, dtype_name)
    device_map = _resolve_text_device(torch, device)
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        device_map=device_map,
        trust_remote_code=True,
    )
    return tokenizer, model


def _resolve_text_device(torch: Any, device: str) -> str:
    if device != "auto":
        return device
    if torch.cuda.is_available():
        return "auto"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _resolve_torch_dtype(torch: Any, dtype_name: str) -> Any:
    if dtype_name == "auto":
        if torch.cuda.is_available():
            return torch.bfloat16
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return torch.float16
        return torch.float32
    if dtype_name == "bfloat16":
        return torch.bfloat16
    if dtype_name == "float16":
        return torch.float16
    if dtype_name == "float32":
        return torch.float32
    raise ValueError(f"Unsupported local LLM dtype: {dtype_name}")
