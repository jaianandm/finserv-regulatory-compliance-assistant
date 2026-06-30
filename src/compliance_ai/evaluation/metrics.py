from typing import Dict, List
import re

from sentence_transformers import SentenceTransformer, util


class RAGEvaluationMetrics:
    def __init__(self, embedding_model_name: str):
        self.embedding_model = SentenceTransformer(embedding_model_name)

    def calculate_answer_relevance(
        self,
        question: str,
        answer: str,
    ) -> float:
        if not question.strip() or not answer.strip():
            return 0.0

        question_embedding = self.embedding_model.encode(question, convert_to_tensor=True)
        answer_embedding = self.embedding_model.encode(answer, convert_to_tensor=True)

        score = util.cos_sim(question_embedding, answer_embedding).item()
        return round(float(score), 4)

    def calculate_context_precision(
        self,
        retrieved_chunks: List[Dict],
        expected_document_ids: List[str],
    ) -> float:
        if not retrieved_chunks:
            return 0.0

        relevant_count = 0

        for chunk in retrieved_chunks:
            metadata = chunk.get("metadata", {})
            document_id = metadata.get("document_id", "")

            if document_id in expected_document_ids:
                relevant_count += 1

        score = relevant_count / len(retrieved_chunks)
        return round(score, 4)

    def calculate_context_recall(
        self,
        retrieved_chunks: List[Dict],
        must_have_terms: List[str],
    ) -> float:
        if not must_have_terms:
            return 1.0

        combined_context = " ".join(
            chunk.get("text", "") for chunk in retrieved_chunks
        ).lower()

        matched_terms = 0

        for term in must_have_terms:
            if term.lower() in combined_context:
                matched_terms += 1

        score = matched_terms / len(must_have_terms)
        return round(score, 4)

    def calculate_faithfulness_proxy(
        self,
        answer: str,
        citations: List[Dict],
    ) -> float:
        """
        Simple custom faithfulness proxy:
        - Checks whether answer uses available citation IDs.
        - Checks whether cited IDs exist in retrieved citations.

        This is not a legal truth validator. It is a lightweight automated check
        for citation-grounded responses.
        """

        if not answer.strip():
            return 0.0

        if not citations:
            return 0.0

        used_citations = set(
            item.replace("[", "").replace("]", "")
            for item in re.findall(r"\[C\d+\]", answer)
        )

        available_citations = {
            citation.get("citation_id", "") for citation in citations
        }

        if not used_citations:
            return 0.0

        valid_used = used_citations.intersection(available_citations)

        score = len(valid_used) / len(used_citations)
        return round(score, 4)

    def calculate_term_coverage(
        self,
        answer: str,
        must_have_terms: List[str],
    ) -> float:
        if not must_have_terms:
            return 1.0

        answer_lower = answer.lower()
        matched_terms = 0

        for term in must_have_terms:
            if term.lower() in answer_lower:
                matched_terms += 1

        score = matched_terms / len(must_have_terms)
        return round(score, 4)