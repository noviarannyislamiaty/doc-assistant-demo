"""Load Markdown, plain-text and PDF documents and split them into citable chunks."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

SUPPORTED_SUFFIXES = (".md", ".markdown", ".txt", ".pdf")
_HEADING_RE = re.compile(r"^(#{1,3})\s+(.*\S)\s*$")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


@dataclass(frozen=True)
class Chunk:
    """One citable passage: a Markdown section, a text block or a PDF page."""

    chunk_id: str
    doc_id: str
    doc_title: str
    section: str
    text: str
    page: int | None = None

    @property
    def citation(self) -> str:
        location = f"{self.doc_title} > {self.section}"
        if self.page is not None and not self.section.lower().startswith("page"):
            location += f" (p. {self.page})"
        return location

    def to_dict(self) -> dict:
        data = asdict(self)
        data["citation"] = self.citation
        return data


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def _split_long(text: str, max_chars: int) -> list[str]:
    """Group paragraphs so that no piece is much longer than max_chars."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    pieces: list[str] = []
    current = ""
    for para in paragraphs:
        if current and len(current) + len(para) + 2 > max_chars:
            pieces.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        pieces.append(current)
    return pieces


def _make_chunks(doc_id, title, section, text, max_chars, page=None) -> list[Chunk]:
    text = text.strip()
    if not text:
        return []
    pieces = _split_long(text, max_chars)
    base = f"{doc_id}#{_slug(section)}"
    if len(pieces) == 1:
        return [Chunk(base, doc_id, title, section, pieces[0], page)]
    return [
        Chunk(f"{base}-part{i}", doc_id, title, f"{section} (part {i})", piece, page)
        for i, piece in enumerate(pieces, start=1)
    ]


def parse_markdown(doc_id: str, text: str, max_chars: int = 1200) -> list[Chunk]:
    text = _COMMENT_RE.sub("", text)
    title = doc_id.replace("-", " ").title()
    sections: list[tuple[str, list[str]]] = []
    current_name = "Overview"
    current_lines: list[str] = []
    for line in text.splitlines():
        match = _HEADING_RE.match(line)
        if match and len(match.group(1)) == 1:
            title = match.group(2)
            continue
        if match:
            sections.append((current_name, current_lines))
            current_name, current_lines = match.group(2), []
        else:
            current_lines.append(line)
    sections.append((current_name, current_lines))

    chunks: list[Chunk] = []
    for name, lines in sections:
        chunks.extend(_make_chunks(doc_id, title, name, "\n".join(lines), max_chars))
    return chunks


def parse_text(doc_id: str, text: str, max_chars: int = 1200) -> list[Chunk]:
    title = doc_id.replace("-", " ").title()
    return _make_chunks(doc_id, title, "Text", text, max_chars)


def parse_pdf(path: Path, max_chars: int = 1200) -> list[Chunk]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            f"{path.name} is a PDF. Install the optional dependency first: pip install pypdf"
        ) from exc
    reader = PdfReader(str(path))
    doc_id = path.stem
    title = (reader.metadata.title if reader.metadata and reader.metadata.title else None) or doc_id
    chunks: list[Chunk] = []
    for number, page in enumerate(reader.pages, start=1):
        chunks.extend(
            _make_chunks(doc_id, title, f"Page {number}", page.extract_text() or "", max_chars, number)
        )
    return chunks


def load_documents(docs_dir: str | Path, max_chars: int = 1200) -> list[Chunk]:
    """Read every supported file in docs_dir (not recursive) in name order."""
    docs_dir = Path(docs_dir)
    if not docs_dir.is_dir():
        raise FileNotFoundError(f"Document folder not found: {docs_dir}")
    chunks: list[Chunk] = []
    for path in sorted(docs_dir.iterdir()):
        suffix = path.suffix.lower()
        if not path.is_file() or suffix not in SUPPORTED_SUFFIXES:
            continue
        if suffix == ".pdf":
            chunks.extend(parse_pdf(path, max_chars))
            continue
        text = path.read_text(encoding="utf-8")
        if suffix in (".md", ".markdown"):
            chunks.extend(parse_markdown(path.stem, text, max_chars))
        else:
            chunks.extend(parse_text(path.stem, text, max_chars))
    if not chunks:
        raise ValueError(f"No readable documents in {docs_dir}")
    ids = [c.chunk_id for c in chunks]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise ValueError(f"Duplicate section names produce clashing ids: {sorted(duplicates)}")
    return chunks
