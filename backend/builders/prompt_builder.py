# backend/builders/prompt_builder.py
from typing import List, Optional, TypedDict

from models.retrieval_result import RetrievalResult


class ConversationTurn(TypedDict):
    question: str
    answer: str


class PromptBuilder:

    def build_prompt(
        self,
        question: str,
        results: List[RetrievalResult],
        history: Optional[List[ConversationTurn]] = None,
    ) -> str:

        prompt = []

        # -------------------------------------------------
        # System Instructions
        # -------------------------------------------------

        prompt.append(
            "You are an expert software engineer and code assistant."
        )

        prompt.append(
            "Answer ONLY using the repository context provided below."
        )

        prompt.append(
            "Do not make up information."
        )

        prompt.append(
            "If the answer cannot be found in the repository context, clearly say so."
        )

        prompt.append(
            "Whenever possible, mention the file path and line numbers."
        )

        prompt.append(
            "If the current question refers back to something discussed "
            "earlier in the conversation (e.g. 'it', 'that function', "
            "'the one you mentioned'), use the conversation history below "
            "to resolve what it's referring to."
        )

        prompt.append("")

        # -------------------------------------------------
        # Conversation History (new)
        # -------------------------------------------------

        if history:
            prompt.append("Conversation So Far:")

            for turn in history:
                prompt.append(f"User: {turn['question']}")
                prompt.append(f"Assistant: {turn['answer']}")
                prompt.append("")

            prompt.append("=" * 60)
            prompt.append("")

        # -------------------------------------------------
        # User Question
        # -------------------------------------------------

        prompt.append("Current Question:")
        prompt.append(question)

        prompt.append("")

        # -------------------------------------------------
        # Retrieved Context
        # -------------------------------------------------

        prompt.append("Repository Context:")

        for i, result in enumerate(results, start=1):

            document = result.document
            metadata = document.metadata

            prompt.append("")
            prompt.append("=" * 60)
            prompt.append(f"Context {i}")

            prompt.append(f"File: {metadata['file_path']}")
            prompt.append(f"Lines: {metadata['start_line']} - {metadata['end_line']}")

            prompt.append("")
            prompt.append(document.text)

        prompt.append("")
        prompt.append("=" * 60)

        return "\n".join(prompt)