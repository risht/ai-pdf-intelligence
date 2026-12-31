import requests


class LLMError(Exception):
    """Raised when the AI model cannot give an answer."""


class OllamaClient:

    def __init__(
        self,
        model: str = "qwen3:8b",
        base_url: str = "http://localhost:11434",
        timeout: int = 300,
    ):
        self.model = model
        self.base_url = base_url
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "think": False,
                    "options": {"temperature": 0},
                },
                timeout=self.timeout,
            )
        except requests.ConnectionError as error:
            raise LLMError("Ollama is not running") from error
        except requests.Timeout as error:
            raise LLMError("The model took too long to answer") from error

        if response.status_code == 404:
            raise LLMError(f"Model not found. Run: ollama pull {self.model}")
        if not response.ok:
            raise LLMError(f"Ollama returned an error: {response.text}")

        return response.json()["message"]["content"].strip()