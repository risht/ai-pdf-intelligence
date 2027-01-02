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

    def generate(self, prompt: str, schema: dict | None = None) -> str:
        """Return the model's text answer, or JSON if a schema is given."""
        message = self._chat([{"role": "user", "content": prompt}], schema=schema)
        return message["content"].strip()

    def choose_tool(
        self, question: str, instructions: str, tools: list[dict]
    ) -> tuple[str | None, dict]:
        """Return the tool the model chose and its arguments."""
        message = self._chat(
            [
                {"role": "system", "content": instructions},
                {"role": "user", "content": question},
            ],
            tools=tools,
        )
        calls = message.get("tool_calls") or []
        if not calls:
            return None, {}

        function = calls[0]["function"]
        return function["name"], function.get("arguments") or {}

    def _chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        schema: dict | None = None,
    ) -> dict:
        body = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {"temperature": 0},
        }
        if tools:
            body["tools"] = tools
        if schema:
            body["format"] = schema

        try:
            response = requests.post(
                f"{self.base_url}/api/chat", json=body, timeout=self.timeout
            )
        except requests.ConnectionError as error:
            raise LLMError("Ollama is not running") from error
        except requests.Timeout as error:
            raise LLMError("The model took too long to answer") from error

        if response.status_code == 404:
            raise LLMError(f"Model not found. Run: ollama pull {self.model}")
        if not response.ok:
            raise LLMError(f"Ollama returned an error: {response.text}")

        return response.json()["message"]