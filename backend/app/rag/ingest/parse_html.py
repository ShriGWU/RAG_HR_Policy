from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from bs4 import BeautifulSoup, Tag


@dataclass(slots=True)
class HtmlSection:
    section_title: str
    text: str
    heading_level: int


def _iter_content_tags(soup: BeautifulSoup) -> Iterable[Tag]:
    for el in soup.select("h1,h2,h3,h4,h5,h6,p,li"):
        if isinstance(el, Tag):
            yield el


def parse_html_document(html_text: str) -> list[HtmlSection]:
    soup = BeautifulSoup(html_text, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    title = (soup.title.string.strip() if soup.title and soup.title.string else "Document")
    current_title = title
    current_level = 1
    buffer: list[str] = []
    sections: list[HtmlSection] = []

    def flush() -> None:
        nonlocal buffer
        text = "\n".join([line for line in buffer if line.strip()]).strip()
        if text:
            sections.append(HtmlSection(section_title=current_title, text=text, heading_level=current_level))
        buffer = []

    for el in _iter_content_tags(soup):
        if el.name and el.name.startswith("h") and len(el.name) == 2 and el.name[1].isdigit():
            flush()
            current_title = " ".join(el.stripped_strings) or current_title
            current_level = int(el.name[1])
            continue
        text = " ".join(el.stripped_strings).strip()
        if text:
            if el.name == "li":
                text = f"- {text}"
            buffer.append(text)
    flush()
    return sections

