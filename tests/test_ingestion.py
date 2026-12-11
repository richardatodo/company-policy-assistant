from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.rag.loader import load_policies
from app.rag.chunker import chunk_policies

ROOT = Path(__file__).resolve().parents[1]


def test_loads_all_ten_policy_documents():
    docs = load_policies(ROOT / "policies")
    assert len(docs) == 10
    assert docs[0].doc_id == "01_annual_leave_policy"


def test_chunks_preserve_document_and_section_metadata():
    docs = load_policies(ROOT / "policies")
    chunks = chunk_policies(docs)
    assert chunks
    annual_entitlement = [c for c in chunks
                          if c.doc_id == "01_annual_leave_policy" and c.section == "3"]
    assert annual_entitlement
    assert any("20 working days" in c.content for c in annual_entitlement)


def test_every_chunk_has_required_citation_metadata():
    chunks = chunk_policies(load_policies(ROOT / "policies"))
    for chunk in chunks:
        assert chunk.doc_id.endswith("policy")
        assert chunk.section
        assert chunk.source.endswith(".md")
        assert chunk.content.strip()


def test_exact_source_text_is_retained():
    docs = load_policies(ROOT / "policies")
    chunks = chunk_policies(docs)
    source = next(d for d in docs if d.doc_id == "08_parental_leave_policy").text
    paternity = [c for c in chunks if c.doc_id == "08_parental_leave_policy" and c.section == "2"]
    assert paternity
    assert any("10 working days" in c.content for c in paternity)
    assert "10 working days" in source
