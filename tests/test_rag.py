from app.rag import retrieve


def test_retrieve_returns_relevant_faq():
    results = retrieve("Como faco para trocar um produto que veio com defeito?")
    assert results
    top = results[0]
    assert "troca" in top["question"].lower() or "troca" in top["answer"].lower()


def test_retrieve_unrelated_query_has_low_scores():
    results = retrieve("qual a capital da franca")
    assert all(r["score"] < 0.3 for r in results)


def test_retrieve_respects_k():
    results = retrieve("pedido", k=2, min_score=0.0)
    assert len(results) <= 2
