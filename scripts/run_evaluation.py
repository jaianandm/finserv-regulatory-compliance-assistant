import os
import sys
import logging
from pathlib import Path

import yaml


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
from compliance_ai.evaluation.evaluate_rag import RAGEvaluator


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

    if config["llm"].get("provider") == "ollama":
        llm_client = OllamaLLMClient(
            model_name=config["llm"]["model_name"],
            base_url=config["llm"]["base_url"],
            temperature=float(config["llm"]["temperature"]),
            max_tokens=int(config["llm"]["max_tokens"]),
        )

    return RAGAnswerGenerator(llm_client=llm_client)


def main() -> None:
    config = load_config()

    retriever = build_retriever(config)
    answer_generator = build_answer_generator(config)

    evaluator = RAGEvaluator(
        retriever=retriever,
        answer_generator=answer_generator,
        config=config,
        project_root=PROJECT_ROOT,
    )

    dataset_path = PROJECT_ROOT / "data" / "evaluation" / "qa_ground_truth.json"
    output_json_path = PROJECT_ROOT / "data" / "evaluation" / "evaluation_results.json"
    output_report_path = PROJECT_ROOT / "data" / "evaluation" / "evaluation_report.md"

    evaluation_result = evaluator.evaluate_dataset(dataset_path)

    evaluator.save_results(
        evaluation_result=evaluation_result,
        output_path=output_json_path,
    )

    evaluator.save_markdown_report(
        evaluation_result=evaluation_result,
        output_path=output_report_path,
    )

    print("\nEvaluation completed.")
    print(f"JSON results saved to: {output_json_path}")
    print(f"Markdown report saved to: {output_report_path}")

    print("\nSummary:")
    print(evaluation_result["summary"])


if __name__ == "__main__":
    main()