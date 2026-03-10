"""Mock LLM provider that generates template-based responses.

For v1, this creates structured responses that show the retrieved context
transparently. When Ollama or another LLM is connected, this gets swapped out.
"""

from app.providers.base import LLMProvider


class MockLLMProvider(LLMProvider):
    """Template-based response generator for educational demonstration.

    Instead of generating real LLM responses, this provider creates structured
    responses that clearly show how the retrieved context would be used.
    This makes the RAG pipeline transparent and educational.
    """

    async def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        # Extract the context and question from the prompt
        context_marker = "Context:"
        question_marker = "Question:"

        context = ""
        question = ""

        lines = prompt.split("\n")
        current_section = None

        for line in lines:
            if line.strip().startswith(context_marker):
                current_section = "context"
                context = line.replace(context_marker, "").strip()
            elif line.strip().startswith(question_marker):
                current_section = "question"
                question = line.replace(question_marker, "").strip()
            elif current_section == "context":
                context += "\n" + line
            elif current_section == "question":
                question += " " + line.strip()

        context = context.strip()
        question = question.strip()

        if not context:
            return (
                "⚠️ **No context was retrieved for this query.**\n\n"
                "This means the retrieval step didn't find relevant chunks. "
                "Try:\n"
                "- Rephrasing your question\n"
                "- Using a different retrieval strategy\n"
                "- Checking that the document has been indexed\n"
                "- Adjusting metadata filters\n\n"
                "*This is a mock LLM response. Connect Ollama for real generation.*"
            )

        # Build a structured educational response
        # Summarize key points from context
        context_sentences = [s.strip() for s in context.split(".") if len(s.strip()) > 20]
        key_points = context_sentences[:5]

        response_parts = [
            f"📋 **Based on the retrieved context, here is a synthesized answer:**\n",
        ]

        if key_points:
            response_parts.append("**Key information found:**")
            for i, point in enumerate(key_points, 1):
                response_parts.append(f"{i}. {point.strip()}.")
            response_parts.append("")

        response_parts.extend([
            "---",
            "*🔧 This is a **mock LLM response** generated from templates.*",
            "*Connect an LLM provider (e.g., Ollama) for real AI-generated answers.*",
            "*The retrieved context above shows what a real LLM would use to answer.*",
        ])

        return "\n".join(response_parts)

    def get_name(self) -> str:
        return "Mock LLM (Template-based)"

    def is_available(self) -> bool:
        return True
