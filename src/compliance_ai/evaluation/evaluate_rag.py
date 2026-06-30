import json
from pathlib import Path
from typing import Dict, List

from compliance_ai.evaluation.metrics import RAGEvaluationMetrics


class RAGEvaluator:
    def __init__(
        self,
        retriever,
        answer_generator,
        config: dict,
        project_root: Path,
    ):
        self.retriever = retriever
        self.answer_generator = answer_generator
        self.config = config
        self.project_root = project_root

        self.metrics = RAGEvaluationMetrics(
            embedding_model_name=config["embedding"]["model_name"]
        )

    def load_dataset(self, dataset_path: str | Path) -> List[Dict]:
        dataset_path = Path(dataset_path)

        if not dataset_path.exists():
            raise FileNotFoundError(f"Evaluation dataset not found: {dataset_path}")

        with open(dataset_path, "r", encoding="utf-8") as file:
            return json.load(file)

    def evaluate_question(self, item: Dict) -> Dict:
        question = item["question"]
        where_filter = {"region_cluster": item["region_cluster"]}

        retrieved_chunks = self.retriever.retrieve(
            query=question,
            semantic_top_k=int(self.config["retrieval"]["semantic_top_k"]),
            keyword_top_k=int(self.config["retrieval"]["keyword_top_k"]),
            final_top_k=int(self.config["retrieval"]["final_top_k"]),
            where=where_filter,
            enable_reranking=bool(self.config["retrieval"]["enable_reranking"]),
        )

        answer_result = self.answer_generator.answer(
            question=question,
            retrieved_chunks=retrieved_chunks,
        )

        answer = answer_result.get("answer", "")
        citations = answer_result.get("citations", [])

        scores = {
            "answer_relevance": self.metrics.calculate_answer_relevance(
                question=question,
                answer=answer,
            ),
            "context_precision": self.metrics.calculate_context_precision(
                retrieved_chunks=retrieved_chunks,
                expected_document_ids=item.get("expected_document_ids", []),
            ),
            "context_recall": self.metrics.calculate_context_recall(
                retrieved_chunks=retrieved_chunks,
                must_have_terms=item.get("must_have_terms", []),
            ),
            "faithfulness_proxy": self.metrics.calculate_faithfulness_proxy(
                answer=answer,
                citations=citations,
            ),
            "answer_term_coverage": self.metrics.calculate_term_coverage(
                answer=answer,
                must_have_terms=item.get("must_have_terms", []),
            ),
        }

        return {
            "id": item["id"],
            "question": question,
            "region_cluster": item["region_cluster"],
            "expected_document_ids": item.get("expected_document_ids", []),
            "retrieved_document_ids": [
                chunk.get("metadata", {}).get("document_id", "")
                for chunk in retrieved_chunks
            ],
            "scores": scores,
            "status": answer_result.get("status", ""),
            "answer": answer,
            "citations": citations,
        }

    def evaluate_dataset(self, dataset_path: str | Path) -> Dict:
        dataset = self.load_dataset(dataset_path)

        results = []

        for item in dataset:
            print(f"Evaluating {item['id']}: {item['question']}")
            result = self.evaluate_question(item)
            results.append(result)

        summary = self._build_summary(results)

        return {
            "summary": summary,
            "results": results,
        }

    def _build_summary(self, results: List[Dict]) -> Dict:
        metric_names = [
            "answer_relevance",
            "context_precision",
            "context_recall",
            "faithfulness_proxy",
            "answer_term_coverage",
        ]

        summary = {
            "total_questions": len(results),
            "metric_averages": {},
            "failures": [],
        }

        for metric in metric_names:
            values = [
                result["scores"][metric]
                for result in results
            ]

            average = sum(values) / len(values) if values else 0.0
            summary["metric_averages"][metric] = round(average, 4)

        for result in results:
            scores = result["scores"]

            if (
                scores["context_precision"] < 0.5
                or scores["context_recall"] < 0.5
                or scores["faithfulness_proxy"] < 0.5
            ):
                summary["failures"].append(
                    {
                        "id": result["id"],
                        "question": result["question"],
                        "scores": scores,
                        "retrieved_document_ids": result["retrieved_document_ids"],
                    }
                )

        return summary

    def save_results(
        self,
        evaluation_result: Dict,
        output_path: str | Path,
    ) -> None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(evaluation_result, file, indent=2)

    def save_markdown_report(
        self,
        evaluation_result: Dict,
        output_path: str | Path,
    ) -> None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        summary = evaluation_result["summary"]
        results = evaluation_result["results"]

        lines = []
        lines.append("# RAG Evaluation Report")
        lines.append("")
        lines.append(f"Total questions evaluated: {summary['total_questions']}")
        lines.append("")
        lines.append("## Metric Averages")
        lines.append("")

        for metric, value in summary["metric_averages"].items():
            lines.append(f"- **{metric}**: {value}")

        lines.append("")
        lines.append("## Failure Analysis")
        lines.append("")

        if not summary["failures"]:
            lines.append("No major failures detected based on configured thresholds.")
        else:
            for failure in summary["failures"]:
                lines.append(f"### {failure['id']}")
                lines.append(f"Question: {failure['question']}")
                lines.append("")
                lines.append("Scores:")
                for metric, value in failure["scores"].items():
                    lines.append(f"- {metric}: {value}")
                lines.append("")
                lines.append(
                    f"Retrieved document IDs: {failure['retrieved_document_ids']}"
                )
                lines.append("")

        lines.append("")
        lines.append("## Per-question Results")
        lines.append("")

        for result in results:
            lines.append(f"### {result['id']} - {result['question']}")
            lines.append("")
            lines.append(f"Region: {result['region_cluster']}")
            lines.append("")
            lines.append("Scores:")
            for metric, value in result["scores"].items():
                lines.append(f"- {metric}: {value}")
            lines.append("")
            lines.append("Retrieved document IDs:")
            lines.append(", ".join(result["retrieved_document_ids"]))
            lines.append("")
            lines.append("Answer:")
            lines.append("```text")
            lines.append(result["answer"][:1500])
            lines.append("```")
            lines.append("")

        with open(output_path, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))