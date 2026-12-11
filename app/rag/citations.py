"""Validate generated citations against original policy documents."""

import re

from app.rag.loader import load_policies
from app.schemas.llm_response import GeneratedCitation


class CitationValidationError(Exception):
    """Raised when a generated citation cannot be verified."""


def normalize_text(text: str) -> str:
    """Normalize Markdown and whitespace for contract-compatible matching."""

    text = re.sub(r"\*\*|__|`", "", text)
    text = re.sub(r"(?m)^\s*#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*+]\s+", "", text)
    return " ".join(text.split())


class CitationValidator:
    """Verify citation document, section and exact supporting quote."""

    SECTION_PATTERN = re.compile(
        r"^##\s+(\d+)\.\s+(.+?)\s*$",
        re.MULTILINE,
    )

    def __init__(self, policy_dir="policies"):
        documents = load_policies(policy_dir)

        self.documents = {
            document.doc_id: document
            for document in documents
        }

    def get_section_text(
        self,
        doc_id: str,
        section_number: str,
    ) -> str:

        document = self.documents.get(doc_id)

        if document is None:
            raise CitationValidationError(
                f"Unknown policy document: {doc_id}"
            )

        matches = list(
            self.SECTION_PATTERN.finditer(document.text)
        )

        for index, match in enumerate(matches):
            if match.group(1) != section_number:
                continue

            end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(document.text)
            )

            return document.text[match.end():end].strip()

        raise CitationValidationError(
            f"Section {section_number} not found in {doc_id}."
        )

    def validate(
        self,
        citations: list[GeneratedCitation],
    ) -> list[GeneratedCitation]:

        if not citations:
            raise CitationValidationError(
                "An answered response must contain citations."
            )

        validated = []
        seen = set()

        for citation in citations:

            if not citation.quote.strip():
                raise CitationValidationError(
                    "Citation quote cannot be empty."
                )

            section_text = self.get_section_text(
                citation.doc_id,
                citation.section,
            )

            source = normalize_text(section_text)
            quote = normalize_text(citation.quote)

            if not quote or quote not in source:
                raise CitationValidationError(
                    "Citation quote does not match its source: "
                    f"{citation.doc_id}#{citation.section}"
                )

            key = (
                citation.doc_id,
                citation.section,
                citation.quote,
            )

            if key not in seen:
                validated.append(citation)
                seen.add(key)

        return validated
