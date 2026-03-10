"""Ollama LLM provider stub for future local model integration.

This is a placeholder that will be implemented when connecting Ollama.
The architecture is ready — just fill in the HTTP calls to Ollama's API.
"""

from app.providers.base import LLMProvider


class OllamaLLMProvider(LLMProvider):
    """Stub for Ollama integration. Not yet implemented.

    Future implementation will:
    1. Connect to Ollama's local API (default: http://localhost:11434)
    2. Support model selection (llama3, mistral, etc.)
    3. Handle streaming responses
    4. Provide token counting
    """

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3"):
        self._base_url = base_url
        self._model = model

    async def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        # TODO: Implement Ollama API call
        # POST {base_url}/api/generate
        # {"model": self._model, "prompt": prompt, "options": {"num_predict": max_tokens}}
        return (
            "⚠️ **Ollama provider is not yet connected.**\n\n"
            f"Model: {self._model}\n"
            f"Endpoint: {self._base_url}\n\n"
            "To enable:\n"
            "1. Install Ollama: https://ollama.ai\n"
            "2. Pull a model: `ollama pull llama3`\n"
            "3. Set LLM_PROVIDER=ollama in .env\n"
            "4. Restart the backend"
        )

    def get_name(self) -> str:
        return f"Ollama ({self._model}) [not connected]"

    def is_available(self) -> bool:
        # TODO: Check if Ollama is running by pinging the API
        return False


class OllamaEmbeddingProvider:
    """Stub for Ollama embedding integration.

    Future implementation will use Ollama's embedding API
    (e.g., nomic-embed-text, mxbai-embed-large).
    """
    pass
