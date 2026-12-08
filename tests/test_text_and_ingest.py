import pytest

from assistant.ingest import load_documents, parse_markdown, parse_text
from assistant.text import expand, split_sentences, stem, tokenize


@pytest.mark.parametrize(
    "words",
    [
        ("cancel", "cancels", "cancelled", "cancellation", "cancellations"),
        ("book", "books", "booked", "booking"),
        ("reschedule", "rescheduled", "rescheduling"),
        ("refund", "refunds", "refunded"),
        ("charge", "charges", "charged"),
        ("move", "moved", "moving"),
        ("policy", "policies"),
        ("session", "sessions"),
    ],
)
def test_word_forms_share_a_stem(words):
    assert len({stem(w) for w in words}) == 1


def test_tokenize_drops_stopwords_and_keeps_numbers():
    assert tokenize("How much is a 30-minute lesson?") == ["30", stem("minute"), "lesson"]


def test_synonyms_are_symmetric():
    assert stem("session") in expand(stem("lesson"))
    assert stem("lesson") in expand(stem("session"))


def test_split_sentences():
    assert split_sentences("One. Two has 07:00. Three!") == ["One.", "Two has 07:00.", "Three!"]


def test_markdown_sections_become_citable_chunks():
    text = "<!-- note -->\n# Title\n\nIntro text.\n\n## First\n\nAlpha.\n\n### Second\n\nBeta."
    chunks = parse_markdown("doc", text)
    assert [c.section for c in chunks] == ["Overview", "First", "Second"]
    assert chunks[1].citation == "Title > First"
    assert chunks[1].chunk_id == "doc#first"
    assert all("note" not in c.text for c in chunks)


def test_long_sections_are_split_into_parts():
    body = "\n\n".join(f"Paragraph {i} " + "word " * 60 for i in range(6))
    chunks = parse_markdown("doc", f"# T\n\n## Long\n\n{body}", max_chars=500)
    assert len(chunks) > 1
    assert chunks[0].section == "Long (part 1)"
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_plain_text_documents(tmp_path):
    chunks = parse_text("notes", "Some plain text.")
    assert chunks[0].citation == "Notes > Text"


def test_pdf_documents_are_cited_by_page(tmp_path):
    pypdf = pytest.importorskip("pypdf")
    reportlab = pytest.importorskip("reportlab.pdfgen.canvas")
    path = tmp_path / "handbook.pdf"
    canvas = reportlab.Canvas(str(path))
    canvas.drawString(72, 720, "Refunds are paid within ten days.")
    canvas.showPage()
    canvas.drawString(72, 720, "Second page text.")
    canvas.save()
    chunks = load_documents(tmp_path)
    assert [c.section for c in chunks] == ["Page 1", "Page 2"]
    assert "ten days" in chunks[0].text
    assert pypdf


def test_load_documents_errors(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path / "missing")
    with pytest.raises(ValueError):
        load_documents(tmp_path)


def test_demo_corpus_loads(chunks):
    assert len(chunks) == 40
    assert len({c.doc_id for c in chunks}) == 8
