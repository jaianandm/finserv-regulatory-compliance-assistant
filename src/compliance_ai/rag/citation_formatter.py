from typing import List, Dict


def build_context_with_citations(retrieved_chunks: List[Dict]) -> str:
    """
    Builds a context block for the LLM.
    Each chunk is tagged with citation information.
    """
    context_blocks = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        metadata = chunk.get("metadata", {})

        citation_id = f"C{index}"

        document_title = metadata.get("document_title", "Unknown Document")
        regulator = metadata.get("regulator", "Unknown Regulator")
        jurisdiction = metadata.get("jurisdiction", "Unknown Jurisdiction")
        page_number = metadata.get("page_number", "Unknown Page")
        source_url = metadata.get("source_url", "")
        chunk_id = metadata.get("chunk_id", chunk.get("id", ""))

        block = f"""
[Citation ID: {citation_id}]
Document: {document_title}
Regulator: {regulator}
Jurisdiction: {jurisdiction}
Page: {page_number}
Chunk ID: {chunk_id}
Source URL: {source_url}

Content:
{chunk.get("text", "")}
"""
        context_blocks.append(block.strip())

    return "\n\n---\n\n".join(context_blocks)


def format_citations(retrieved_chunks: List[Dict]) -> List[Dict]:
    """
    Returns structured citations for UI/API response.
    """
    citations = []

    for index, chunk in enumerate(retrieved_chunks, start=1):
        metadata = chunk.get("metadata", {})

        citations.append(
            {
                "citation_id": f"C{index}",
                "document_title": metadata.get("document_title", ""),
                "regulator": metadata.get("regulator", ""),
                "jurisdiction": metadata.get("jurisdiction", ""),
                "page_number": metadata.get("page_number", ""),
                "chunk_id": metadata.get("chunk_id", chunk.get("id", "")),
                "source_url": metadata.get("source_url", ""),
                "rerank_score": chunk.get("rerank_score", None),
                "hybrid_score": chunk.get("hybrid_score", None),
            }
        )

    return citations