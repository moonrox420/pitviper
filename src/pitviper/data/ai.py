from collections.abc import Iterator

import requests # type: ignore[reportMissingModuleSource]

"""
AI provider - LOCAL ONLY (FR-142 to FR-162).
ZERO cloud. All features use local models (Ollama / llama.cpp / LM Studio).
External APIs completely removed.
"""





class LocalAIProvider:
    """
    AI provider using local models only.
    Requires Ollama or compatible local server running on localhost.
    """


    def __init__(self, endpoint: str = "http://localhost:11434") -> None:
        self.endpoint = endpoint
        self.model: str | None = None
        self.conversation_history: list[dict] = []


    def is_available(self) -> bool:
        try:

            response = requests.get(f"{self.endpoint}/api/tags", timeout=1)
            return response.status_code == 200
        except Exception:
            return False


    def list_models(self) -> list[str]:
        try:

            response = requests.get(f"{self.endpoint}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []


    def set_model(self, model_name: str) -> bool:
        if model_name in self.list_models():
            self.model = model_name
            return True
        return False


    def complete_code(self, prompt: str, context: str = "") -> Iterator[str]:
        if not self.model:
            yield "No local model selected. Start Ollama and run: ollama pull codellama"
            return

        full_prompt = f"{context}\n{prompt}" if context else prompt

        try:

            response = requests.post(
                f"{self.endpoint}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "temperature": 0.3,
                    "stream": True,
                },
                stream=True,
                timeout=60,
            )
            for line in response.iter_lines():
                if line:
                    data = line.decode("utf-8")
                    if "response" in data:
                        yield (
                            data.split('"response":"')[1].split('"')[0]
                            if '"response":"' in data
                            else ""
                        )
        except Exception as e:
            yield f"Local AI error: {e} (Is Ollama running?)"


    def explain_code(self, code_snippet: str) -> str:
        if not self.model:
            return "No local model. Use ollama pull codellama first."

        prompt = f"Explain this Python code briefly:\n{code_snippet}\nExplanation:"

        try:

            response = requests.post(
                f"{self.endpoint}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=30,
            )
            if response.status_code == 200:
                return response.json().get("response", "No response")
        except Exception:
            pass
        return "Local AI unavailable"


    def generate_docstring(self, function_def: str) -> str:
        if not self.model:
            return '"""Docstring generation requires local model."""'

        prompt = f"Generate a concise Python docstring for:\n{function_def}\nDocstring:"

        try:

            response = requests.post(
                f"{self.endpoint}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=30,
            )
            if response.status_code == 200:
                return response.json().get("response", '""" """')
        except Exception:
            pass
        return '""" """'


    def chat(self, user_message: str) -> Iterator[str]:
        if not self.model:
            yield "Local AI not ready. Run: ollama serve && ollama pull codellama"
            return

        self.conversation_history.append({"role": "user", "content": user_message})

        try:

            response = requests.post(
                f"{self.endpoint}/api/generate",
                json={
                    "model": self.model,
                    "prompt": user_message,
                    "stream": True,
                },
                stream=True,
                timeout=60,
            )
            for line in response.iter_lines():
                if line:
                    data = line.decode("utf-8")
                    if "response" in data:
                        token = (
                            data.split('"response":"')[1].split('"')[0]
                            if '"response":"' in data
                            else ""
                        )
                        yield token
        except Exception as e:
            yield f"Error: {e}"


    def clear_history(self) -> None:
        self.conversation_history = []
