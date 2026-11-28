"""Step 2: RAG — data/ folder ki PDFs aur .txt files se jawab.
BM25 keyword search use kiya hai: free, offline, har zuban (Urdu/Pashto) pe chalta hai.
Baad mein embeddings (vector search) pe upgrade kar sakte ho."""
import re
from pathlib import Path
from pypdf import PdfReader
from rank_bm25 import BM25Okapi

DATA_DIR = Path(__file__).parent / "data"
_chunks: list[dict] = []
_bm25: BM25Okapi | None = None


def _tokens(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())  # \w Urdu/Pashto huroof bhi pakarta hai


def _split(text: str, size=800, overlap=150):
    text = re.sub(r"\s+", " ", text).strip()
    for i in range(0, len(text), size - overlap):
        piece = text[i:i + size]
        if piece:
            yield piece


def build_index() -> int:
    global _chunks, _bm25
    _chunks = []
    for f in DATA_DIR.glob("*"):
        if f.suffix.lower() == ".pdf":
            text = "\n".join(p.extract_text() or "" for p in PdfReader(f).pages)
        elif f.suffix.lower() in (".txt", ".md"):
            text = f.read_text(encoding="utf-8")
        else:
            continue
        _chunks += [{"source": f.name, "text": c} for c in _split(text)]
    _bm25 = BM25Okapi([_tokens(c["text"]) for c in _chunks]) if _chunks else None
    return len(_chunks)


def search(query: str, k: int = 4) -> str | None:
    if _bm25 is None and not _chunks:
        build_index()  # serverless (Vercel) pe startup event nahi chalta
    if not _bm25:
        return None
    q = set(_tokens(query))
    scores = _bm25.get_scores(list(q))
    top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    # kam data pe BM25 score 0/manfi ho sakta hai, is liye lafzon ka milna bhi check karo
    hits = [_chunks[i] for i in top if q & set(_tokens(_chunks[i]["text"]))]
    if not hits:
        return None
    return "\n---\n".join(f"[{h['source']}] {h['text']}" for h in hits)
