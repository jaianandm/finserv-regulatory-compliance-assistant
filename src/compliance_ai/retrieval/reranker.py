from sentence_transformers import CrossEncoder


class CrossEncoderReranker:
    def __init__(self, model_name: str):
        self.model = CrossEncoder(model_name)

    def rerank(
        self,
        query: str,
        candidates: list[dict],
        top_k: int = 5,
    ) -> list[dict]:
        if not candidates:
            return []

        pairs = [
            [query, candidate["text"]]
            for candidate in candidates
        ]

        scores = self.model.predict(pairs)

        reranked = []
        for candidate, score in zip(candidates, scores):
            updated_candidate = {
                **candidate,
                "rerank_score": float(score),
            }
            reranked.append(updated_candidate)

        reranked.sort(
            key=lambda item: item["rerank_score"],
            reverse=True,
        )

        return reranked[:top_k]