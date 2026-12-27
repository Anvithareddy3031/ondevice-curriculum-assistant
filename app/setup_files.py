"""Fetch the model, the document and the embedding model once. After this, everything is offline."""
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "models/qwen2.5-1.5b-instruct-q4_k_m.gguf":
        "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
    "data/aicte_aids.pdf": "https://aicte.gov.in/sites/default/files/CS%20%28AIDS%29.pdf",
}

for name, url in FILES.items():
    target = ROOT / name
    if target.exists():
        print("have", name)
        continue
    target.parent.mkdir(exist_ok=True)
    print("downloading", name)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request) as response, open(target, "wb") as out:
        while block := response.read(1 << 20):
            out.write(block)

from sentence_transformers import SentenceTransformer  # noqa: E402

SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
print("ready")
