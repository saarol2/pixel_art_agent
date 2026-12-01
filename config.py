import os

from dotenv import load_dotenv
from google.adk.models.lite_llm import LiteLlm

load_dotenv()

MODEL = os.getenv("LEHMUS_MODEL")
BASE_URL = os.getenv("LEHMUS_BASE_URL")
API_KEY = os.getenv("LEHMUS_API_KEY")


def _required_setting(name: str, value: str | None) -> str:
    if value is None or not value.strip():
        raise RuntimeError(f"Missing required environment setting: {name}")
    return value.strip()


def create_litellm_model() -> LiteLlm:
    """Create the configured LiteLLM model, failing clearly if settings are missing."""
    model_name = _required_setting("LEHMUS_MODEL", MODEL)
    if not model_name.startswith("openai/"):
        model_name = f"openai/{model_name}"

    return LiteLlm(
        model=model_name,
        api_base=_required_setting("LEHMUS_BASE_URL", BASE_URL),
        api_key=_required_setting("LEHMUS_API_KEY", API_KEY),
    )