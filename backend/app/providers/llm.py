from abc import ABC, abstractmethod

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


class RuleBasedProvider(LLMProvider):
    def draft(
        self,
        transcript: str,
        language_mode: LanguageMode,
        glossary: str,
        output_style: str,
    ) -> DraftResult:
        cleaned = transcript.replace("呃", "").replace("嗯", "").strip()
        title = "视频内容整理稿"
        summary = "本稿件由本地规则模式生成，用于开发、测试和无模型环境下的内容预览。"
        article = (
            "# 视频内容整理稿\n\n"
            "## 核心摘要\n\n"
            f"{summary}\n\n"
            "## 正文\n\n"
            f"{cleaned}\n\n"
            "## 发布建议\n\n"
            "请内容运营校准人名、品牌名、英文术语和平台专有表达后发布。"
        )
        if glossary:
            article += f"\n\n## 术语表\n\n{glossary}"
        return DraftResult(
            title=title,
            summary=summary,
            transcript=transcript,
            cleaned_transcript=cleaned,
            article=article,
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
        prompt = (
            "你是内容运营编辑。请基于逐字稿生成 JSON，字段必须是 "
            "title, summary, cleaned_transcript, article。"
            "大量中文场景下保留英文术语，不要强行翻译产品名。"
            f"\n语言策略：{language_mode.value}"
            f"\n输出风格：{output_style}"
            f"\n术语表：{glossary or '无'}"
            f"\n逐字稿：\n{transcript}"
        )
        response = httpx.post(
            f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
            json={
                "model": self.settings.llm_model,
                "messages": [
                    {"role": "system", "content": "只输出可解析 JSON，不要输出 Markdown。"},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=120,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        import json

        parsed = json.loads(content)
        return DraftResult(
            title=parsed["title"],
            summary=parsed["summary"],
            transcript=transcript,
            cleaned_transcript=parsed["cleaned_transcript"],
            article=parsed["article"],
        )


def get_llm_provider(name: str, settings: Settings) -> LLMProvider:
    if name == "rule_based":
        return RuleBasedProvider()
    if name == "openai_compatible":
        return OpenAICompatibleProvider(settings)
    raise ValueError(f"Unsupported LLM provider: {name}")
