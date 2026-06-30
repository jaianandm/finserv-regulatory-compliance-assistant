import re
from typing import Dict, List


class TransactionParserTool:
    """
    Lightweight transaction parser for the interview assignment.

    Purpose:
    - Extract important transaction attributes from a natural-language description.
    - Detect jurisdiction and region cluster.
    - Detect instrument type, KYC status, and risk indicators.
    - Build a focused regulatory query for RAG retrieval.

    In production, this can be replaced or enhanced with:
    - schema-based transaction payload validation
    - upstream transaction API integration
    - entity extraction model
    - rules engine
    - jurisdiction routing policy
    """

    def parse(self, transaction_description: str) -> Dict:
        if not transaction_description or not transaction_description.strip():
            raise ValueError("Transaction description cannot be empty.")

        text = transaction_description.lower()

        parsed = {
            "original_description": transaction_description,
            "amount": self._extract_amount(transaction_description),
            "jurisdiction_hint": self._detect_jurisdiction(text),
            "region_cluster": self._detect_region_cluster(text),
            "instrument_type": self._detect_instrument_type(text),
            "counterparty_kyc_status": self._detect_kyc_status(text),
            "customer_type": self._detect_customer_type(text),
            "risk_indicators": self._detect_risk_indicators(text),
        }

        return parsed

    def build_regulatory_query(self, parsed_transaction: Dict) -> str:
        """
        Builds a focused query for regulatory retrieval.

        Instead of sending only the raw transaction description, this expands
        the query with compliance-specific terms such as enhanced due diligence,
        appropriateness assessment, priority sector lending, or large exposure.
        """

        risk_indicators = parsed_transaction.get("risk_indicators", [])
        instrument_type = parsed_transaction.get("instrument_type", "unknown")
        jurisdiction = parsed_transaction.get("jurisdiction_hint", "unknown")
        kyc_status = parsed_transaction.get("counterparty_kyc_status", "not_specified")
        customer_type = parsed_transaction.get("customer_type", "not_specified")
        amount = parsed_transaction.get("amount", "not_specified")

        base_query = (
            "Identify applicable regulatory obligations, risk controls, required actions, "
            "and compliance risk for the following transaction. "
            f"Transaction: {parsed_transaction['original_description']}. "
            f"Amount: {amount}. "
            f"Jurisdiction: {jurisdiction}. "
            f"Instrument type: {instrument_type}. "
            f"Customer type: {customer_type}. "
            f"KYC status: {kyc_status}. "
            f"Risk indicators: {', '.join(risk_indicators)}. "
        )

        query_expansion_terms: List[str] = []

        if "non_kyc_counterparty" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "customer due diligence",
                    "know your customer",
                    "identity verification",
                    "beneficial owner",
                    "KYC verification",
                    "CDD",
                ]
            )

        if "high_risk_jurisdiction" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "high risk jurisdiction",
                    "enhanced due diligence",
                    "risk categorisation",
                    "risk categorization",
                    "ongoing monitoring",
                    "enhanced monitoring",
                ]
            )

        if "cross_border" in risk_indicators or instrument_type == "payment":
            query_expansion_terms.extend(
                [
                    "wire transfer",
                    "cross border remittance",
                    "cross-border payment",
                    "payment transaction",
                    "record keeping",
                    "transaction monitoring",
                    "originator beneficiary information",
                ]
            )

        if "complex_product" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "appropriateness assessment",
                    "complex product",
                    "retail client",
                    "investment product",
                    "execution-only requirements",
                    "client knowledge and experience",
                ]
            )

        if "no_appropriateness_assessment" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "appropriateness assessment required",
                    "without appropriateness assessment",
                    "non-advised services",
                    "retail investor protection",
                ]
            )

        if "priority_sector_reporting" in risk_indicators or "nbfc" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "priority sector lending",
                    "NBFC",
                    "reporting requirement",
                    "eligible category",
                    "priority sector classification",
                    "lending target",
                ]
            )

        if "large_exposure" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "large exposure",
                    "capital adequacy",
                    "counterparty credit risk",
                    "Basel III",
                    "exposure limit",
                    "risk weighted assets",
                ]
            )

        if "derivative" == instrument_type:
            query_expansion_terms.extend(
                [
                    "derivative trade",
                    "counterparty exposure",
                    "counterparty credit risk",
                    "large exposure framework",
                    "capital requirement",
                ]
            )

        if "retail_customer" in risk_indicators:
            query_expansion_terms.extend(
                [
                    "retail customer",
                    "retail client",
                    "investor protection",
                    "suitability",
                    "best interest",
                ]
            )

        if query_expansion_terms:
            deduplicated_terms = self._deduplicate_terms(query_expansion_terms)
            base_query += "Focus retrieval on: " + ", ".join(deduplicated_terms) + "."

        return base_query

    def _extract_amount(self, text: str) -> str:
        amount_pattern = (
            r"([$€₹]?\s?\d+(?:\.\d+)?)\s?"
            r"(million|m|billion|bn|crore|lakh)?"
        )

        match = re.search(amount_pattern, text, flags=re.IGNORECASE)

        if not match:
            return "not_specified"

        value = match.group(1).strip()
        unit = match.group(2) or ""

        # Normalize common shorthand
        normalized_unit = unit.strip()
        if normalized_unit.lower() == "m":
            normalized_unit = "million"
        elif normalized_unit.lower() == "bn":
            normalized_unit = "billion"

        return f"{value} {normalized_unit}".strip()

    def _detect_jurisdiction(self, text: str) -> str:
        if any(
            keyword in text
            for keyword in [
                "rbi",
                "india",
                "indian",
                "nbfc",
                "priority sector",
                "psl",
                "kyc",
                "pml act",
            ]
        ):
            return "India"

        if any(
            keyword in text
            for keyword in [
                "mifid",
                "mifir",
                "esma",
                "europe",
                "eu",
                "european union",
                "retail client",
                "appropriateness assessment",
            ]
        ):
            return "European Union"

        if any(
            keyword in text
            for keyword in [
                "sec",
                "finra",
                "us ",
                "u.s.",
                "usa",
                "united states",
                "regulation best interest",
                "reg bi",
                "broker-dealer",
            ]
        ):
            return "United States"

        if any(
            keyword in text
            for keyword in [
                "basel",
                "tier 1",
                "tier one",
                "capital adequacy",
                "large exposure",
                "risk weighted assets",
            ]
        ):
            return "Global"

        # Assignment sample scenario:
        # Cross-border payment to a non-KYC entity in a high-risk jurisdiction.
        # Since RBI KYC is part of the selected dataset, route this to India by default.
        if any(
            keyword in text
            for keyword in [
                "cross-border",
                "cross border",
                "non-kyc",
                "non kyc",
                "high-risk jurisdiction",
                "high risk jurisdiction",
            ]
        ):
            return "India"

        return "Unknown"

    def _detect_region_cluster(self, text: str) -> str:
        jurisdiction = self._detect_jurisdiction(text)

        mapping = {
            "India": "india",
            "European Union": "europe",
            "United States": "us",
            "Global": "global",
        }

        return mapping.get(jurisdiction, "global")

    def _detect_instrument_type(self, text: str) -> str:
        if "derivative" in text:
            return "derivative"

        if any(
            keyword in text
            for keyword in [
                "payment",
                "remittance",
                "wire transfer",
                "cross-border",
                "cross border",
                "transfer",
            ]
        ):
            return "payment"

        if any(
            keyword in text
            for keyword in [
                "investment",
                "complex product",
                "retail customer investment",
                "financial instrument",
            ]
        ):
            return "investment_product"

        if any(
            keyword in text
            for keyword in [
                "loan",
                "lending",
                "nbfc",
                "priority sector",
                "psl",
            ]
        ):
            return "lending"

        return "unknown"

    def _detect_kyc_status(self, text: str) -> str:
        if any(
            keyword in text
            for keyword in [
                "non-kyc",
                "non kyc",
                "not kyc",
                "without kyc",
                "kyc not verified",
                "non-kyc verified",
                "non kyc verified",
            ]
        ):
            return "not_verified"

        if any(
            keyword in text
            for keyword in [
                "kyc verified",
                "kyc-compliant",
                "kyc compliant",
                "verified entity",
                "verified counterparty",
            ]
        ):
            return "verified"

        return "not_specified"

    def _detect_customer_type(self, text: str) -> str:
        if "retail customer" in text:
            return "retail_customer"

        if "retail client" in text:
            return "retail_client"

        if any(keyword in text for keyword in ["corporate", "company", "entity"]):
            return "corporate_or_entity"

        if any(keyword in text for keyword in ["nbfc"]):
            return "nbfc"

        return "not_specified"

    def _detect_risk_indicators(self, text: str) -> List[str]:
        indicators: List[str] = []

        keyword_map = {
            "cross_border": [
                "cross-border",
                "cross border",
                "international",
                "overseas",
                "foreign",
            ],
            "high_risk_jurisdiction": [
                "high-risk jurisdiction",
                "high risk jurisdiction",
                "high-risk country",
                "high risk country",
            ],
            "non_kyc_counterparty": [
                "non-kyc",
                "non kyc",
                "not kyc",
                "without kyc",
                "kyc not verified",
                "non-kyc verified",
                "non kyc verified",
            ],
            "large_exposure": [
                "large exposure",
                "exceeding large exposure",
                "exposure threshold",
                "large exposure threshold",
            ],
            "complex_product": [
                "complex product",
                "complex financial product",
                "structured product",
            ],
            "no_appropriateness_assessment": [
                "without appropriateness assessment",
                "no appropriateness assessment",
                "appropriateness assessment not performed",
                "appropriateness not assessed",
            ],
            "priority_sector_reporting": [
                "priority sector",
                "priority sector reporting",
                "psl",
            ],
            "nbfc": [
                "nbfc",
            ],
            "retail_customer": [
                "retail customer",
                "retail client",
                "retail investor",
            ],
            "intra_group": [
                "intra-group",
                "intra group",
                "intragroup",
            ],
        }

        for indicator, keywords in keyword_map.items():
            if any(keyword in text for keyword in keywords):
                indicators.append(indicator)

        if not indicators:
            indicators.append("none_detected")

        return indicators

    def _deduplicate_terms(self, terms: List[str]) -> List[str]:
        seen = set()
        deduplicated = []

        for term in terms:
            normalized = term.strip().lower()

            if normalized and normalized not in seen:
                seen.add(normalized)
                deduplicated.append(term)

        return deduplicated