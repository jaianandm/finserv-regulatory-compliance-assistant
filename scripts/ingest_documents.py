import sys
from pathlib import Path
import yaml
from tqdm import tqdm


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


from compliance_ai.ingestion.metadata_loader import load_document_metadata
from compliance_ai.ingestion.document_loader import load_pdf_pages
from compliance_ai.ingestion.chunker import chunk_document_pages
from compliance_ai.retrieval.vector_store import ChromaVectorStore


def load_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "app_config.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def main() -> None:
    config = load_config()

    metadata_csv = PROJECT_ROOT / config["paths"]["metadata_csv"]
    chroma_dir = PROJECT_ROOT / config["paths"]["chroma_persist_dir"]

    collection_name = config["vector_store"]["collection_name"]
    embedding_model = config["embedding"]["model_name"]

    chunk_size = int(config["chunking"]["chunk_size"])
    chunk_overlap = int(config["chunking"]["chunk_overlap"])

    print("Loading metadata...")
    metadata_records = load_document_metadata(metadata_csv)

    vector_store = ChromaVectorStore(
        persist_dir=str(chroma_dir),
        collection_name=collection_name,
        embedding_model=embedding_model,
    )

    total_chunks = 0
    failed_documents = []

    for metadata in tqdm(metadata_records, desc="Ingesting documents"):
        relative_path = metadata["relative_path"]
        pdf_path = PROJECT_ROOT / relative_path

        try:
            pages = load_pdf_pages(pdf_path)

            chunks = chunk_document_pages(
                pages=pages,
                base_metadata=metadata,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )

            vector_store.upsert_chunks(chunks)
            total_chunks += len(chunks)

            print(
                f"\nIngested: {metadata['file_name']} "
                f"| Pages: {len(pages)} "
                f"| Chunks: {len(chunks)}"
            )

        except Exception as error:
            failed_documents.append(
                {
                    "file": metadata.get("file_name", relative_path),
                    "error": str(error),
                }
            )

            print(f"\nFailed: {relative_path} | Error: {error}")

    print("\nIngestion completed.")
    print(f"Total chunks ingested: {total_chunks}")
    print(f"Total records in Chroma collection: {vector_store.count()}")

    if failed_documents:
        print("\nFailed documents:")
        for item in failed_documents:
            print(f"- {item['file']}: {item['error']}")


if __name__ == "__main__":
    main()