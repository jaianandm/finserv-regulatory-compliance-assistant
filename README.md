# FinServ Regulatory Compliance Assistant

AI-powered Regulatory Compliance Assistant for financial services compliance teams operating across India, EU, and US regulatory domains.

The solution demonstrates a production-aware architecture and a working prototype for:

- Natural-language regulatory Q&A with citations
- Agentic transaction compliance screening
- Hybrid RAG retrieval using semantic and keyword search
- Re-ranking and source-attributed responses
- Guardrails for PII, citation validation, schema validation, and risk-decision checks
- Automated RAG evaluation using custom metrics

This repository is prepared for the AI Architect technical assessment. The assessment expects an architecture document with diagrams, 3 Architecture Decision Records, code repository with setup/sample outputs, and an evaluation report with custom or RAGAS-style metrics.

---

## 1. Solution Overview

FinServ Global needs a Regulatory Compliance Assistant to help compliance officers search regulatory documents, answer complex questions, and screen transactions for possible regulatory issues.

The prototype implements the core executable slice of the target architecture:

| Capability | Prototype Status |
|---|---|
| Regulatory Q&A | Implemented |
| Transaction screening | Implemented |
| Source citations | Implemented |
| Hybrid search | Implemented |
| Re-ranking | Implemented and configurable |
| Guardrails | Implemented |
| Evaluation framework | Implemented |
| Regulatory change impact | Covered in architecture as future extension |
| Report generation | Covered in architecture as future extension |
| Kubernetes deployment | Covered in architecture as production topology |

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI |
| Demo UI | Streamlit |
| Agent framework | CrewAI |
| Vector database | ChromaDB |
| Keyword search | BM25 / rank-bm25 |
| Embedding model | sentence-transformers/all-MiniLM-L6-v2 |
| Re-ranking | cross-encoder/ms-marco-MiniLM-L-6-v2 |
| Local LLM | Ollama + Llama 3.1 8B |
| PDF parsing | pypdf |
| Evaluation | Custom evaluation framework |
| Observability design | OpenTelemetry, Prometheus, Grafana; LangSmith optional |

The implementation uses open-source data, models, and libraries. Any managed or proprietary services referenced in the architecture are clearly positioned as production options with open-source alternatives.

---

## 3. Repository Structure

```text
AI_Architect_Assignment/
  FinServ_Regulatory_Compliance_Assistant_HLD_TSD_Final.pdf
  README.md
  requirements.txt
  config/
    app_config.yaml
  data/
    regulatory_docs/
      document_metadata.csv
      eu_mifid/
      global_basel/
      india_rbi/
      us_regulations/
    evaluation/
      qa_ground_truth.json
      evaluation_results.json
      evaluation_report.md
  src/
    compliance_ai/
      agents/
      api/
      evaluation/
      guardrails/
      ingestion/
      rag/
      retrieval/
      tools/
      ui/
  scripts/
    ingest_documents.py
    test_vector_search.py
    test_hybrid_retrieval.py
    test_rag_answer.py
    test_transaction_checker.py
    run_api.py
    run_ui.py
    run_evaluation.py
  vectorstore/
    chroma/
  docs/
    adr/
    diagrams/
  screenshots/
```

---

## 4. Regulatory Documents Used

The prototype ingests publicly available regulatory documents across the following regulatory families:

| Region | Regulators / Sources | Example Documents |
|---|---|---|
| India | RBI | KYC Master Direction, Priority Sector Lending, Basel III Capital Regulations |
| Global | BIS Basel Committee | Basel III global framework and post-crisis reforms |
| Europe | EUR-Lex, ESMA | MiFID II, MiFIR, ESMA appropriateness guidelines |
| United States | SEC, GovInfo/eCFR | Regulation Best Interest, 12 CFR Part 217, 12 CFR Part 324 |

Total documents ingested: 11  
Total chunks indexed in Chroma: 1976

---

## 5. Setup Instructions

### 5.1 Recommended Python Version

Use Python 3.11.x.

Do not use Python 3.13 for this prototype because some AI/ML libraries may not yet have stable support.

### 5.2 Create Virtual Environment

```powershell
cd E:\AI_Architect_Assignment
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 5.3 Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5.4 Install and Start Ollama

Install Ollama and pull the local model:

```powershell
ollama pull llama3.1:8b
```

Verify Ollama is running:

```powershell
ollama list
```

The API should be available at:

```text
http://localhost:11434
```

---

## 6. Configuration

Main configuration file:

```text
config/app_config.yaml
```

Important settings:

```yaml
retrieval:
  semantic_top_k: 10
  keyword_top_k: 10
  final_top_k: 4
  enable_reranking: true
  reranker_model: "cross-encoder/ms-marco-MiniLM-L-6-v2"

llm:
  provider: "ollama"
  model_name: "llama3.1:8b"
  base_url: "http://localhost:11434"
  temperature: 0.1
  max_tokens: 450
```

For faster development runs, re-ranking can be temporarily disabled, but it should be enabled for final evidence because the assessment expects a re-ranking step.

---

## 7. Document Ingestion

Run the ingestion pipeline:

```powershell
python scripts/ingest_documents.py
```

Expected output:

```text
Ingestion completed.
Total chunks ingested: 1976
Total records in Chroma collection: 1976
```

The ingestion pipeline performs:

1. Metadata loading from `document_metadata.csv`
2. PDF page extraction using `pypdf`
3. Text cleaning
4. Chunking with configured size and overlap
5. Embedding generation using SentenceTransformers
6. Chroma vector upsert
7. Metadata attachment for citations and filtering

---

## 8. Run Local API

Start FastAPI:

```powershell
python scripts/run_api.py
```

Open Swagger UI:

```text
http://127.0.0.1:8000/docs
```

Available endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /health` | API and vector store health check |
| `POST /ask` | Regulatory Q&A with citations |
| `POST /check-transaction` | Agentic transaction compliance screening |

---

## 9. Run Streamlit UI

Start the API first, then open a second terminal and run:

```powershell
python scripts/run_ui.py
```

Open:

```text
http://localhost:8501
```

The Streamlit UI includes:

- Health check
- Regulatory Q&A
- Transaction Compliance Checker
- Parsed transaction view
- Compliance assessment
- Citations
- Guardrail summary

---

## 10. Test Scripts

### 10.1 Test Hybrid Retrieval

```powershell
python scripts/test_hybrid_retrieval.py
```

### 10.2 Test RAG Answer Generation

```powershell
python scripts/test_rag_answer.py
```

### 10.3 Test Agentic Compliance Checker

```powershell
python scripts/test_transaction_checker.py
```

Sample transaction:

```text
Cross-border payment of $2M to a non-KYC verified entity in a high-risk jurisdiction
```

Expected output includes:

```text
risk_rating: High
compliance_decision: Block / Escalate
applicable_regulations: RBI KYC Direction
citations: C1, C2
```

---

## 11. Evaluation Framework

Run automated evaluation:

```powershell
python scripts/run_evaluation.py
```

Evaluation input:

```text
data/evaluation/qa_ground_truth.json
```

Evaluation outputs:

```text
data/evaluation/evaluation_results.json
data/evaluation/evaluation_report.md
```

The custom framework measures:

| Metric | Description |
|---|---|
| Answer relevance | Semantic similarity between question and generated answer |
| Context precision | Percentage of retrieved chunks from expected documents |
| Context recall | Coverage of expected terms in retrieved context |
| Faithfulness proxy | Checks whether answer uses valid retrieved citations |
| Answer term coverage | Checks whether answer contains expected key terms |

The final dataset contains 15 Q&A pairs with ground truth.

---

## 12. Architecture Document

The enterprise HLD/TSD document is available in the repository root:

```text
FinServ_Regulatory_Compliance_Assistant_HLD_TSD_Final.pdf
```

It covers:

- Executive summary
- Business context and objectives
- Requirements traceability
- Core scenario coverage
- High-level logical architecture
- RAG pipeline design
- Agentic compliance checker workflow
- Data architecture and metadata strategy
- Guardrails
- Security and data residency
- Kubernetes production topology
- Observability and drift detection
- Cost and capacity estimate
- Architecture Decision Records
- Risks, assumptions, and future roadmap

---

## 13. Architecture Decision Records

The HLD/TSD includes the required ADRs:

| ADR | Decision |
|---|---|
| ADR-001 | Vector Database Selection: ChromaDB for prototype |
| ADR-002 | Orchestration Layer: CrewAI selected for agentic compliance checker |
| ADR-003 | Model Hosting Strategy: Local Ollama prototype, self-hosted vLLM/TGI for production |

Each ADR includes:

- Context
- Decision
- Alternatives considered
- Consequences
- Status

---

## 14. Security and Compliance Design

Key controls:

- Regional data residency for India, EU, and US
- No regulated customer data sent to external LLM providers in the prototype
- Local model inference using Ollama
- Production design supports self-hosted model inference using vLLM or TGI
- TLS in transit
- Encryption at rest in production
- RBAC through enterprise IAM/SSO
- PII redaction before output
- Citation validation and no-answer policy
- Full audit logging of inputs, retrieved evidence, outputs, and timestamps

---

## 15. Production Deployment Design

The prototype runs locally, but the production architecture targets regional Kubernetes clusters:

| Region | Cluster Scope |
|---|---|
| India | RBI + Basel documents and India transaction screening |
| EU | MiFID / MiFIR + Basel documents and EU transaction screening |
| US | SEC / CFR + Basel documents and US transaction screening |

Production deployment includes:

- Ingress / WAF
- FastAPI service
- CrewAI agent pods
- RAG retrieval pods
- Regional vector DB / metadata store
- Model serving on GPU node pools
- HPA/KEDA autoscaling
- OpenTelemetry collectors
- Central governance plane for CI/CD, policy-as-code, dashboards, and evaluation baselines

No regulated customer data is replicated across regions by default.

---


## 16. Known Limitations

- Regulatory change impact and report generation are covered in the target architecture but are not implemented as working endpoints in the prototype.
- Local Ollama inference on CPU can be slow for long prompts.
- Chroma is used as a prototype vector store; production may use Milvus, pgvector, OpenSearch vector, or an enterprise-approved vector platform.
- The custom faithfulness metric is a citation-grounding proxy, not a complete legal correctness validator.
- Regulatory decisions should remain human-in-the-loop for final approval.

---

## 17. Future Enhancements

- Add `/regulatory-change-impact` endpoint
- Add `/generate-report` endpoint
- Integrate policy repository and transaction history store
- Add OpenTelemetry traces in code
- Add Langfuse or Phoenix as open-source LLM observability option
- Add batch transaction screening
- Add human approval workflow
- Add Kubernetes manifests and Helm chart
- Add CI/CD pipeline and automated regression evaluation

---

## 18. Evaluation Results

The final evaluation was executed using a 15-question ground-truth dataset.

| Metric | Score |
|---|---:|
| Answer relevance | 0.6783 |
| Context precision | 0.9333 |
| Context recall | 0.85 |
| Faithfulness proxy | 1.0 |
| Answer term coverage | 0.65 |

One failure was detected for the MiFIR question due to retrieval of related MiFID II / ESMA documents instead of the MiFIR source document. This is captured in the failure analysis and documented as an improvement area for metadata filtering and query rewriting.

Evaluation artifacts:
- `data/evaluation/qa_ground_truth.json`
- `data/evaluation/evaluation_results.json`
- `data/evaluation/evaluation_report.md`