from autonomous_merchant_ai.providers.openai.provider import OpenAIProvider


class OpenAICompatibleProvider(OpenAIProvider):
    """Any server that speaks the OpenAI API: vLLM, Ollama, LM Studio, TGI, llama.cpp, ...

    `base_url` is required. `api_key` is optional because most self-hosted servers
    ignore it. Which capabilities work depends on the model you serve.
    """

    def _api_key(self) -> str:
        if not self.config.base_url:
            raise ValueError(f"provider '{self.name}': base_url is required")
        return self.config.api_key.get_secret_value() if self.config.api_key else "not-needed"
