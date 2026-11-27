"""Recuperación semántica desde ChromaDB usando embeddings multilingües de Gemini."""

import chromadb

from core.config import COLLECTION, INDEX_PATH, TOP_K
from core.embeddings import embed_query


def buscar(query: str, k: int = TOP_K) -> list[dict]:
    """Busca los k chunks más cercanos en ChromaDB ordenados por distancia ascendente."""
    if not query or not query.strip() or k <= 0:
        return []

    chroma_client = chromadb.PersistentClient(path=INDEX_PATH)
    collection = chroma_client.get_collection(name=COLLECTION)

    total_docs = collection.count()
    if total_docs == 0:
        return []

    query_embedding = embed_query(query.strip())
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(k, total_docs),
        include=["documents", "metadatas", "distances"],
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    chunks: list[dict] = []
    for i in range(len(documents)):
        meta = metadatas[i] if i < len(metadatas) and metadatas[i] else {}
        dist = float(distances[i]) if i < len(distances) else 1.0
        chunks.append(
            {
                "text": documents[i],
                "source": meta.get("source", "desconocido"),
                "section": meta.get("section", "General"),
                "distance": dist,
            }
        )

    chunks.sort(key=lambda item: item["distance"])
    return chunks
