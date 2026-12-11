# Company Policy Q&A Assistant

A retrieval-augmented assistant for the Kestrel Nova Ltd policy corpus.

## Phase 1: policy ingestion

This phase loads the 10 supplied Markdown policies and splits them by numbered
level-two headings (`## 1. ...`). Every chunk retains `doc_id`, `section`,
`section_title`, `source`, and exact source content so later answers can cite
the original policy and section.

### Requirements

- Python 3.10+

### Setup

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Inspect the ingested corpus

Run from the repository root:

```bash
python -m app.rag.inspect_corpus
```

### Run tests

```bash
pytest -q
```

### Chunking design

- Split at top-level numbered Markdown sections to preserve citation boundaries.
- Keep section title, section number, document ID and source filename as metadata.
- Keep paragraphs and bullet lists together where practical.
- Default maximum is 220 words per chunk, with 35-word overlap when a section
  needs multiple chunks. Small sections remain intact.
- Retain preamble text as section `0` rather than silently discarding it.

No embeddings, vector database, LLM calls or API endpoints are implemented in
Phase 1. Those are subsequent phases.

## Evaluation questions

The 15 supplied questions are preserved in `evaluation/test_questions.csv`.
