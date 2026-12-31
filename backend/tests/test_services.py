import re
from pathlib import Path

import pymupdf
import pytest
from docx import Document

from app.core.config import Settings
from app.core.errors import DocumentError, LLMError
from app.services.chunk_service import ChunkService
from app.services.parser_service import ParserService
from app.services.qualification_service import QualificationService
from tests.conftest import DEMO_DOCUMENTS


def parsed(*pages):
    return {"pages": [{"page_number": n, "text": text} for n, text in enumerate(pages, 1)]}


@pytest.mark.parametrize("value", ['["https://a.fr/", "https://b.fr"]', "https://a.fr/, https://b.fr"])
def test_lists_accept_json_and_commas(monkeypatch, value):
    monkeypatch.setenv("CORS_ORIGINS", value)
    assert Settings(_env_file=None).CORS_ORIGINS == ["https://a.fr", "https://b.fr"]


def test_relative_paths_do_not_depend_on_the_current_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("UPLOAD_DIR", "../data/raw")
    before = Settings(_env_file=None).UPLOAD_DIR
    monkeypatch.chdir(tmp_path)
    assert Settings(_env_file=None).UPLOAD_DIR == before


def test_env_example_lists_every_setting_with_its_default():
    example = (Path(__file__).parents[1] / ".env.example").read_text(encoding="utf-8")
    documented = dict(re.findall(r"^(?:# )?([A-Z][A-Z0-9_]+)=(.*)$", example, re.MULTILINE))
    defaults = {name: field.default for name, field in Settings.model_fields.items()}
    assert documented == {
        name: ",".join(value) if isinstance(value, list)
        else str(value).lower() if isinstance(value, bool)
        else str(value)
        for name, value in defaults.items()
    }


def test_api_keys_are_cleaned(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", " key\n")
    assert Settings(_env_file=None).OPENAI_API_KEY == "key"


def test_docx_tables_are_read():
    text = ParserService.parse_document(str(DEMO_DOCUMENTS / "contract-3.docx"))["text"]
    assert "9 200" in text


def test_pdf_pages(tmp_path):
    path = tmp_path / "contrat.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "ARTICLE 1 - OBJET\nFourniture de chaises")
        doc.new_page().insert_text((72, 72), "ARTICLE 2 - PRIX\n1000 euros")
        doc.save(path)
    result = ParserService.parse_document(str(path))
    assert result["num_pages"] == 2
    chunks = ChunkService().chunk(result)
    assert [(c["section_title"], c["page_number"]) for c in chunks] == [
        ("ARTICLE 1 - OBJET", 1),
        ("ARTICLE 2 - PRIX", 2),
    ]


def _password(doc):
    doc.new_page().insert_text((72, 72), "ARTICLE 1 - OBJET")
    return doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="a", owner_pw="b")


def _scan(doc):
    doc.new_page()
    return doc.tobytes()


@pytest.mark.parametrize(
    "name, content, message",
    [
        ("protege.pdf", _password, "mot de passe"),
        ("scan.pdf", _scan, "OCR"),
        ("abime.docx", lambda doc: b"PK not a real file", "endommagé"),
        ("ancien.doc", lambda doc: b"x", "non pris en charge"),
    ],
)
def test_unusable_documents_say_why(tmp_path, name, content, message):
    path = tmp_path / name
    with pymupdf.open() as doc:
        path.write_bytes(content(doc))
    with pytest.raises(DocumentError, match=message):
        ParserService.parse_document(str(path))


def test_word_heading_styles_give_titles(tmp_path):
    # Word numbers these titles itself: "Article 1" is not in their text
    doc = Document()
    doc.add_paragraph("Entre A et B")
    doc.add_heading("Conditions financières", 1)
    doc.add_heading("Loyer", 2)
    doc.add_paragraph("780 euros par mois")
    doc.add_heading("Révision", 3)
    doc.add_paragraph("Une fois par an")
    doc.save(tmp_path / "bail.docx")
    chunks = ChunkService().chunk(ParserService.parse_document(str(tmp_path / "bail.docx")))
    assert [c["section_title"] for c in chunks] == ["Préambule", "Conditions financières › Loyer"]
    assert "Une fois par an" in chunks[1]["text"]


@pytest.mark.parametrize("entry", ["{} ........ {}", "{}\t{}", "{}\n{}"])
def test_table_of_contents_is_kept_apart(entry):
    titles = ["ARTICLE 1 - OBJET", "ARTICLE 2 - PRIX", "3. DURÉE", "4. RÉSILIATION"]
    contents = "\n".join(entry.format(title, page) for page, title in enumerate(titles, 2))
    body = "\n".join(f"{title}\nContenu" for title in titles)
    chunks = ChunkService().chunk(parsed(f"CONTRAT\n{contents}\nEntre A et B\n{body}"))
    assert [c["section_title"] for c in chunks] == ["Préambule", "Sommaire", "Préambule", *titles]
    assert chunks[2]["text"] == "Entre A et B"


def test_articles_on_one_line_stay_apart():
    lines = [f"Article {n} : Règle {n} du contrat." for n in range(1, 5)]
    assert [c["text"] for c in ChunkService().chunk(parsed("\n".join(lines)))] == lines


@pytest.mark.parametrize("reference", ["Article 7 et suivants.", "Article L. 1242-2 du Code du travail."])
def test_chunks_keep_the_preamble_and_ignore_references_to_articles(reference):
    chunks = ChunkService().chunk(
        parsed(f"Entre A et B\nARTICLE 1 - OBJET\nVoir notamment\n{reference}")
    )
    assert [c["section_title"] for c in chunks] == ["Préambule", "ARTICLE 1 - OBJET"]
    assert reference in chunks[1]["text"]


@pytest.mark.parametrize(
    "heading",
    [
        "ARTICLE 4 - LIVRABLES", "Article 1er : Objet", "Article 12", "ARTICLE N° 4 : PRIX", "Art. 5 - Prix",
        "TITRE II – Exécution", "Annexe A", "3. CRITÈRES D’ÉVALUATION", "5. MISE EN ŒUVRE",
        "2. LOT 1 : GROS ŒUVRE", "IV - DURÉE", "3.1 PRIX TOTAL",
    ],
)
def test_headings_start_a_section(heading):
    chunks = ChunkService().chunk(parsed(f"Introduction\n{heading}\nContenu"))
    assert [c["section_title"] for c in chunks] == ["Préambule", heading]


def test_long_text_is_split_with_overlap_and_nothing_is_lost():
    words = [f"mot{i}" for i in range(1000)]
    chunks = ChunkService(100, 20).chunk(parsed(" ".join(words)))
    texts = [c["text"].split() for c in chunks]
    assert all(len(text) <= 100 for text in texts)
    assert {word for text in texts for word in text} == set(words)
    assert texts[0][-20:] == texts[1][:20]


@pytest.mark.parametrize("line", ["M. DUPONT", "75002 PARIS", "1. Le Prestataire livre", "Clause de non-concurrence"])
def test_other_lines_do_not_start_a_section(line):
    assert len(ChunkService().chunk(parsed(f"Introduction\n{line}\nContenu"))) == 1


def test_analysis_json_wrapped_in_a_code_block():
    assert QualificationService._parse_json('Voici :\n```json\n{"summary": "ok"}\n```') == {"summary": "ok"}


@pytest.mark.parametrize("answer", ["", "désolé", '{"summary": ', "[1, 2]", "{}", '{"analyse": {"summary": "x"}}'])
def test_analysis_unreadable_answer(answer):
    with pytest.raises(LLMError):
        QualificationService._parse_json(answer)
