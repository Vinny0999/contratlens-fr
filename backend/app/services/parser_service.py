from pathlib import Path
from typing import Collection, Dict, List

import pymupdf
from docx import Document as DocxDocument
from docx.table import Table
from loguru import logger

from app.core.errors import DocumentError

# Deeper levels would cut the articles into passages too short to answer from
HEADING_STYLES = ("Heading 1", "Heading 2")


class ParserService:
    """Extracts text from PDF and DOCX documents.

    Both parsers return {"pages": [{"page_number", "text"}], "text", "num_pages", "headings"}.
    DOCX files do not store page breaks, so they come back as one page without a number.
    "headings" has the paragraphs in a Word heading style: Word often numbers them itself,
    and "Article 5" is then missing from their text.
    """

    @staticmethod
    def parse_pdf(file_path: str) -> Dict:
        with pymupdf.open(file_path) as doc:
            if doc.needs_pass:
                raise DocumentError("Ce PDF est protégé par un mot de passe : retirez-le, puis réessayez.")
            pages = [
                {"page_number": number, "text": page.get_text()}
                for number, page in enumerate(doc, 1)
            ]
        return ParserService._result(pages, num_pages=len(pages))

    @staticmethod
    def parse_docx(file_path: str) -> Dict:
        doc = DocxDocument(file_path)
        lines: List[str] = []
        headings = set()
        # iter_inner_content keeps tables in place among the paragraphs: prices and
        # deadlines are often in tables
        for block in doc.iter_inner_content():
            if isinstance(block, Table):
                lines.extend(ParserService._table_lines(block))
            elif block.text.strip():
                lines.append(block.text.strip())
                if block.style.name in HEADING_STYLES:
                    headings.add(" ".join(block.text.split()))
        return ParserService._result(
            [{"page_number": None, "text": "\n".join(lines)}], num_pages=None, headings=headings
        )

    @staticmethod
    def _table_lines(table: Table) -> List[str]:
        lines = []
        for row in table.rows:
            cells: List[str] = []
            for cell in row.cells:
                text = " ".join(cell.text.split())
                # A merged cell is returned once per column it spans
                if text and (not cells or cells[-1] != text):
                    cells.append(text)
            if cells:
                lines.append(" | ".join(cells))
        return lines

    @staticmethod
    def _result(pages: List[Dict], num_pages, headings: Collection[str] = ()) -> Dict:
        return {
            "pages": pages,
            "text": "\n\n".join(page["text"] for page in pages),
            "num_pages": num_pages,
            "headings": headings,
        }

    @staticmethod
    def parse_document(file_path: str) -> Dict:
        """Parse a document according to its extension, or raise a DocumentError."""
        extension = Path(file_path).suffix.lower()
        parsers = {".pdf": ParserService.parse_pdf, ".docx": ParserService.parse_docx}
        if extension not in parsers:
            raise DocumentError(f"Format de fichier non pris en charge : {extension}")

        try:
            parsed = parsers[extension](file_path)
        except DocumentError:
            raise
        except Exception as e:
            logger.exception(f"Cannot read {Path(file_path).name}")
            raise DocumentError("Ce document est illisible. Il est peut-être endommagé.") from e

        if not parsed["text"].strip():
            raise DocumentError(
                "Aucun texte trouvé dans ce document. S'il est scanné, "
                "passez-le d'abord dans un outil de reconnaissance de texte (OCR)."
            )
        return parsed
