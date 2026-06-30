import re
from rank_bm25 import BM25Okapi


class BM25Searcher:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.tokenized_corpus = [
            self._tokenize(chunk["text"])
            for chunk in chunks
        ]

        self.bm25 = BM25Okapi(self.tokenized_corpus)

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())

    def _matches_where_filter(self, metadata: dict, where: dict | None) -> bool:
        if not where:
            return True

        for key, expected_value in where.items():
            if str(metadata.get(key, "")) != str(expected_value):
                return False

        return True

    def search(
        self,
        query: str,
        top_k: int = 5,
        where: dict | None = None,
    ) -> list[dict]:
        if not query.strip():
            return []

        query_tokens = self._tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        ranked_indices = scores.argsort()[::-1]

        results = []
        for index in ranked_indices:
            score = float(scores[index])

            if score <= 0:
                continue

            chunk = self.chunks[index]
            metadata = chunk["metadata"]

            if not self._matches_where_filter(metadata, where):
                continue

            results.append(
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "metadata": metadata,
                    "bm25_score": score,
                }
            )

            if len(results) >= top_k:
                break

        return results