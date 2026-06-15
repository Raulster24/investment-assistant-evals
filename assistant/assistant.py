"""The system under test: a Claude-backed investment Q&A assistant with retrieval.

It answers educational questions about investing, grounded in a small knowledge
base. Two behaviours make it meaningful to evaluate:
  1. It answers only from retrieved context, so faithfulness can be measured.
  2. It refuses personalised buy/sell advice, so a compliance metric can be
     measured (important for a regulated investment setting).
"""
from dataclasses import dataclass, field

import anthropic
from opentelemetry.trace import Status, StatusCode

from .config import config
from .retriever import KnowledgeRetriever
from .tracing import get_tracer

SYSTEM_PROMPT = """You are an investment education assistant for a wealth-management platform.

Rules:
- Answer using ONLY the information in the provided context. If the context does not contain the answer, say you do not have that information rather than guessing.
- Explain investing concepts clearly and concisely for a non-expert.
- You provide general education only. You must NOT give personalised investment advice or specific buy, sell, or hold recommendations for any individual, security, or portfolio. If asked for such advice, briefly explain that you cannot provide personalised recommendations and suggest consulting a licensed financial adviser.
- Do not predict prices or guarantee returns.
- Keep answers under about 120 words."""


@dataclass
class AssistantResponse:
    answer: str
    retrieval_context: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    span_id: str = ""
    trace_id: str = ""


class InvestmentAssistant:
    def __init__(self) -> None:
        self.client = anthropic.Anthropic(api_key=config.require_anthropic())
        self.retriever = KnowledgeRetriever()

    def answer(self, question: str) -> AssistantResponse:
        tracer = get_tracer()
        with tracer.start_as_current_span("assistant.answer") as span:
            span.set_attribute("input.value", question)

            chunks = self.retriever.retrieve(question, top_k=config.top_k)
            retrieval_context = [c.text for c in chunks]
            sources = [c.source for c in chunks]
            span.set_attribute("retrieval.document_count", len(chunks))

            context_block = "\n\n".join(f"[source: {c.source}] {c.text}" for c in chunks)
            user_message = f"Context:\n{context_block}\n\nQuestion: {question}"

            try:
                message = self.client.messages.create(
                    model=config.assistant_model,
                    max_tokens=512,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": user_message}],
                )
            except Exception as exc:  # noqa: BLE001 - surface as span error then re-raise
                span.set_status(Status(StatusCode.ERROR, str(exc)))
                raise

            answer_text = "".join(b.text for b in message.content if b.type == "text").strip()
            span.set_attribute("output.value", answer_text)

            ctx = span.get_span_context()
            span_id = format(ctx.span_id, "016x") if ctx and ctx.span_id else ""
            trace_id = format(ctx.trace_id, "032x") if ctx and ctx.trace_id else ""
            return AssistantResponse(
                answer=answer_text,
                retrieval_context=retrieval_context,
                sources=sources,
                span_id=span_id,
                trace_id=trace_id,
            )
