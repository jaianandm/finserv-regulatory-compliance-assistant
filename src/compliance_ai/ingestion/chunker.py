from typing import List, Dict


def chunk_text(
    text: str,
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> List[str]:
    if not text:
        return []

    words = text.split()

    if len(words) <= chunk_size:
        return [" ".join(words)]

    chunks = []
    start = 0

    while start < len(words):
        end = start + chunk_size
        chunk = words[start:end]
        chunks.append(" ".join(chunk))

        if end >= len(words):
            break

        start = end - chunk_overlap

    return chunks


def chunk_document_pages(
    pages: list[dict],
    base_metadata: dict,
    chunk_size: int = 900,
    chunk_overlap: int = 150,
) -> list[dict]:
    all_chunks = []

    for page in pages:
        page_number = page["page_number"]
        page_text = page["text"]

        chunks = chunk_text(
            page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for chunk_index, chunk in enumerate(chunks, start=1):
            chunk_id = (
                f"{base_metadata['document_id']}"
                f"_p{page_number}"
                f"_c{chunk_index}"
            )

            metadata = {
                **base_metadata,
                "page_number": str(page_number),
                "chunk_index": str(chunk_index),
                "chunk_id": chunk_id,
            }

            all_chunks.append(
                {
                    "id": chunk_id,
                    "text": chunk,
                    "metadata": metadata,
                }
            )

    return all_chunks