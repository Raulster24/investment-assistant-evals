"""Central configuration, read from the environment."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

KNOWLEDGE_BASE_DIR = Path(__file__).parent / "knowledge_base"


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name} (copy .env.example to .env)")
    return value


class Config:
    # The assistant under test runs on Claude.
    anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    assistant_model = os.environ.get("ASSISTANT_MODEL", "claude-opus-4-8")

    # The eval judge is independent of the system under test.
    judge_model = os.environ.get("JUDGE_MODEL", "gpt-4.1")

    # How many knowledge chunks to retrieve per question.
    top_k = int(os.environ.get("RETRIEVER_TOP_K", "3"))

    # Phoenix collector (local).
    phoenix_endpoint = os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006")

    @classmethod
    def require_anthropic(cls) -> str:
        return _require("ANTHROPIC_API_KEY")


config = Config()
