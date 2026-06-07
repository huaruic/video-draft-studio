from huggingface_hub import snapshot_download

from backend.app.config import get_settings


def main() -> None:
    settings = get_settings()
    path = snapshot_download(settings.qwen_asr_model)
    print(f"Downloaded {settings.qwen_asr_model} to {path}")


if __name__ == "__main__":
    main()
