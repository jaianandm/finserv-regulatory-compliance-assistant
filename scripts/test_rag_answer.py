import os
import sys
import logging
import time
from pathlib import Path

import yaml


# Disable Chroma telemetry noise
os.environ["ANONYMIZED_TELEMETRY"] = "False"
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


from compliance_ai.retrieval.vector_store import ChromaVectorStore
from compliance_ai.retrieval.bm25_search import BM25Searcher
from compliance_ai.retrieval.reranker import CrossEncoderReranker
from compliance_ai.retrieval.hybrid_retriever import HybridRetriever
from compliance_ai.rag.llm_client import OllamaLLMClient
from compliance_ai.rag.answer_generator import RAGAnswerGenerator


def load_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "app_config.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def build_retriever(config: dict) -> HybridRetriever:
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
    else:
        print("Re-ranking disabled in config.")

    return HybridRetriever(
        vector_store=vector_store,
        bm25_searcher=bm25_searcher,
        reranker=reranker,
    )


def build_answer_generator(config: dict) -> RAGAnswerGenerator:
    llm_client = None

    llm_provider = config["llm"].get("provider", "none")

    if llm_provider == "ollama":
        llm_client = OllamaLLMClient(
            model_name=config["llm"]["model_name"],
            base_url=config["llm"]["base_url"],
            temperature=float(config["llm"]["temperature"]),
            max_tokens=int(config["llm"]["max_tokens"]),
        )
        print(f"LLM provider enabled: Ollama | Model: {config['llm']['model_name']}")
    else:
        print("LLM provider disabled. Fallback citation answer will be used.")

    return RAGAnswerGenerator(llm_client=llm_client)


def print_structured_citations(citations: list[dict]) -> None:
    print("\nSTRUCTURED CITATIONS:")

    if not citations:
        print("- No citations found.")
        return

    for citation in citations:
        print(
            f"- {citation.get('citation_id', '')} | "
            f"{citation.get('document_title', '')} | "
            f"Page {citation.get('page_number', '')} | "
            f"{citation.get('source_url', '')}"
        )


def main() -> None:
    config = load_config()

    retriever = build_retriever(config)
    answer_generator = build_answer_generator(config)

    questions = [
        {
            "question": "What are the Know Your Customer requirements for high risk customers?",
            "where": {"region_cluster": "india"},
        },
        {
            "question": "What are the Tier 1 capital requirements under Basel III?",
            "where": {"region_cluster": "global"},
        },
        {
            "question": "When is appropriateness assessment required under MiFID II?",
            "where": {"region_cluster": "europe"},
        },
        {
            "question": "What are the priority sector lending requirements for NBFCs?",
            "where": {"region_cluster": "india"},
        },
        {
            "question": "What is Regulation Best Interest for retail customers?",
            "where": {"region_cluster": "us"},
        },
    ]

    for item in questions:
        question = item["question"]
        where_filter = item.get("where")

        print("\n" + "=" * 120)
        print(f"QUESTION: {question}")
        print(f"FILTER  : {where_filter}")
        print("=" * 120)

        start_time = time.time()

        retrieved_chunks = retriever.retrieve(
            query=question,
            semantic_top_k=int(config["retrieval"]["semantic_top_k"]),
            keyword_top_k=int(config["retrieval"]["keyword_top_k"]),
            final_top_k=int(config["retrieval"]["final_top_k"]),
            where=where_filter,
            enable_reranking=bool(config["retrieval"]["enable_reranking"]),
        )

        retrieval_time = time.time() - start_time

        print(f"\nRetrieved chunks: {len(retrieved_chunks)}")
        print(f"Retrieval time  : {retrieval_time:.2f} seconds")

        answer_start_time = time.time()

        result = answer_generator.answer(
            question=question,
            retrieved_chunks=retrieved_chunks,
        )

        answer_time = time.time() - answer_start_time

        print(f"Answer time     : {answer_time:.2f} seconds")

        print("\nSTATUS:")
        print(result["status"])

        print("\nANSWER:")
        print(result["answer"])

        print_structured_citations(result["citations"])

    print("\n" + "=" * 120)
    print("RAG answer test completed.")
    print("=" * 120)


if __name__ == "__main__":
    main()