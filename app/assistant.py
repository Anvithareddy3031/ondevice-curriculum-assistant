"""Offline question answering over the AICTE AI&DS model curriculum.

Everything runs on this laptop: retrieval with scikit-learn and a small local
embedding model, answers from Qwen2.5-1.5B-Instruct (GGUF) through llama.cpp.

    python app/assistant.py "How many credits does the degree have?"
    python app/assistant.py            # interactive
"""
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # never call out at answer time

import numpy as np
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "aicte_aids.pdf"
MODEL = ROOT / "models" / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
EMBEDDER = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REFUSAL = "NOT IN DOCUMENT"

SYSTEM = (
    "You answer questions about a university curriculum document. "
    "Use only the passages given. Answer in one or two short sentences and "
    "cite the page like [p. 15]. If the passages do not contain the answer, "
    f"reply with exactly: {REFUSAL}"
)


def load_chunks(size=160, overlap=40):
    """Split each page into overlapping word windows, so a chunk has one page."""
    chunks = []
    for number, page in enumerate(PdfReader(PDF).pages, 1):
        text = page.extract_text() or ""
        # drop the running header that repeats on every page
        text = re.sub(r"AICTE Model Curriculum for UG Degree Course in Computer Science and "
                      r"Engineering \(Artificial Intelligence and Data Science \(AI&DS\s*\)\)", " ", text)
        words = text.split()
        for start in range(0, len(words), size - overlap):
            piece = words[start:start + size]
            if len(piece) >= 15:
                chunks.append({"page": number, "text": " ".join(piece)})
            if start + size >= len(words):
                break
    return chunks


class Retriever:
    """mode='tfidf' matches words; mode='hybrid' also matches meaning."""

    def __init__(self, chunks, mode="hybrid"):
        self.chunks, self.mode = chunks, mode
        texts = [c["text"] for c in chunks]
        self.tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.matrix = self.tfidf.fit_transform(texts)
        if mode == "hybrid":
            from sentence_transformers import SentenceTransformer
            self.encoder = SentenceTransformer(EMBEDDER)
            self.vectors = self.encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    def search(self, question, k=4):
        lexical = (self.matrix @ self.tfidf.transform([question]).T).toarray().ravel()
        order = np.argsort(-lexical)
        if self.mode == "hybrid":
            query = self.encoder.encode([question], normalize_embeddings=True)[0]
            semantic = np.argsort(-(self.vectors @ query))
            # reciprocal rank fusion: reward chunks that rank high in either list
            fused = np.zeros(len(self.chunks))
            for ranking in (order, semantic):
                fused[ranking] += 1.0 / (60 + np.arange(len(ranking)))
            order = np.argsort(-fused)
        return [self.chunks[i] for i in order[:k]]


class Assistant:
    def __init__(self, mode="hybrid", k=4):
        from llama_cpp import Llama
        self.k = k
        self.retriever = Retriever(load_chunks(), mode)
        self.llm = Llama(model_path=str(MODEL), n_ctx=4096, n_threads=os.cpu_count() // 2 or 2,
                         verbose=False, seed=7)

    def ask(self, question):
        passages = self.retriever.search(question, self.k)
        context = "\n\n".join(f"[p. {p['page']}] {p['text']}" for p in passages)
        reply = self.llm.create_chat_completion(
            messages=[{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"}],
            temperature=0.0, max_tokens=160)
        return reply["choices"][0]["message"]["content"].strip(), passages


def main():
    print("Loading model and document...", flush=True)
    assistant = Assistant()
    questions = sys.argv[1:] or iter(lambda: input("\nQuestion (empty to quit): ").strip(), "")
    for question in questions:
        answer, passages = assistant.ask(question)
        print(f"\nQ: {question}\nA: {answer}\n\nPassages used (PDF page numbers):")
        for p in passages:
            print(f"  p.{p['page']}: {p['text'][:220]}...")


if __name__ == "__main__":
    main()
