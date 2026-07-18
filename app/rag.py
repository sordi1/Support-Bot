import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "faq.json"

with open(DATA_PATH, encoding="utf-8") as f:
    _FAQ = json.load(f)

_CORPUS = [f"{item['question']} {item['answer']}" for item in _FAQ]
_VECTORIZER = TfidfVectorizer()
_MATRIX = _VECTORIZER.fit_transform(_CORPUS)


def retrieve(query: str, k: int = 3, min_score: float = 0.05) -> list[dict]:
    query_vec = _VECTORIZER.transform([query])
    scores = cosine_similarity(query_vec, _MATRIX)[0]
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

    results = []
    for i in ranked[:k]:
        if scores[i] >= min_score:
            results.append({**_FAQ[i], "score": float(scores[i])})
    return results
