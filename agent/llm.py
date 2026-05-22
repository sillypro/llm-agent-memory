import os
from openai import OpenAI


class DeepSeekLLM:
    def __init__(self, api_key: str = None, model: str = "deepseek-chat"):
        key = api_key or os.environ.get("DEEPSEEK_API_KEY")
        if not key:
            raise ValueError("Set DEEPSEEK_API_KEY environment variable or pass api_key=")
        self.client = OpenAI(
            api_key=key,
            base_url="https://api.deepseek.com",
        )
        self.model = model

    def call(self, messages: list[dict], temperature: float = 0.7) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content
