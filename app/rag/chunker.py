"""Section-aware Markdown chunking with citation metadata."""
from dataclasses import dataclass
import re
from .loader import PolicyDocument

@dataclass(frozen=True)
class PolicyChunk:
    chunk_id: str
    doc_id: str
    section: str
    section_title: str
    source: str
    content: str


HEADING_RE = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$", re.MULTILINE)
WORD_RE = re.compile(r"\S+")


def _split_large_block(text: str, max_words: int, overlap_words: int) -> list[str]:
    """Split a long section by paragraphs, then by words only if necessary."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    blocks: list[str] = []
    current: list[str] = []
    current_count = 0

    def flush():
        nonlocal current, current_count
        if current:
            blocks.append("\n\n".join(current).strip())
            current, current_count = [], 0

    for paragraph in paragraphs:
        words = paragraph.split()
        if len(words) > max_words:
            flush()
            start = 0
            while start < len(words):
                end = min(start + max_words, len(words))
                blocks.append(" ".join(words[start:end]))
                if end == len(words):
                    break
                start = max(0, end - overlap_words)
            continue
        if current_count + len(words) > max_words:
            flush()
        current.append(paragraph)
        current_count += len(words)
    flush()

    # Add a small overlap between adjacent blocks from the same section.
    if overlap_words and len(blocks) > 1:
        overlapped = [blocks[0]]
        for previous, current_block in zip(blocks, blocks[1:]):
            tail = previous.split()[-overlap_words:]
            overlapped.append(" ".join(tail + current_block.split()))
        blocks = overlapped
    return blocks


def chunk_policy(document: PolicyDocument, max_words: int = 220,
                 overlap_words: int = 35) -> list[PolicyChunk]:
    """Create chunks bounded by top-level ## numbered sections.

    Preamble text (including the fictional-document notice and policy title) is
    retained as section "0" so no source text is silently discarded.
    """
    if max_words < 20:
        raise ValueError("max_words must be at least 20")
    if overlap_words < 0 or overlap_words >= max_words:
        raise ValueError("overlap_words must be >= 0 and smaller than max_words")

    matches = list(HEADING_RE.finditer(document.text))
    sections: list[tuple[str, str, str]] = []
    if not matches:
        sections.append(("0", "Document", document.text.strip()))
    else:
        preamble = document.text[:matches[0].start()].strip()
        if preamble:
            sections.append(("0", "Document preamble", preamble))
        for index, match in enumerate(matches):
            end = matches[index + 1].start() if index + 1 < len(matches) else len(document.text)
            body = document.text[match.end():end].strip()
            sections.append((match.group(1), match.group(2), body))

    chunks: list[PolicyChunk] = []
    for section_no, title, body in sections:
        if not body:
            continue
        pieces = _split_large_block(body, max_words, overlap_words)
        for part_no, piece in enumerate(pieces, start=1):
            chunks.append(PolicyChunk(
                chunk_id=f"{document.doc_id}#section-{section_no}#part-{part_no}",
                doc_id=document.doc_id,
                section=section_no,
                section_title=title,
                source=document.source,
                content=piece,
            ))
    return chunks


def chunk_policies(documents: list[PolicyDocument], max_words: int = 220,
                   overlap_words: int = 35) -> list[PolicyChunk]:
    return [chunk for doc in documents
            for chunk in chunk_policy(doc, max_words, overlap_words)]
