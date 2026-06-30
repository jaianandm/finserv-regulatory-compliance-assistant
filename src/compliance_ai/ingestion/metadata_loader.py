from pathlib import Path
import pandas as pd


REQUIRED_COLUMNS = [
    "document_id",
    "relative_path",
    "file_name",
    "jurisdiction",
    "region_cluster",
    "regulator",
    "regulation_family",
    "document_type",
    "document_title",
    "version_date",
    "effective_date",
    "source_url",
]


def load_document_metadata(metadata_csv_path: str | Path) -> list[dict]:
    metadata_csv_path = Path(metadata_csv_path)

    if not metadata_csv_path.exists():
        raise FileNotFoundError(f"Metadata CSV not found: {metadata_csv_path}")

    df = pd.read_csv(metadata_csv_path)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required metadata columns: {missing_columns}")

    df = df.fillna("")

    records = []
    for _, row in df.iterrows():
        record = row.to_dict()

        # Chroma metadata supports simple scalar values only
        clean_record = {
            key: str(value) if value is not None else ""
            for key, value in record.items()
        }

        records.append(clean_record)

    return records