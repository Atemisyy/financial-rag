import os
from pathlib import Path
from typing import List, Dict, Any, Optional

_MODEL_CACHE = str(Path(__file__).resolve().parent.parent.parent / "model_cache")
os.environ.setdefault("FASTEMBED_CACHE_PATH", _MODEL_CACHE)


class CrossEncoderReranker:
    """Optional cross-encoder reranker via fastembed TextCrossEncoder."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self._model = None
        self._load_model()

    def _load_model(self):
        try:
            from fastembed.reranker.cross_encoder import TextCrossEncoder
            self._model = TextCrossEncoder(model_name=self.model_name)
            print(f"Loaded reranker: {self.model_name}")
        except Exception as e:
            print(f"Reranker not available (skipping): {e}")
            self._model = None

    def rerank(self, query: str, results: List[Dict[str, Any]], top_k: int = 10) -> List[Dict[str, Any]]:
        if not self._model or not results:
            return results
        try:
            documents = [r.get("text", "") for r in results]
            scores = list(self._model.rerank(query, documents))
            ranked = sorted(zip(scores, results), key=lambda x: x[0], reverse=True)
            reranked = []
            for score, r in ranked[:top_k]:
                r = r.copy()
                r["rerank_score"] = float(score)
                reranked.append(r)
            return reranked
        except Exception as e:
            print(f"Reranking failed: {e}")
            return results

    @property
    def available(self) -> bool:
        return self._model is not None


_reranker_instance: Optional[CrossEncoderReranker] = None


def get_reranker() -> CrossEncoderReranker:
    global _reranker_instance
    if _reranker_instance is None:
        _reranker_instance = CrossEncoderReranker()
    return _reranker_instance
