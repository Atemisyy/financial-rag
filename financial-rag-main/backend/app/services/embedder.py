import os
from pathlib import Path
from typing import List, Optional

# Point fastembed to the pre-downloaded ONNX model directory
_MODEL_CACHE = str(Path(__file__).resolve().parent.parent.parent / "model_cache")
os.environ.setdefault("FASTEMBED_CACHE_PATH", _MODEL_CACHE)


def _patch_httpx_for_offline():
    """Make httpx raise EnvironmentError on connect so fastembed falls back to local cache."""
    try:
        import httpx
        _orig_get = httpx.Client.get

        def _offline_get(self, url, **kwargs):
            raise EnvironmentError(f"Network disabled, using local cache: {url}")

        httpx.Client.get = _offline_get
    except Exception:
        pass


class BGEEmbedder:
    """CPU-optimized embedding via fastembed (ONNX int8 quantized, offline mode)."""

    def __init__(self, model_name: str = None):
        self.model_name = model_name or os.environ.get("EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
        self._model = None
        self._load_model()

    def _load_model(self):
        try:
            _patch_httpx_for_offline()
            from fastembed import TextEmbedding
            self._model = TextEmbedding(model_name=self.model_name)
            print(f"Loaded fastembed model: {self.model_name}")
        except Exception as e:
            print(f"Failed to load fastembed model: {e}")
            self._model = None

    def encode(self, texts: List[str]) -> List[List[float]]:
        if not self._model:
            return [[0.0] * self.dimension for _ in texts]
        return [e.tolist() for e in self._model.embed(texts, batch_size=64)]

    def encode_query(self, query: str) -> List[float]:
        if not self._model:
            return [0.0] * self.dimension
        return next(self._model.query_embed([query])).tolist()

    @property
    def dimension(self) -> int:
        return 512  # bge-small-zh-v1.5


_embedder_instance: Optional[BGEEmbedder] = None


def get_embedder() -> BGEEmbedder:
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = BGEEmbedder()
    return _embedder_instance
