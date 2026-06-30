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
from compliance_ai.agents.compliance_checker import CrewAIComplianceChecker
from compliance_ai.guardrails.compliance_guardrail import ComplianceGuardrail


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


def print_result(result: dict, elapsed_time: float) -> None:
    print("\nSTATUS:")
    print(result.get("status", "unknown"))

    print("\nPARSED TRANSACTION:")
    parsed_transaction = result.get("parsed_transaction", {})
    if parsed_transaction:
        for key, value in parsed_transaction.items():
            print(f"- {key}: {value}")
    else:
        print("- No parsed transaction available.")

    print("\nREGULATORY QUERY:")
    print(result.get("regulatory_query", ""))

    print("\nASSESSMENT:")
    print(result.get("assessment", "No assessment generated."))

    print("\nCITATIONS:")
    citations = result.get("citations", [])

    if not citations:
        print("- No citations found.")
    else:
        for citation in citations:
            print(
                f"- {citation.get('citation_id', '')} | "
                f"{citation.get('document_title', '')} | "
                f"{citation.get('jurisdiction', '')} | "
                f"Page {citation.get('page_number', '')} | "
                f"{citation.get('source_url', '')}"
            )

    print("\nGUARDRAIL NOTES:")
    print(result.get("guardrail_notes", "No guardrail notes available."))

    print("\nGUARDRAIL VALIDATION:")
    validation = result.get("guardrail_validation", {})

    if validation:
        print(f"- is_valid: {validation.get('is_valid')}")
        print(f"- recommended_decision: {validation.get('recommended_decision')}")
        print(f"- used_citations: {validation.get('used_citations')}")
        print(f"- available_citations: {validation.get('available_citations')}")

        issues = validation.get("issues", [])
        if issues:
            print("- issues:")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print("- issues: none")
    else:
        print("- No validation details available.")

    print(f"\nElapsed time: {elapsed_time:.2f} seconds")


def main() -> None:
    config = load_config()

    retriever = build_retriever(config)

    checker = CrewAIComplianceChecker(
        config=config,
        retriever=retriever,
    )

    guardrail = ComplianceGuardrail()

    sample_transactions = [
        "Cross-border payment of $2M to a non-KYC verified entity in a high-risk jurisdiction",
        "Retail customer investment in a complex product without appropriateness assessment under MiFID II",
        "NBFC lending transaction requiring priority sector reporting under RBI guidelines",
        "Intra-group derivative trade exceeding large exposure threshold under Basel III",
    ]

    # Start with one transaction during testing to avoid long local LLM runtime.
    # Change this to sample_transactions to test all scenarios.
    transactions_to_test = sample_transactions[:1]

    for transaction in transactions_to_test:
        print("\n" + "=" * 120)
        print(f"TRANSACTION: {transaction}")
        print("=" * 120)

        start_time = time.time()

        result = checker.check_transaction(transaction)

        # Apply guardrails after CrewAI assessment
        result = guardrail.apply(result)

        elapsed_time = time.time() - start_time

        print_result(result, elapsed_time)

    print("\n" + "=" * 120)
    print("Transaction compliance checker test completed.")
    print("=" * 120)


if __name__ == "__main__":
    main()