from pydantic import BaseModel
from app.rag.ingest import get_vectorstore
from app.llm import groq, gemini


class Ranking(BaseModel):
    order: list[int]   # doc numbers, most relevant first


ranker = groq.with_structured_output(Ranking).with_fallbacks(
    [gemini.with_structured_output(Ranking)])


def search(query, k=3):
    return get_vectorstore().similarity_search_with_score(query, k=k)


def llm_rerank(query, results):
    docs = "\n\n".join(f"[{i}] {doc.page_content[:300]}" for i, (doc, _) in enumerate(results))
    try:
        r = ranker.invoke(
            f"Query: {query}\n\nOrder these documents from most to least relevant "
            f"for solving this IT issue. Return the doc numbers only.\n\n{docs}")
        order = [i for i in dict.fromkeys(r.order) if 0 <= i < len(results)]
        order += [i for i in range(len(results)) if i not in order]   # missing ones last
        return [results[i] for i in order]
    except Exception:
        return results   # LLM fail na original order


def search_advanced(query, k=3, category=None, fetch_k=6, rerank=True):
    db = get_vectorstore()
    results = []
    if category and category != "Other":
        results = db.similarity_search_with_score(
            query, k=fetch_k, filter={"category": category}
        )
    if not results:  # filter la onnum kedaikkala na, filter illama search
        results = db.similarity_search_with_score(query, k=fetch_k)
    if rerank and len(results) > 1:
        results = llm_rerank(query, results)
        seen, unique = set(), []
    for doc, score in results:
        t = doc.metadata.get("title")
        if t in seen:
            continue
        seen.add(t)
        unique.append((doc, score))
    return unique[:k]


if __name__ == "__main__":
    q = "my wifi has no internet"
    print("--- SIMPLE ---")
    for doc, score in search(q):
        print(round(score, 2), doc.metadata["title"], "|", doc.metadata["category"])
    print("--- ADVANCED (category=Network) ---")
    for doc, score in search_advanced(q, category="Network"):
        print(round(score, 2), doc.metadata["title"], "|", doc.metadata["category"])