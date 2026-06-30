from compliance_ai.retrieval.vector_store import ChromaVectorStore
from compliance_ai.retrieval.bm25_search import BM25Searcher
from compliance_ai.retrieval.reranker import CrossEncoderReranker


class HybridRetriever:
    def __init__(
        self,
        vector_store: ChromaVectorStore,
        bm25_searcher: BM25Searcher,
        reranker: CrossEncoderReranker | None = None,
        semantic_weight: float = 0.65,
        keyword_weight: float = 0.35,
    ):
        self.vector_store = vector_store
        self.bm25_searcher = bm25_searcher
        self.reranker = reranker
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight

    def _normalize_scores(
        self,
        items: list[dict],
        score_key: str,
        output_key: str,
    ) -> list[dict]:
        if not items:
            return items

        scores = [float(item.get(score_key, 0.0)) for item in items]
        min_score = min(scores)
        max_score = max(scores)

        for item in items:
            raw_score = float(item.get(score_key, 0.0))

            if max_score == min_score:
                normalized_score = 1.0
            else:
                normalized_score = (
                    raw_score - min_score
                ) / (
                    max_score - min_score
                )

            item[output_key] = normalized_score

        return items

    def retrieve(
        self,
        query: str,
        semantic_top_k: int = 8,
        keyword_top_k: int = 8,
        final_top_k: int = 5,
        where: dict | None = None,
        enable_reranking: bool = True,
    ) -> list[dict]:
        semantic_results = self.vector_store.search(
            query=query,
            top_k=semantic_top_k,
            where=where,
        )

        for item in semantic_results:
            distance = float(item.get("distance", 1.0))
            item["semantic_raw_score"] = 1.0 / (1.0 + distance)
            item["retrieval_sources"] = ["semantic"]

        semantic_results = self._normalize_scores(
            semantic_results,
            score_key="semantic_raw_score",
            output_key="semantic_score",
        )

        keyword_results = self.bm25_searcher.search(
            query=query,
            top_k=keyword_top_k,
            where=where,
        )

        for item in keyword_results:
            item["retrieval_sources"] = ["keyword"]

        keyword_results = self._normalize_scores(
            keyword_results,
            score_key="bm25_score",
            output_key="keyword_score",
        )

        combined = {}

        for item in semantic_results:
            combined[item["id"]] = {
                **item,
                "semantic_score": item.get("semantic_score", 0.0),
                "keyword_score": 0.0,
            }

        for item in keyword_results:
            if item["id"] in combined:
                existing = combined[item["id"]]
                existing["keyword_score"] = item.get("keyword_score", 0.0)

                existing_sources = set(existing.get("retrieval_sources", []))
                existing_sources.add("keyword")
                existing["retrieval_sources"] = list(existing_sources)
            else:
                combined[item["id"]] = {
                    **item,
                    "semantic_score": 0.0,
                    "keyword_score": item.get("keyword_score", 0.0),
                }

        candidates = []

        for item in combined.values():
            item["hybrid_score"] = (
                self.semantic_weight * float(item.get("semantic_score", 0.0))
                + self.keyword_weight * float(item.get("keyword_score", 0.0))
            )

            candidates.append(item)

        candidates.sort(
            key=lambda item: item["hybrid_score"],
            reverse=True,
        )

        pre_rerank_candidates = candidates[: semantic_top_k + keyword_top_k]

        if enable_reranking and self.reranker:
            return self.reranker.rerank(
                query=query,
                candidates=pre_rerank_candidates,
                top_k=final_top_k,
            )

        return pre_rerank_candidates[:final_top_k]