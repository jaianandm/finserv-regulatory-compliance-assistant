import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# Disable Chroma telemetry noise
os.environ["ANONYMIZED_TELEMETRY"] = "False"
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)


from compliance_ai.retrieval.vector_store import ChromaVectorStore
from compliance_ai.retrieval.bm25_search import BM25Searcher
from compliance_ai.retrieval.reranker import CrossEncoderReranker
from compliance_ai.retrieval.hybrid_retriever import HybridRetriever
from compliance_ai.rag.llm_client import OllamaLLMClient
from compliance_ai.rag.answer_generator import RAGAnswerGenerator
from compliance_ai.agents.compliance_checker import CrewAIComplianceChecker
from compliance_ai.guardrails.compliance_guardrail import ComplianceGuardrail


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class AskRequest(BaseModel):
    question: str = Field(..., min_length=3)
    region_cluster: Optional[str] = Field(
        default=None,
        description="Optional filter: india, europe, us, global",
    )


class TransactionCheckRequest(BaseModel):
    transaction_description: str = Field(..., min_length=5)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    vector_records: int
    llm_provider: str
    reranking_enabled: bool


def load_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "app_config.yaml"

    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def build_retriever(config: dict) -> HybridRetriever:
    vector_store = ChromaVectorStore(
        persist_dir=str(PROJECT_ROOT / config["paths"]["chroma_persist_dir"]),
        collection_name=config["vector_store"]["collection_name"],
        embedding_model=config["embedding"]["model_name"],
    )

    all_chunks = vector_store.get_all_chunks()
    bm25_searcher = BM25Searcher(all_chunks)

    reranker = None
    if config["retrieval"].get("enable_reranking", True):
        reranker = CrossEncoderReranker(
            model_name=config["retrieval"]["reranker_model"]
        )

    retriever = HybridRetriever(
        vector_store=vector_store,
        bm25_searcher=bm25_searcher,
        reranker=reranker,
    )

    return retriever


def build_answer_generator(config: dict) -> RAGAnswerGenerator:
    llm_client = None

    llm_provider = config["llm"].get("provider", "none")

    if llm_provider == "ollama":
        llm_client = OllamaLLMClient(
            model_name=config["llm"]["model_name"],
            base_url=config["llm"]["base_url"],
            temperature=float(config["llm"]["temperature"]),
            max_tokens=int(config["llm"]["max_tokens"]),
        )

    return RAGAnswerGenerator(llm_client=llm_client)


def load_services() -> dict:
    config = load_config()

    retriever = build_retriever(config)
    answer_generator = build_answer_generator(config)

    compliance_checker = CrewAIComplianceChecker(
        config=config,
        retriever=retriever,
    )

    guardrail = ComplianceGuardrail()

    vector_count = retriever.vector_store.count()

    return {
        "config": config,
        "retriever": retriever,
        "answer_generator": answer_generator,
        "compliance_checker": compliance_checker,
        "guardrail": guardrail,
        "vector_count": vector_count,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.services = load_services()
    yield


app = FastAPI(
    title="FinServ Regulatory Compliance Assistant API",
    description="FastAPI backend for RAG-based regulatory Q&A and CrewAI transaction compliance checking.",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health():
    services = app.state.services
    config = services["config"]

    return HealthResponse(
        status="ok",
        app_name=config["app"]["name"],
        vector_records=services["vector_count"],
        llm_provider=config["llm"]["provider"],
        reranking_enabled=bool(config["retrieval"]["enable_reranking"]),
    )


@app.post("/ask")
def ask_regulatory_question(request: AskRequest):
    services = app.state.services
    config = services["config"]
    retriever = services["retriever"]
    answer_generator = services["answer_generator"]

    where_filter = None
    if request.region_cluster:
        where_filter = {"region_cluster": request.region_cluster}

    try:
        retrieved_chunks = retriever.retrieve(
            query=request.question,
            semantic_top_k=int(config["retrieval"]["semantic_top_k"]),
            keyword_top_k=int(config["retrieval"]["keyword_top_k"]),
            final_top_k=int(config["retrieval"]["final_top_k"]),
            where=where_filter,
            enable_reranking=bool(config["retrieval"]["enable_reranking"]),
        )

        result = answer_generator.answer(
            question=request.question,
            retrieved_chunks=retrieved_chunks,
        )

        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to answer regulatory question: {error}",
        )


@app.post("/check-transaction")
def check_transaction(request: TransactionCheckRequest):
    services = app.state.services
    compliance_checker = services["compliance_checker"]
    guardrail = services["guardrail"]

    try:
        result = compliance_checker.check_transaction(
            request.transaction_description
        )

        result = guardrail.apply(result)

        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check transaction compliance: {error}",
        )