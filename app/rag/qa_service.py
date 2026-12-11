"""Orchestrate retrieval, grounded generation and citation validation."""

from app.rag.retriever import PolicyRetriever
from app.rag.generator import GeminiGenerator
from app.rag.citations import CitationValidator

REFUSAL_MESSAGE = (
    "The policy documents do not contain information about this."
)


class PolicyQAService:
    def __init__(self, policy_dir: str = "policies", top_k: int = 8):
        self.retriever = PolicyRetriever(policy_dir=policy_dir)
        self.generator = GeminiGenerator()
        self.citation_validator = CitationValidator(policy_dir=policy_dir)
        self.top_k = top_k

    def ask(self, question: str) -> dict:
        """Answer a question using verified policy evidence."""
        evidence = self.retriever.retrieve(
            question=question,
            top_k=self.top_k,
        )

        draft = self.generator.generate(
            question=question,
            evidence=evidence,
        )

        if not draft.answered:
            return {
                "question": question,
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": [],
            }

        if not draft.answer.strip():
            raise ValueError("Gemini generated an empty answer.")

        verified_citations = self.citation_validator.validate(
            draft.citations
        )

        return {
            "question": question,
            "answered": True,
            "answer": draft.answer,
            "citations": [
                citation.model_dump()
                for citation in verified_citations
            ],
        }