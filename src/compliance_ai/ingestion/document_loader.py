from pathlib import Path
from pypdf import PdfReader


def load_pdf_pages(pdf_path: str | Path) -> list[dict]:
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    reader = PdfReader(str(pdf_path))
    pages = []

    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        cleaned_text = " ".join(text.split())

        if cleaned_text:
            pages.append(
                {
                    "page_number": page_index,
                    "text": cleaned_text,
                }
            )

    return pages