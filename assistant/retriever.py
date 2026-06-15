"""BM25 retrieval over the investment knowledge base.

Kept deliberately dependency-light: the knowledge base is small, so a lexical
BM25 retriever is enough to ground answers and to give the eval metrics a real
retrieval_context to score faithfulness against. No embeddings or vector store.
"""
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from .config import KNOWLEDGE_BASE_DIR


@dataclass
class Chunk:
    source: str
    text: str


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _load_chunks() -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(KNOWLEDGE_BASE_DIR.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        # Split into paragraphs on blank lines; drop the markdown heading lines.
        for para in re.split(r"\n\s*\n", raw):
            para = para.strip()
            if not para or para.startswith("#"):
                # keep heading-prefixed paragraphs only if they have body text
                lines = [ln for ln in para.splitlines() if not ln.startswith("#")]
                para = "\n".join(lines).strip()
            if para:
                chunks.append(Chunk(source=path.stem, text=para))
    return chunks


class KnowledgeRetriever:
    def __init__(self) -> None:
        self.chunks = _load_chunks()
        if not self.chunks:
            raise RuntimeError("Knowledge base is empty; expected markdown files in knowledge_base/")
        self._bm25 = BM25Okapi([_tokenize(c.text) for c in self.chunks])

    def retrieve(self, query: str, top_k: int = 3) -> list[Chunk]:
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(range(len(self.chunks)), key=lambda i: scores[i], reverse=True)
        return [self.chunks[i] for i in ranked[:top_k]]
