from backend.app.config import get_settings
from backend.app.providers.asr import _load_qwen_model


def main() -> None:
    settings = get_settings()
    _load_qwen_model(
        settings.qwen_asr_model,
        settings.qwen_asr_device,
        settings.qwen_asr_dtype,
        settings.qwen_asr_max_new_tokens,
    )
    print(f"Downloaded and loaded {settings.qwen_asr_model}")


if __name__ == "__main__":
    main()
