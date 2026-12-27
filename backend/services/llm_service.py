from google import genai

from config import GEMINI_API_KEY

class LLMService:

    def __init__(self, model: str = "gemini-3.5-flash-lite"):
        self.client = None
        self.model = model

    def generate_answer(self,prompt:str)->str:
        if self.client is None:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        response = self.client.models.generate_content(model=self.model,contents=prompt)

        return response.text

    def generate_structured(self, prompt: str, schema):
        """Ask for JSON matching a Pydantic model and return a validated instance."""
        if self.client is None:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"response_mime_type": "application/json", "response_schema": schema},
        )
        return schema.model_validate_json(response.text or "")
