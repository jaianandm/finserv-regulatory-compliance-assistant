import json
from typing import Dict, List

from crewai import Agent, Task, Crew, Process, LLM

from compliance_ai.rag.citation_formatter import (
    build_context_with_citations,
    format_citations,
)
from compliance_ai.tools.transaction_parser_tool import TransactionParserTool


class CrewAIComplianceChecker:
    """
    Agentic compliance checker using CrewAI.

    Flow:
    1. Parse transaction description
    2. Derive region/jurisdiction metadata filter
    3. Query hybrid RAG retriever
    4. Pass retrieved regulatory evidence to CrewAI agent
    5. Produce structured compliance assessment with citations
    """

    def __init__(
        self,
        config: dict,
        retriever,
    ):
        self.config = config
        self.retriever = retriever
        self.parser = TransactionParserTool()
        self.llm = self._build_llm()

    def _build_llm(self):
        llm_config = self.config.get("llm", {})

        provider = llm_config.get("provider", "ollama")
        model_name = llm_config.get("model_name", "llama3.1:8b")
        base_url = llm_config.get("base_url", "http://localhost:11434")
        temperature = float(llm_config.get("temperature", 0.1))
        max_tokens = int(llm_config.get("max_tokens", 450))

        if provider != "ollama":
            raise ValueError(
                "CrewAIComplianceChecker currently expects llm.provider='ollama'."
            )

        crewai_model_name = (
            model_name
            if model_name.startswith("ollama/")
            else f"ollama/{model_name}"
        )

        return LLM(
            model=crewai_model_name,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _build_agent(self) -> Agent:
        return Agent(
            role="Regulatory Compliance Assessment Agent",
            goal=(
                "Assess financial transaction compliance risk using only retrieved "
                "regulatory evidence and produce audit-ready outputs with citations."
            ),
            backstory=(
                "You are a senior compliance AI agent supporting a financial services "
                "compliance team across India, EU, US, and Basel regulatory regimes. "
                "You never invent obligations. You only use provided regulatory context."
            ),
            llm=self.llm,
            verbose=False,
            allow_delegation=False,
        )

    def _build_task(
        self,
        agent: Agent,
        transaction_description: str,
        parsed_transaction: Dict,
        regulatory_context: str,
    ) -> Task:
        task_description = f"""
You are assessing the compliance risk of a financial transaction.

Transaction Description:
{transaction_description}

Parsed Transaction:
{json.dumps(parsed_transaction, indent=2)}

Retrieved Regulatory Evidence:
{regulatory_context}

Instructions:
- Use ONLY the retrieved regulatory evidence.
- Do not use outside knowledge.
- Do not invent thresholds, laws, dates, or obligations.
- Use citation IDs like [C1], [C2] for every regulatory claim.
- If the evidence is insufficient, clearly state what information is missing.
- Do not mix unrelated jurisdictions.
- If the transaction is ambiguous, list missing fields and conservative assumptions.
- Provide a structured compliance assessment.

Return exactly in this format:

risk_rating: Low | Medium | High | Critical

applicable_regulations:
- regulation_name: <name>
  jurisdiction: <jurisdiction>
  citation: <citation id>

risk_rationale:
- <reason with citation>

required_actions:
- <action with citation>

missing_information:
- <field or clarification needed>

compliance_decision:
<Allowed | Needs Review | Block / Escalate>

audit_summary:
<brief audit-ready summary>
"""

        return Task(
            description=task_description,
            expected_output=(
                "A structured compliance assessment with risk rating, applicable "
                "regulations, risk rationale, required actions, missing information, "
                "decision, audit summary, and citations."
            ),
            agent=agent,
        )

    def _fallback_assessment(
        self,
        transaction_description: str,
        parsed_transaction: Dict,
        regulatory_query: str,
        retrieved_chunks: List[Dict],
        error_message: str,
    ) -> Dict:
        citations = format_citations(retrieved_chunks)

        fallback_text = [
            "risk_rating: Needs Review",
            "",
            "applicable_regulations:",
        ]

        for citation in citations:
            fallback_text.append(
                f"- regulation_name: {citation.get('document_title', '')}"
            )
            fallback_text.append(
                f"  jurisdiction: {citation.get('jurisdiction', '')}"
            )
            fallback_text.append(
                f"  citation: {citation.get('citation_id', '')}"
            )

        fallback_text.extend(
            [
                "",
                "risk_rationale:",
                "- Retrieved regulatory context is available, but CrewAI generation failed.",
                "",
                "required_actions:",
                "- Review retrieved citations manually before making the compliance decision.",
                "",
                "missing_information:",
                "- Confirm full transaction payload fields: counterparty name, destination jurisdiction, beneficiary details, beneficial owner details, sanctions status, KYC documents, and transaction purpose.",
                "",
                "compliance_decision:",
                "Needs Review",
                "",
                "audit_summary:",
                f"CrewAI assessment fallback triggered. Error: {error_message}",
            ]
        )

        return {
            "transaction_description": transaction_description,
            "parsed_transaction": parsed_transaction,
            "regulatory_query": regulatory_query,
            "assessment": "\n".join(fallback_text),
            "citations": citations,
            "status": "fallback",
            "error": error_message,
        }

    def check_transaction(self, transaction_description: str) -> Dict:
        parsed_transaction = self.parser.parse(transaction_description)
        regulatory_query = self.parser.build_regulatory_query(parsed_transaction)

        region_cluster = parsed_transaction.get("region_cluster", "global")
        where_filter = {"region_cluster": region_cluster}

        retrieved_chunks = self.retriever.retrieve(
            query=regulatory_query,
            semantic_top_k=int(self.config["retrieval"]["semantic_top_k"]),
            keyword_top_k=int(self.config["retrieval"]["keyword_top_k"]),
            final_top_k=int(self.config["retrieval"]["final_top_k"]),
            where=where_filter,
            enable_reranking=bool(self.config["retrieval"]["enable_reranking"]),
        )

        regulatory_context = build_context_with_citations(retrieved_chunks)
        citations = format_citations(retrieved_chunks)

        if not retrieved_chunks:
            return {
                "transaction_description": transaction_description,
                "parsed_transaction": parsed_transaction,
                "regulatory_query": regulatory_query,
                "assessment": (
                    "risk_rating: Needs Review\n\n"
                    "applicable_regulations:\n"
                    "- No applicable regulation retrieved\n\n"
                    "risk_rationale:\n"
                    "- No relevant regulatory evidence was found.\n\n"
                    "required_actions:\n"
                    "- Compliance officer should manually review the transaction.\n\n"
                    "missing_information:\n"
                    "- Confirm jurisdiction, instrument type, customer type, KYC status, and counterparty details.\n\n"
                    "compliance_decision:\n"
                    "Needs Review\n\n"
                    "audit_summary:\n"
                    "No relevant regulatory evidence was retrieved from the vector store."
                ),
                "citations": [],
                "status": "no_context",
            }

        try:
            agent = self._build_agent()

            task = self._build_task(
                agent=agent,
                transaction_description=transaction_description,
                parsed_transaction=parsed_transaction,
                regulatory_context=regulatory_context,
            )

            crew = Crew(
                agents=[agent],
                tasks=[task],
                process=Process.sequential,
                verbose=False,
            )

            result = crew.kickoff()

            return {
                "transaction_description": transaction_description,
                "parsed_transaction": parsed_transaction,
                "regulatory_query": regulatory_query,
                "assessment": str(result),
                "citations": citations,
                "status": "success",
            }

        except Exception as error:
            return self._fallback_assessment(
                transaction_description=transaction_description,
                parsed_transaction=parsed_transaction,
                regulatory_query=regulatory_query,
                retrieved_chunks=retrieved_chunks,
                error_message=str(error),
            )