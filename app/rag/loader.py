"""Load Markdown policy documents while preserving stable source identifiers."""
from dataclasses import dataclass
from pathlib import Path
import re

@dataclass(frozen=True)
class PolicyDocument:
    doc_id: str
    source: str
    text: str


def load_policies(policy_dir: str | Path) -> list[PolicyDocument]:
    """Load all .md policies in deterministic order.

    doc_id is the filename without its .md extension, as required by API_CONTRACT.md.
    Empty directories and unreadable/empty policy files fail loudly rather than
    silently building an incomplete knowledge base.
    """
    directory = Path(policy_dir)
    if not directory.exists() or not directory.is_dir():
        raise FileNotFoundError(f"Policy directory does not exist: {directory}")

    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise ValueError(f"No Markdown policy documents found in {directory}")

    documents: list[PolicyDocument] = []
    for path in paths:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"Policy document is empty: {path.name}")
        documents.append(PolicyDocument(
            doc_id=path.stem,
            source=path.name,
            text=text,
        ))
    return documents
