"""Script de ingesta: lee docs_fuente/ (.pdf y .md), hace chunking y construye ChromaDB."""

import argparse
import logging
import re
from pathlib import Path

import chromadb
from pypdf import PdfReader

from core.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    COLLECTION,
    DOCS_DIR,
    INDEX_PATH,
)
from core.embeddings import embed_texts, get_gemini_client

logger = logging.getLogger(__name__)

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
_NUMBERED_HEADING_RE = re.compile(
    r"^(\d+(?:\.\d+)*\.?)\s+([A-ZÁÉÍÓÚÑ][^\n.]{2,85})\s*$",
    re.MULTILINE,
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def _extract_pdf_text(path: Path) -> str:
    """Extrae texto limpio página por página de un archivo PDF."""
    reader = PdfReader(str(path))
    pages_text: list[str] = []
    for page in reader.pages:
        raw = page.extract_text() or ""
        cleaned = re.sub(r"[ \t]+", " ", raw)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
        if cleaned:
            pages_text.append(cleaned)
    return "\n\n".join(pages_text)


def _load_document(path: Path) -> str:
    """Lee el contenido textual de un documento .md o .pdf."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf_text(path)
    if suffix == ".md":
        return path.read_text(encoding="utf-8")
    raise ValueError(f"Formato no soportado: {path.name}")


def _split_by_headings(text: str) -> list[tuple[str, str]]:
    """Divide el documento en secciones usando encabezados Markdown o numerados."""
    matches = list(_HEADING_RE.finditer(text))
    use_numbered = False
    if not matches:
        matches = list(_NUMBERED_HEADING_RE.finditer(text))
        use_numbered = True

    if not matches:
        stripped = text.strip()
        return [("General", stripped)] if stripped else []

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("General", preamble))

    for idx, match in enumerate(matches):
        if use_numbered:
            title = f"{match.group(1).strip()} {match.group(2).strip()}"
        else:
            title = match.group(2).strip()
        body_start = match.end()
        body_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[body_start:body_end].strip()
        if body:
            sections.append((title, body))

    return sections


def _split_long_sentence(sentence: str, max_len: int) -> list[str]:
    """Divide una oración que excede max_len respetando límites de palabras."""
    if len(sentence) <= max_len:
        return [sentence]

    parts: list[str] = []
    words = sentence.split()
    current = ""
    for word in words:
        if len(word) > max_len:
            if current:
                parts.append(current)
                current = ""
            for i in range(0, len(word), max_len):
                parts.append(word[i : i + max_len])
            continue

        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_len:
            current = candidate
        else:
            parts.append(current)
            current = word

    if current:
        parts.append(current)
    return parts


def _overlap_tail(text: str, overlap: int) -> str:
    """Obtiene los últimos `overlap` caracteres intentando iniciar en frontera de palabra."""
    if overlap <= 0 or not text:
        return ""
    if len(text) <= overlap:
        return text
    tail = text[-overlap:]
    first_space = tail.find(" ")
    if 0 < first_space < len(tail) - 1:
        tail = tail[first_space + 1 :]
    return tail.strip()


def chunk_section(
    body: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Divide una sección en chunks de <= chunk_size caracteres respetando oraciones."""
    cleaned = re.sub(r"\n{3,}", "\n\n", body.strip())
    if not cleaned:
        return []

    raw_sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]
    sentences: list[str] = []
    for sentence in raw_sentences:
        sentences.extend(_split_long_sentence(sentence, chunk_size))

    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        candidate = f"{current} {sentence}".strip() if current else sentence
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)

        overlap_prefix = _overlap_tail(current, chunk_overlap)
        if overlap_prefix and len(overlap_prefix) + 1 + len(sentence) <= chunk_size:
            current = f"{overlap_prefix} {sentence}".strip()
        else:
            current = sentence

    if current:
        chunks.append(current)

    return chunks


def build_chunks_for_document(path: Path) -> list[dict]:
    """Genera los chunks y metadatos de un archivo fuente."""
    text = _load_document(path)
    if not text.strip():
        return []

    sections = _split_by_headings(text)
    records: list[dict] = []
    chunk_idx = 0

    for section_title, section_body in sections:
        for piece in chunk_section(section_body):
            records.append(
                {
                    "id": f"{path.name}::chunk_{chunk_idx}",
                    "text": piece,
                    "metadata": {
                        "source": path.name,
                        "section": section_title,
                        "chunk": chunk_idx,
                    },
                }
            )
            chunk_idx += 1

    return records


def ingest_documents(rebuild: bool = False) -> dict[str, float | int]:
    """Indexa todos los .pdf y .md de docs_fuente/ en ChromaDB con distancia coseno."""
    if not DOCS_DIR.exists():
        raise FileNotFoundError(f"No existe la carpeta de fuentes: {DOCS_DIR}")

    files = sorted(
        p
        for p in DOCS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".pdf", ".md"}
    )
    if not files:
        raise RuntimeError(f"No se encontraron archivos .pdf o .md en {DOCS_DIR}")

    all_records: list[dict] = []
    for file_path in files:
        doc_chunks = build_chunks_for_document(file_path)
        logger.info("Documento '%s': %d chunks generados", file_path.name, len(doc_chunks))
        all_records.extend(doc_chunks)

    if not all_records:
        raise RuntimeError("No se pudo extraer texto útil de los documentos fuente.")

    Path(INDEX_PATH).mkdir(parents=True, exist_ok=True)
    chroma_client = chromadb.PersistentClient(path=INDEX_PATH)

    if rebuild:
        existing_names = [
            col.name if hasattr(col, "name") else str(col)
            for col in chroma_client.list_collections()
        ]
        if COLLECTION in existing_names:
            chroma_client.delete_collection(COLLECTION)

    collection = chroma_client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )

    gemini_client = get_gemini_client()
    texts = [r["text"] for r in all_records]
    embeddings = embed_texts(texts, client=gemini_client)

    upsert_batch = 100
    for i in range(0, len(all_records), upsert_batch):
        slice_records = all_records[i : i + upsert_batch]
        collection.upsert(
            ids=[r["id"] for r in slice_records],
            documents=[r["text"] for r in slice_records],
            metadatas=[r["metadata"] for r in slice_records],
            embeddings=embeddings[i : i + upsert_batch],
        )

    avg_chars = sum(len(r["text"]) for r in all_records) / len(all_records)
    return {
        "documents": len(files),
        "chunks": len(all_records),
        "avg_chars": round(avg_chars, 1),
    }


def main() -> None:
    """Punto de entrada CLI para ejecutar la ingesta."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Indexa documentos de docs_fuente/ en ChromaDB."
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Elimina la colección existente y la reconstruye desde cero.",
    )
    args = parser.parse_args()

    stats = ingest_documents(rebuild=args.rebuild)
    print(
        f"Ingesta completada: {stats['documents']} documentos, "
        f"{stats['chunks']} chunks, promedio {stats['avg_chars']} caracteres/chunk."
    )


if __name__ == "__main__":
    main()
