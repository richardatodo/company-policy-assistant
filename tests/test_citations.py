import pytest

from app.rag.citations import (
    CitationValidator,
    CitationValidationError,
)
from app.schemas.llm_response import GeneratedCitation


@pytest.fixture
def validator():
    return CitationValidator(policy_dir="policies")


def test_valid_annual_leave_citation(validator):
    citation = GeneratedCitation(
        doc_id="01_annual_leave_policy",
        section="5",
        quote="Up to 5 unused days may be carried over into the next calendar year.",
    )

    result = validator.validate([citation])

    assert len(result) == 1
    assert result[0].doc_id == "01_annual_leave_policy"


def test_invalid_quote_is_rejected(validator):
    citation = GeneratedCitation(
        doc_id="01_annual_leave_policy",
        section="5",
        quote="Employees can carry over 15 days.",
    )

    with pytest.raises(CitationValidationError):
        validator.validate([citation])


def test_wrong_section_is_rejected(validator):
    citation = GeneratedCitation(
        doc_id="01_annual_leave_policy",
        section="99",
        quote="Up to 5 unused days.",
    )

    with pytest.raises(CitationValidationError):
        validator.validate([citation])


def test_unknown_document_is_rejected(validator):
    citation = GeneratedCitation(
        doc_id="unknown_policy",
        section="5",
        quote="Some policy text.",
    )

    with pytest.raises(CitationValidationError):
        validator.validate([citation])


def test_empty_citations_are_rejected(validator):
    with pytest.raises(CitationValidationError):
        validator.validate([])