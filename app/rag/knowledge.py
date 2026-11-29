from pathlib import Path
from typing import Any
import re
import numpy as np
from app.config import DOCS_DIR, EMBEDDING_MODEL, RETRIEVAL_THRESHOLD

class KnowledgeBase:
    """Semantic retrieval with cosine-score diagnostics and a clearly labelled lexical fallback."""
    def __init__(self):
        self.documents: list[str] = []
        self.sources: list[str] = []
        self.vectors: Any = None
        self.embedder: Any = None
        self.retrieval_mode = "lexical_fallback"
        try:
            from sentence_transformers import SentenceTransformer
            self.embedder = SentenceTransformer(EMBEDDING_MODEL)
            self.retrieval_mode = "sentence_transformers_cosine"
        except Exception as exc:
            print(f"[RAG] Semantic model unavailable; using lexical fallback: {exc}")
        self.rebuild()

    @staticmethod
    def _chunk(text: str, size: int = 180, overlap: int = 30) -> list[str]:
        words = text.split()
        return [" ".join(words[i:i+size]) for i in range(0, len(words), max(1, size-overlap)) if words[i:i+size]]

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def _embed(self, texts: list[str]) -> np.ndarray:
        values = self.embedder.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return np.asarray(values, dtype="float32")

    def rebuild(self):
        self.documents, self.sources = [], []
        for path in sorted(DOCS_DIR.glob("*.txt")):
            content = path.read_text(encoding="utf-8").strip()
            chunks = self._chunk(content) if content else []
            self.documents.extend(chunks)
            self.sources.extend([path.name] * len(chunks))
        self.vectors = self._embed(self.documents) if self.embedder and self.documents else None
        return len(self.documents)

    def add_text(self, text: str, source: str = "manual-entry") -> int:
        safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(source).stem) or "document"
        path = DOCS_DIR / f"{safe_name}.txt"
        with path.open("a", encoding="utf-8") as handle:
            handle.write("\n\n" + text)
        return self.rebuild()  # return total indexed chunks

    def search(self, query: str, top_k: int = 4, threshold: float = RETRIEVAL_THRESHOLD) -> dict:
        if not self.documents:
            return {"matches": [], "relevant": False, "threshold": threshold, "mode": self.retrieval_mode}
        if self.embedder and self.vectors is not None:
            q = self._embed([query])[0]
            scores = self.vectors @ q
        else:
            q_tokens = self._tokens(query)
            scores = np.array([
                len(q_tokens & self._tokens(doc)) / max(1, len(q_tokens | self._tokens(doc)))
                for doc in self.documents
            ], dtype="float32")
        order = np.argsort(scores)[::-1][:min(top_k, len(scores))]
        matches = [{"content": self.documents[int(i)], "source": self.sources[int(i)], "score": float(scores[int(i)])} for i in order]
        relevant = bool(matches and matches[0]["score"] >= threshold)
        return {"matches": matches if relevant else [], "candidates": matches, "relevant": relevant,
                "best_score": matches[0]["score"] if matches else 0.0, "threshold": threshold,
                "mode": self.retrieval_mode}
