from google import genai

from config import GEMINI_API_KEY

class LLMService:

    def __init__(self):
        self.client = None
        self.model = "gemini-2.5-flash-lite"

    def generate_answer(self,prompt:str)->str:
        if self.client is None:
            self.client = genai.Client(api_key=GEMINI_API_KEY)
        response = self.client.models.generate_content(model=self.model,contents=prompt)

        return response.text