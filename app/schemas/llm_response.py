"""Structured response expected from the Gemini model."""

from pydantic import BaseModel, Field


class GeneratedCitation(BaseModel):
    doc_id: str = Field(
        description="Policy filename without the .md extension."
    )
    section: str = Field(
        description="Top-level numbered policy section."
    )
    quote: str = Field(
        description="Exact supporting text copied from the policy."
    )


class GeminiDraft(BaseModel):
    answered: bool = Field(
        description="True only when the supplied evidence supports the answer."
    )
    answer: str = Field(
        description="Concise employee-facing answer."
    )
    citations: list[GeneratedCitation] = Field(
        description="Exact supporting policy citations."
    )
