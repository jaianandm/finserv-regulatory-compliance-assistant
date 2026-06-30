import sys
from pathlib import Path
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


from compliance_ai.retrieval.vector_store import ChromaVectorStore
from compliance_ai.retrieval.bm25_search import BM25Searcher
from compliance_ai.retrieval.reranker import CrossEncoderReranker
from compliance_ai.retrieval.hybrid_retriever import HybridRetriever


def load_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "app_config.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def print_results(query: str, results: list[dict]) -> None:
    print("\n" + "=" * 110)
    print(f"QUERY: {query}")
    print("=" * 110)

    if not results:
        print("No results found.")
        return

    for idx, result in enumerate(results, start=1):
        metadata = result["metadata"]

        print(f"\nResult {idx}")
        print("-" * 90)
        print(f"Document          : {metadata.get('document_title', '')}")
        print(f"Regulator         : {metadata.get('regulator', '')}")
        print(f"Jurisdiction      : {metadata.get('jurisdiction', '')}")
        print(f"Page              : {metadata.get('page_number', '')}")
        print(f"Chunk ID          : {metadata.get('chunk_id', '')}")
        print(f"Source URL        : {metadata.get('source_url', '')}")
        print(f"Retrieval Sources : {result.get('retrieval_sources', [])}")
        print(f"Semantic Score    : {result.get('semantic_score', 0.0):.4f}")
        print(f"Keyword Score     : {result.get('keyword_score', 0.0):.4f}")
        print(f"Hybrid Score      : {result.get('hybrid_score', 0.0):.4f}")
        print(f"Rerank Score      : {result.get('rerank_score', 0.0):.4f}")

        print("\nText Preview:")
        print(result["text"][:700] + "...")


def main() -> None:
    config = load_config()

    vector_store = ChromaVectorStore(
        persist_dir=str(PROJECT_ROOT / config["paths"]["chroma_persist_dir"]),
        collection_name=config["vector_store"]["collection_name"],
        embedding_model=config["embedding"]["model_name"],
    )

    print(f"Total records in Chroma: {vector_store.count()}")

    print("Loading chunks for BM25 index...")
    all_chunks = vector_store.get_all_chunks()
    print(f"Total chunks loaded for BM25: {len(all_chunks)}")

    bm25_searcher = BM25Searcher(all_chunks)

    reranker = None
    if config["retrieval"].get("enable_reranking", True):
        print("Loading cross-encoder re-ranker...")
        reranker = CrossEncoderReranker(
            model_name=config["retrieval"]["reranker_model"]
        )

    retriever = HybridRetriever(
        vector_store=vector_store,
        bm25_searcher=bm25_searcher,
        reranker=reranker,
    )

    test_queries = [
        "What are the Know Your Customer requirements for high risk customers?",
        "What are the Tier 1 capital requirements under Basel III?",
        "When is appropriateness assessment required under MiFID II?",
        "What are the priority sector lending requirements for NBFCs?",
        "What is Regulation Best Interest for retail customers?",
    ]

    for query in test_queries:
        results = retriever.retrieve(
            query=query,
            semantic_top_k=config["retrieval"]["semantic_top_k"],
            keyword_top_k=config["retrieval"]["keyword_top_k"],
            final_top_k=config["retrieval"]["final_top_k"],
            enable_reranking=config["retrieval"]["enable_reranking"],
        )

        print_results(query, results)


if __name__ == "__main__":
    main()