import re
from typing import Dict


class PIIRedactor:
    """
    Basic PII redactor for prototype.

    Production version can be extended with:
    - Microsoft Presidio
    - spaCy NER
    - domain-specific entity recognizers
    - tokenization vault for reversible masking
    """

    def __init__(self):
        self.patterns: Dict[str, str] = {
            "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            "PHONE": r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b",
            "IPV4": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
            "PAN": r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
            "AADHAAR": r"\b\d{4}\s?\d{4}\s?\d{4}\b",
            "ACCOUNT_NUMBER": r"\b(?:account|acct|a/c)[\s:.-]*\d{6,18}\b",
        }

    def redact(self, text: str) -> str:
        if not text:
            return ""

        redacted_text = text

        for label, pattern in self.patterns.items():
            redacted_text = re.sub(
                pattern,
                f"[REDACTED_{label}]",
                redacted_text,
                flags=re.IGNORECASE,
            )

        return redacted_text

    def detect(self, text: str) -> Dict[str, int]:
        detections = {}

        if not text:
            return detections

        for label, pattern in self.patterns.items():
            matches = re.findall(pattern, text, flags=re.IGNORECASE)
            detections[label] = len(matches)

        return detections