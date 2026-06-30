import sys
from pathlib import Path
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


from compliance_ai.retrieval.vector_store import ChromaVectorStore


def load_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "app_config.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def print_results(query: str, results: list[dict]) -> None:
    print("\n" + "=" * 100)
    print(f"QUERY: {query}")
    print("=" * 100)

    if not results:
        print("No results found.")
        return

    for idx, result in enumerate(results, start=1):
        metadata = result["metadata"]

        print(f"\nResult {idx}")
        print("-" * 80)
        print(f"Document     : {metadata.get('document_title', '')}")
        print(f"Regulator    : {metadata.get('regulator', '')}")
        print(f"Jurisdiction : {metadata.get('jurisdiction', '')}")
        print(f"Page         : {metadata.get('page_number', '')}")
        print(f"Chunk ID     : {metadata.get('chunk_id', '')}")
        print(f"Source URL   : {metadata.get('source_url', '')}")
        print(f"Distance     : {result['distance']}")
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

    test_queries = [
        "What are the Know Your Customer requirements for high risk customers?",
        "What are the Tier 1 capital requirements under Basel III?",
        "When is appropriateness assessment required under MiFID II?",
        "What are the priority sector lending requirements for NBFCs?",
        "What is Regulation Best Interest for retail customers?",
    ]

    for query in test_queries:
        results = vector_store.search(query=query, top_k=3)
        print_results(query, results)


if __name__ == "__main__":
    main()