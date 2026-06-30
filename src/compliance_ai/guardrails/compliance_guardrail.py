from typing import Dict

from compliance_ai.guardrails.pii_redaction import PIIRedactor
from compliance_ai.guardrails.output_validator import ComplianceOutputValidator


class ComplianceGuardrail:
    """
    Runs post-processing guardrails on compliance agent output.

    This does not replace legal/compliance review.
    It makes AI output safer, more consistent, and audit-ready.
    """

    def __init__(self):
        self.pii_redactor = PIIRedactor()
        self.output_validator = ComplianceOutputValidator()

    def redact_text(self, text: str) -> str:
        return self.pii_redactor.redact(text)

    def apply(self, result: Dict) -> Dict:
        assessment = result.get("assessment", "")
        citations = result.get("citations", [])
        parsed_transaction = result.get("parsed_transaction", {})

        pii_detections_input = self.pii_redactor.detect(
            result.get("transaction_description", "")
        )
        pii_detections_output = self.pii_redactor.detect(assessment)

        redacted_assessment = self.pii_redactor.redact(assessment)

        validation_result = self.output_validator.validate(
            assessment_text=redacted_assessment,
            citations=citations,
            parsed_transaction=parsed_transaction,
        )

        guardrail_notes = self._build_guardrail_notes(
            validation_result=validation_result,
            pii_detections_input=pii_detections_input,
            pii_detections_output=pii_detections_output,
        )

        result["assessment"] = redacted_assessment
        result["guardrail_validation"] = validation_result
        result["guardrail_notes"] = guardrail_notes

        return result

    def _build_guardrail_notes(
        self,
        validation_result: Dict,
        pii_detections_input: Dict,
        pii_detections_output: Dict,
    ) -> str:
        lines = []

        lines.append("guardrail_summary:")
        lines.append(f"- output_valid: {validation_result['is_valid']}")
        lines.append(f"- recommended_decision: {validation_result['recommended_decision']}")

        input_pii_total = sum(pii_detections_input.values())
        output_pii_total = sum(pii_detections_output.values())

        lines.append(f"- pii_detected_in_input: {input_pii_total}")
        lines.append(f"- pii_detected_in_output: {output_pii_total}")

        if validation_result["issues"]:
            lines.append("- validation_issues:")
            for issue in validation_result["issues"]:
                lines.append(f"  - {issue}")
        else:
            lines.append("- validation_issues: none")

        return "\n".join(lines)