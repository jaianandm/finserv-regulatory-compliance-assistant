import requests
import streamlit as st


DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="FinServ Compliance AI",
    page_icon="⚖️",
    layout="wide",
)


def call_api(method: str, url: str, payload: dict | None = None, timeout: int = 180):
    try:
        if method.upper() == "GET":
            response = requests.get(url, timeout=timeout)
        else:
            response = requests.post(url, json=payload, timeout=timeout)

        response.raise_for_status()
        return response.json(), None

    except requests.exceptions.RequestException as error:
        return None, str(error)


def render_citations(citations: list[dict]):
    if not citations:
        st.info("No citations returned.")
        return

    citation_rows = []

    for citation in citations:
        citation_rows.append(
            {
                "Citation ID": citation.get("citation_id", ""),
                "Document": citation.get("document_title", ""),
                "Jurisdiction": citation.get("jurisdiction", ""),
                "Regulator": citation.get("regulator", ""),
                "Page": citation.get("page_number", ""),
                "Source URL": citation.get("source_url", ""),
            }
        )

    st.dataframe(citation_rows, use_container_width=True)


def render_guardrails(result: dict):
    guardrail_notes = result.get("guardrail_notes")
    validation = result.get("guardrail_validation", {})

    if guardrail_notes:
        st.subheader("Guardrail Summary")
        st.code(guardrail_notes, language="text")

    if validation:
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Output Valid", str(validation.get("is_valid", "")))

        with col2:
            st.metric(
                "Recommended Decision",
                validation.get("recommended_decision", "N/A"),
            )

        with col3:
            issues = validation.get("issues", [])
            st.metric("Validation Issues", len(issues))

        if validation.get("issues"):
            st.warning("Validation issues detected:")
            for issue in validation["issues"]:
                st.write(f"- {issue}")
        else:
            st.success("No validation issues detected.")


def main():
    st.title("⚖️ FinServ Regulatory Compliance Assistant")
    st.caption(
        "AI Architect assignment demo: RAG, CrewAI, FastAPI, citations, guardrails, and evaluation-ready workflow."
    )

    with st.sidebar:
        st.header("Configuration")

        api_base_url = st.text_input(
            "FastAPI Base URL",
            value=DEFAULT_API_BASE_URL,
        )

        st.markdown("---")
        st.markdown("### Region Filter")

        region_options = {
            "India / RBI": "india",
            "Europe / EU": "europe",
            "United States": "us",
            "Global / Basel": "global",
            "No filter": None,
        }

        selected_region_label = st.selectbox(
            "Region",
            options=list(region_options.keys()),
            index=0,
        )

        selected_region = region_options[selected_region_label]

        st.markdown("---")
        st.caption("Start FastAPI first:")
        st.code("python scripts/run_api.py", language="bash")

    tab_health, tab_qa, tab_transaction, tab_samples = st.tabs(
        [
            "Health",
            "Regulatory Q&A",
            "Transaction Checker",
            "Sample Transactions",
        ]
    )

    with tab_health:
        st.header("API Health Check")

        if st.button("Check API Health"):
            health_url = f"{api_base_url}/health"
            data, error = call_api("GET", health_url, timeout=30)

            if error:
                st.error(f"API health check failed: {error}")
            else:
                st.success("API is healthy.")
                st.json(data)

    with tab_qa:
        st.header("Regulatory Q&A")

        default_question = (
            "What are the Know Your Customer requirements for high risk customers?"
        )

        question = st.text_area(
            "Enter regulatory question",
            value=default_question,
            height=120,
        )

        if st.button("Ask Regulatory Question"):
            if not question.strip():
                st.warning("Please enter a question.")
            else:
                payload = {
                    "question": question,
                    "region_cluster": selected_region,
                }

                with st.spinner("Retrieving regulatory context and generating answer..."):
                    data, error = call_api(
                        "POST",
                        f"{api_base_url}/ask",
                        payload=payload,
                        timeout=300,
                    )

                if error:
                    st.error(f"Failed to get answer: {error}")
                else:
                    st.subheader("Answer")
                    st.markdown(data.get("answer", ""))

                    st.subheader("Citations")
                    render_citations(data.get("citations", []))

                    with st.expander("Raw API Response"):
                        st.json(data)

    with tab_transaction:
        st.header("Transaction Compliance Checker")

        default_transaction = (
            "Cross-border payment of $2M to a non-KYC verified entity "
            "in a high-risk jurisdiction"
        )

        transaction_description = st.text_area(
            "Enter transaction description",
            value=default_transaction,
            height=120,
        )

        if st.button("Check Transaction Compliance"):
            if not transaction_description.strip():
                st.warning("Please enter a transaction description.")
            else:
                payload = {
                    "transaction_description": transaction_description,
                }

                with st.spinner(
                    "Running parser, RAG retrieval, CrewAI assessment, and guardrails..."
                ):
                    data, error = call_api(
                        "POST",
                        f"{api_base_url}/check-transaction",
                        payload=payload,
                        timeout=480,
                    )

                if error:
                    st.error(f"Transaction check failed: {error}")
                else:
                    st.subheader("Status")
                    st.success(data.get("status", "unknown"))

                    st.subheader("Parsed Transaction")
                    st.json(data.get("parsed_transaction", {}))

                    st.subheader("Regulatory Query")
                    st.code(data.get("regulatory_query", ""), language="text")

                    st.subheader("Compliance Assessment")
                    st.code(data.get("assessment", ""), language="yaml")

                    st.subheader("Citations")
                    render_citations(data.get("citations", []))

                    render_guardrails(data)

                    with st.expander("Raw API Response"):
                        st.json(data)

    with tab_samples:
        st.header("Sample Transactions")

        samples = [
            {
                "Scenario": "Cross-border payment",
                "Description": "Cross-border payment of $2M to a non-KYC verified entity in a high-risk jurisdiction",
                "Expected Region": "India",
                "Expected Decision": "Block / Escalate",
            },
            {
                "Scenario": "MiFID II complex product",
                "Description": "Retail customer investment in a complex product without appropriateness assessment under MiFID II",
                "Expected Region": "Europe",
                "Expected Decision": "Block / Escalate",
            },
            {
                "Scenario": "RBI PSL / NBFC lending",
                "Description": "NBFC lending transaction requiring priority sector reporting under RBI guidelines",
                "Expected Region": "India",
                "Expected Decision": "Needs Review",
            },
            {
                "Scenario": "Basel III large exposure",
                "Description": "Intra-group derivative trade exceeding large exposure threshold under Basel III",
                "Expected Region": "Global",
                "Expected Decision": "Needs Review / Escalate",
            },
        ]

        st.dataframe(samples, use_container_width=True)


if __name__ == "__main__":
    main()