from typing import Dict, List

from compliance_ai.rag.citation_formatter import (
    build_context_with_citations,
    format_citations,
)


class RAGAnswerGenerator:
    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def _build_prompt(self, question: str, context: str) -> str:
        return f"""
You are an AI Regulatory Compliance Assistant for a financial services company.

Your job:
- Answer the user's regulatory question using ONLY the provided context.
- Do not use outside knowledge.
- Provide clear regulatory reasoning.
- Always include citation IDs like [C1], [C2] next to claims.
- Use only citations that directly support the answer.
- Do not include a regulation in "Applicable Regulations" just because it appears in the context.
- Ignore retrieved context that is from an unrelated jurisdiction or unrelated regulatory topic.
- If multiple jurisdictions appear in the context, clearly separate them and do not mix obligations.
- If the context is insufficient, say: "The available regulatory context is insufficient to answer fully."
- Do not invent regulation names, thresholds, dates, or obligations.
- Keep the answer audit-ready and concise.

User Question:
{question}

Retrieved Regulatory Context:
{context}

Return the answer in this format:

Answer:
<direct answer>

Applicable Regulations:
- <regulation/framework with citation>

Reasoning:
- <short reasoning with citation>

Compliance Notes:
- <actionable note if applicable>

Limitations:
- <mention if context is incomplete>

Citations Used:
- [C1] <document title>, page <page number>
- [C2] <document title>, page <page number>
"""

    def _fallback_answer(
        self,
        question: str,
        retrieved_chunks: List[Dict],
        error_message: str | None = None,
    ) -> str:
        """
        Fallback answer if local LLM is not available.
        This keeps the prototype usable during setup.
        """
        lines = []
        lines.append("Answer:")
        lines.append(
            "The system retrieved relevant regulatory context, but the local LLM was not available to generate a full natural-language answer."
        )

        if error_message:
            lines.append(f"\nLLM Error: {error_message}")

        lines.append("\nMost Relevant Regulatory Evidence:")

        for index, chunk in enumerate(retrieved_chunks, start=1):
            metadata = chunk.get("metadata", {})
            text_preview = chunk.get("text", "")[:500]

            lines.append(
                f"\n[C{index}] {metadata.get('document_title', '')}, "
                f"Regulator: {metadata.get('regulator', '')}, "
                f"Jurisdiction: {metadata.get('jurisdiction', '')}, "
                f"Page: {metadata.get('page_number', '')}"
            )
            lines.append(f"Evidence: {text_preview}...")

        lines.append("\nLimitations:")
        lines.append(
            "This is an extractive fallback response. Start Ollama/local LLM to generate the final audit-ready answer."
        )

        return "\n".join(lines)

    def answer(
        self,
        question: str,
        retrieved_chunks: List[Dict],
    ) -> Dict:
        if not retrieved_chunks:
            return {
                "question": question,
                "answer": "No relevant regulatory context was found for the question.",
                "citations": [],
                "status": "no_context",
            }

        context = build_context_with_citations(retrieved_chunks)
        citations = format_citations(retrieved_chunks)

        prompt = self._build_prompt(question=question, context=context)

        if self.llm_client is None:
            answer_text = self._fallback_answer(
                question=question,
                retrieved_chunks=retrieved_chunks,
                error_message="No LLM client configured.",
            )

            return {
                "question": question,
                "answer": answer_text,
                "citations": citations,
                "status": "fallback",
            }

        try:
            answer_text = self.llm_client.generate(prompt)

            return {
                "question": question,
                "answer": answer_text,
                "citations": citations,
                "status": "success",
            }

        except Exception as error:
            answer_text = self._fallback_answer(
                question=question,
                retrieved_chunks=retrieved_chunks,
                error_message=str(error),
            )

            return {
                "question": question,
                "answer": answer_text,
                "citations": citations,
                "status": "fallback",
            }