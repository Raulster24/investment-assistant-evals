"""FastAPI front end for the investment assistant. Run with:

    uvicorn assistant.server:app --port 8000

Then POST {"question": "..."} to /chat. Calls are traced to Phoenix.
"""
from fastapi import FastAPI
from pydantic import BaseModel

from .assistant import InvestmentAssistant
from .tracing import setup_tracing

app = FastAPI(title="Investment assistant")
_assistant: InvestmentAssistant | None = None


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]
    retrieval_context: list[str]


@app.on_event("startup")
def _startup() -> None:
    global _assistant
    setup_tracing()
    _assistant = InvestmentAssistant()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    assert _assistant is not None
    result = _assistant.answer(request.question)
    return ChatResponse(answer=result.answer, sources=result.sources, retrieval_context=result.retrieval_context)
