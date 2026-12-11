"""Print a compact ingestion report for the supplied policy corpus."""
from pathlib import Path
from collections import Counter
from .loader import load_policies
from .chunker import chunk_policies


def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    docs = load_policies(project_root / "policies")
    chunks = chunk_policies(docs)
    counts = Counter(chunk.doc_id for chunk in chunks)
    print(f"Loaded documents: {len(docs)}")
    print(f"Created chunks:   {len(chunks)}")
    for doc in docs:
        print(f"- {doc.doc_id}: {counts[doc.doc_id]} chunks")

if __name__ == "__main__":
    main()
