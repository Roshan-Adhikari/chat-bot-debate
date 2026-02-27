"""
rag.py - RAG pipeline for the Debate Agent app.
Handles PDF text extraction, chunking, embedding, and retrieval.
"""

import os
import numpy as np

# ---------------------------------------------------------------------------
# PDF Text Extraction
# ---------------------------------------------------------------------------

def extract_text(pdf_path: str) -> str:
    """Extract plain text from a PDF. Uses pdfplumber if available, else PyPDF2."""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)
    except ImportError:
        pass

    # Fallback to PyPDF2
    from PyPDF2 import PdfReader
    reader = PdfReader(pdf_path)
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
    return "\n".join(text_parts)


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 80) -> list[str]:
    """Split text into overlapping character windows."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


# ---------------------------------------------------------------------------
# Embedding
# ---------------------------------------------------------------------------

def embed_texts(texts: list[str], api_key: str) -> np.ndarray:
    """Embed a list of texts using OpenAI text-embedding-3-small. Returns (N, D) array."""
    from openai import OpenAI
    client = OpenAI(api_key=api_key)

    # OpenAI allows up to 2048 inputs per request; batch if needed
    all_embeddings = []
    batch_size = 512
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=batch,
        )
        for item in response.data:
            all_embeddings.append(item.embedding)
    return np.array(all_embeddings, dtype=np.float32)


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute cosine similarity between vector *a* (1‑D) and matrix *b* (2‑D)."""
    a_norm = a / (np.linalg.norm(a) + 1e-10)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-10)
    return b_norm @ a_norm


def retrieve(query: str, chunks: list[str], embeddings: np.ndarray,
             api_key: str, top_k: int = 5) -> list[str]:
    """Embed the query and return the top-K most similar chunks."""
    query_emb = embed_texts([query], api_key)[0]
    scores = cosine_similarity(query_emb, embeddings)
    top_indices = np.argsort(scores)[::-1][:top_k]
    return [chunks[i] for i in top_indices]
