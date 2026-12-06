from typing import Any, ClassVar

from autonomous_merchant_ai.providers.base import ModelProvider
from autonomous_merchant_ai.providers.capabilities import LLM
from autonomous_merchant_ai.providers.demo.llm import DemoLLM
from autonomous_merchant_ai.providers.types import Capability


class DemoProvider(ModelProvider):
    """Offline provider for the keyless demo: a rule-based model that really calls the tools.

    Use `fake` in tests (scripted answers) and `demo` to try the product end to end.
    """

    capabilities: ClassVar[frozenset[Capability]] = frozenset({Capability.LLM})

    def llm(self, model: str, params: dict[str, Any]) -> LLM:
        return DemoLLM(model, **params)
