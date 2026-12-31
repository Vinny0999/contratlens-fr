import re
from typing import Collection, Dict, List, Optional, Set, Tuple

Line = Tuple[str, Optional[int]]  # (text, page number)
Section = Tuple[Optional[str], List[Line]]  # (title, lines)

PREAMBLE = "Préambule"
CONTENTS = "Sommaire"
MAX_HEADING_LENGTH = 150

# Headings of French contracts, at the start of a line. What follows the number must
# look like a title, so that a wrapped sentence such as "Article 4 et suivants" is not
# mistaken for one.
_UPPER = "A-ZÀ-ÖØ-ÝŒŸ"
_UPPER_TITLE = rf"[{_UPPER}][{_UPPER}\d\s'’\"«»().,:;/&°%€–—-]{{2,}}$"
HEADING = re.compile(
    rf"""^(?:\#+\s*)?(?:
        (?i:article|art\.|section|clause|titre|chapitre|annexe)\s+(?:(?i:n)\s?[°º]\s*)?
        (?![LRD]\.?\s*\d)  # "Article L. 1242-2 du Code du travail" is a reference to the law
        (?:\d+(?:\.\d+)*|[IVXLC]+|(?i:1er|premier|unique)|[A-Z])\b
        \s*(?:$|[-–—:.)]|[{_UPPER}«])
      | (?:\d{{1,2}}|[IVX]+)\s*[.)–—-]\s*{_UPPER_TITLE}  # "3. PRIX", "IV - DURÉE"
      | \d{{1,2}}(?:\.\d{{1,2}})+\.?\s+{_UPPER_TITLE}  # "3.1 PRIX TOTAL"
    )""",
    re.VERBOSE,
)
PAGE_NUMBER = re.compile(r"(?:^|[\s.…·_])\d{1,3}$")


class ChunkService:
    """Splits a parsed document into passages, following its articles when it has some."""

    def __init__(self, chunk_size: int = 120, chunk_overlap: int = 24):
        if not 0 <= chunk_overlap < chunk_size:
            raise ValueError("CHUNK_OVERLAP must be lower than CHUNK_SIZE")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, parsed_doc: Dict) -> List[Dict]:
        """Return [{"text", "section_title", "page_number"}]."""
        lines: List[Line] = [
            (" ".join(line.split()), page["page_number"])
            for page in parsed_doc["pages"]
            for line in page["text"].splitlines()
            if line.strip()
        ]
        sections = self._split_sections(lines, parsed_doc.get("headings", ()))
        return [
            {"text": text, "section_title": title, "page_number": page}
            for title, section in self._merge_bare_titles(sections)
            for text, page in self._split_lines(section)
        ]

    @classmethod
    def _split_sections(cls, lines: List[Line], headings: Collection[str]) -> List[Section]:
        """Start a section at each heading, recognized by its text or its Word style."""
        is_heading = [
            len(text) <= MAX_HEADING_LENGTH and (text in headings or bool(HEADING.match(text)))
            for text, _ in lines
        ]
        contents = cls._find_table_of_contents(lines, is_heading)

        sections: List[Section] = [(None, [])]
        interrupted = None
        for index, line in enumerate(lines):
            title = sections[-1][0]
            if index in contents:
                if title != CONTENTS:
                    interrupted = title
                    sections.append((CONTENTS, []))
            elif is_heading[index]:
                sections.append((line[0].lstrip("# "), []))
            elif title == CONTENTS:
                sections.append((interrupted, []))
            sections[-1][1].append(line)

        # Parties, dates... before the first article
        untitled = PREAMBLE if len(sections) > 1 else None
        return [(title or untitled, section) for title, section in sections if section]

    @staticmethod
    def _find_table_of_contents(lines: List[Line], is_heading: List[bool]) -> Set[int]:
        """Return the indexes of its lines: at least 3 headings, all with a page number.

        It repeats every title. Without this, its lines would take the place of the
        articles in the search results.
        """
        found: Set[int] = set()
        run: List[int] = []
        for index, (text, _) in enumerate(lines):
            following = lines[index + 1][0] if index + 1 < len(lines) else ""
            # The page number can be extracted as a line of its own
            if PAGE_NUMBER.search(text) or re.fullmatch(r"\d{1,3}", following):
                run.append(index)
                if sum(is_heading[i] for i in run) >= 3:
                    found.update(run)
            else:
                run = []
        return found

    @staticmethod
    def _merge_bare_titles(sections: List[Section]) -> List[Section]:
        """Attach titles without text, such as "TITRE II", to the section that follows.

        Alone, they would take a place in the search results without answering anything.
        """
        merged: List[Section] = []
        bare: List[Section] = []
        for title, lines in sections:
            has_heading = title not in (None, PREAMBLE, CONTENTS)
            if has_heading and len(lines) == 1:
                bare.append((title, lines))
                continue
            if has_heading and 0 < len(bare) <= 2:
                title = " › ".join([bare_title for bare_title, _ in bare] + [title])
                lines = [line for _, bare_lines in bare for line in bare_lines] + lines
            else:
                # Many in a row: articles that fit on one line, not titles
                merged.extend(bare)
            merged.append((title, lines))
            bare = []
        return merged + bare

    def _split_lines(self, lines: List[Line]) -> List[Line]:
        """Group lines into passages of at most chunk_size words, with an overlap."""
        chunks: List[Line] = []
        current: List[Line] = []
        size = 0

        for text, page in self._split_long_lines(lines):
            words = len(text.split())
            if current and size + words > self.chunk_size:
                chunks.append(self._join(current))
                current = self._tail(current, self.chunk_size - words)
                size = sum(len(line[0].split()) for line in current)
            current.append((text, page))
            size += words

        if current:
            chunks.append(self._join(current))
        return chunks

    def _split_long_lines(self, lines: List[Line]) -> List[Line]:
        step = self.chunk_overlap or self.chunk_size
        pieces: List[Line] = []
        for text, page in lines:
            words = text.split()
            if len(words) <= self.chunk_size:
                pieces.append((text, page))
            else:
                pieces.extend(
                    (" ".join(words[i:i + step]), page) for i in range(0, len(words), step)
                )
        return pieces

    def _tail(self, lines: List[Line], room: int) -> List[Line]:
        """Last lines of a passage, repeated at the start of the next one."""
        tail: List[Line] = []
        size = 0
        for line in reversed(lines):
            size += len(line[0].split())
            if size > min(self.chunk_overlap, room):
                break
            tail.insert(0, line)
        return tail

    @staticmethod
    def _join(lines: List[Line]) -> Line:
        return "\n".join(text for text, _ in lines), lines[0][1]
