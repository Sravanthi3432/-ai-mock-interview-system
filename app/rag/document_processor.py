"""Document text extraction and LangChain text splitting for RAG."""

from dataclasses import dataclass
from typing import Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.utils.pdf_parser import extract_text_from_pdf_bytes


@dataclass
class TextChunk:
    text: str
    page: Optional[int]
    chunk_index: int


_splitter = RecursiveCharacterTextSplitter(
    chunk_size=750,
    chunk_overlap=120,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def split_pdf_into_chunks(pdf_bytes: bytes) -> list[TextChunk]:
    """Extract PDF pages and split into overlapping LangChain chunks."""
    _full_text, pages = extract_text_from_pdf_bytes(pdf_bytes)
    chunks: list[TextChunk] = []
    idx = 0
    for page_num, page_text in pages:
        for part in _splitter.split_text(page_text):
            cleaned = part.strip()
            if cleaned:
                chunks.append(TextChunk(text=cleaned, page=page_num, chunk_index=idx))
                idx += 1
    return chunks


def split_markdown_into_chunks(text: str) -> list[TextChunk]:
    """Split markdown/plain text starter prep materials into chunks."""
    chunks: list[TextChunk] = []
    for idx, part in enumerate(_splitter.split_text(text)):
        cleaned = part.strip()
        if cleaned:
            chunks.append(TextChunk(text=cleaned, page=None, chunk_index=idx))
    return chunks
