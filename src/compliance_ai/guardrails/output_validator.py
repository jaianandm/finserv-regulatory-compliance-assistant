import re
from typing import Dict, List


class ComplianceOutputValidator:
    """
    Validates the compliance assessment output.

    Checks:
    - Required sections exist
    - Citations used in answer are present in retrieved citations
    - High-risk transactions are not incorrectly marked as Allowed
    """

    REQUIRED_SECTIONS = [
        "risk_rating",
        "applicable_regulations",
        "risk_rationale",
        "required_actions",
        "missing_information",
        "compliance_decision",
        "audit_summary",
    ]

    def validate(
        self,
        assessment_text: str,
        citations: List[Dict],
        parsed_transaction: Dict,
    ) -> Dict:
        issues = []

        section_issues = self._validate_required_sections(assessment_text)
        citation_issues = self._validate_citations(assessment_text, citations)
        decision_issues = self._validate_decision_alignment(
            assessment_text=assessment_text,
            parsed_transaction=parsed_transaction,
        )

        issues.extend(section_issues)
        issues.extend(citation_issues)
        issues.extend(decision_issues)

        return {
            "is_valid": len(issues) == 0,
            "issues": issues,
            "used_citations": self._extract_used_citations(assessment_text),
            "available_citations": [
                citation.get("citation_id", "") for citation in citations
            ],
            "recommended_decision": self._recommended_decision(parsed_transaction),
        }

    def _validate_required_sections(self, assessment_text: str) -> List[str]:
        issues = []
        lower_text = assessment_text.lower()

        for section in self.REQUIRED_SECTIONS:
            if section.lower() not in lower_text:
                issues.append(f"Missing required section: {section}")

        return issues

    def _extract_used_citations(self, assessment_text: str) -> List[str]:
        matches = re.findall(r"\[C\d+\]", assessment_text)
        return sorted(set(match.replace("[", "").replace("]", "") for match in matches))

    def _validate_citations(
        self,
        assessment_text: str,
        citations: List[Dict],
    ) -> List[str]:
        issues = []

        used_citations = self._extract_used_citations(assessment_text)
        available_citations = {
            citation.get("citation_id", "") for citation in citations
        }

        for citation_id in used_citations:
            if citation_id not in available_citations:
                issues.append(f"Used citation {citation_id} is not available in retrieved citations.")

        if citations and not used_citations:
            issues.append("Assessment does not use citation IDs, even though citations are available.")

        return issues

    def _validate_decision_alignment(
        self,
        assessment_text: str,
        parsed_transaction: Dict,
    ) -> List[str]:
        issues = []

        lower_text = assessment_text.lower()
        risk_indicators = parsed_transaction.get("risk_indicators", [])

        high_risk_indicators = {
            "non_kyc_counterparty",
            "high_risk_jurisdiction",
            "large_exposure",
            "no_appropriateness_assessment",
        }

        has_high_risk = any(
            indicator in risk_indicators for indicator in high_risk_indicators
        )

        if has_high_risk and "compliance_decision" in lower_text:
            if "allowed" in lower_text and "block" not in lower_text and "escalate" not in lower_text:
                issues.append(
                    "High-risk indicators detected, but assessment appears to allow the transaction."
                )

        return issues

    def _recommended_decision(self, parsed_transaction: Dict) -> str:
        risk_indicators = parsed_transaction.get("risk_indicators", [])

        if (
            "non_kyc_counterparty" in risk_indicators
            and "high_risk_jurisdiction" in risk_indicators
        ):
            return "Block / Escalate"

        if "large_exposure" in risk_indicators:
            return "Needs Review"

        if "no_appropriateness_assessment" in risk_indicators:
            return "Block / Escalate"

        if "priority_sector_reporting" in risk_indicators:
            return "Needs Review"

        return "Needs Review"