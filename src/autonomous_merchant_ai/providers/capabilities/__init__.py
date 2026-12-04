"""One small interface per model capability."""

from autonomous_merchant_ai.providers.capabilities.embeddings import EmbeddingModel
from autonomous_merchant_ai.providers.capabilities.llm import LLM
from autonomous_merchant_ai.providers.capabilities.vision import VisionModel

__all__ = ["LLM", "EmbeddingModel", "VisionModel"]
