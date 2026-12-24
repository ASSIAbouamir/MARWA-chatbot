
import os
import weaviate
import requests
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
import logging

from messaging import send_get_help_template
from imports import get_openai_client, OPENAI_EMBED_MODEL, OPENAI_CHAT_MODEL

load_dotenv()

logger = logging.getLogger(__name__)

# === Load API keys ===
WEAVIATE_URL = os.getenv("WEAVIATE_ENDPOINT")
WEAVIATE_API_KEY = os.getenv("WEAVIATE_API_KEY")

# === Initialize clients ===
openai_client = get_openai_client()

# === Class map for multilingual support ===
class_map = {
    "ar": "MarwaDoc_AR",
    "fr": "MarwaDoc_FR",
    "en": "MarwaDoc_EN"
}

def embed_query(text: str, lang: Optional[str] = None) -> List[float]:
    """
    Génère l'embedding pour une requête donnée en utilisant OpenAI.
    """
    if not OPENAI_EMBED_MODEL:
        logger.error("OPENAI_EMBED_MODEL is not set in environment variables.")
        raise ValueError("OPENAI_EMBED_MODEL is not set in environment variables.")

    try:
        response = openai_client.embeddings.create(
            input=text,
            model=OPENAI_EMBED_MODEL
        )
        logger.info("Embedding generated successfully.", extra={"query_text_length": len(text), "model": OPENAI_EMBED_MODEL})
        return response.data[0].embedding
    except Exception as e:
        logger.error(f"❌ Erreur lors de la génération de l'embedding: {e}", exc_info=True, extra={"query_text": text})
        raise

def dense_search(
    client: weaviate.Client,
    query: str,
    lang: str,
    k: int = 8,
    filters: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Effectue une recherche dense (vectorielle) dans Weaviate.
    Retourne une liste de passages pertinents.
    """
    collection_name = class_map.get(lang, "MarwaDoc_AR")
    try:
        embedding = embed_query(query, lang)
    except Exception:
        logger.error("Failed to get embedding for dense search.", extra={"query": query, "lang": lang})
        return []

    query_builder = (
        client.query.get(
            collection_name,
            ["text", "doc_id", "language", "source_path", "chunk_id"]
        )
        .with_near_vector({"vector": embedding})
        .with_limit(k)
        .with_additional(["distance"])
    )

    if filters:
        query_builder = query_builder.with_where(filters)

    try:
        result = query_builder.do()
        objects = result["data"]["Get"].get(collection_name, [])

        retrieved_passages = []
        for o in objects:
            score = 1.0 - o["_additional"]["distance"]
            retrieved_passages.append({
                "chunk_id": o.get("chunk_id"),
                "document_id": o.get("doc_id"),
                "text": o.get("text"),
                "score": round(score, 4),
                "source_path": o.get("source_path"),
                "language": o.get("language")
            })
        logger.info(f"Dense search completed. Found {len(retrieved_passages)} passages.", extra={"query": query, "lang": lang, "collection": collection_name, "num_results": len(retrieved_passages)})
        return retrieved_passages
    except Exception as e:
        logger.error(f"❌ Erreur lors de la recherche dense Weaviate: {e}", exc_info=True, extra={"query": query, "lang": lang, "collection": collection_name})
        return []

def hybrid_search(
    client: weaviate.Client,
    query: str,
    lang: str,
    k: int = 8,
    alpha: float = 0.5, # 0.0 = keyword, 1.0 = vector
    filters: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Effectue une recherche hybride (vectorielle + mots-clés) dans Weaviate.
    """
    collection_name = class_map.get(lang, "MarwaDoc_AR")

    query_builder = (
        client.query.get(
            collection_name,
            ["text", "doc_id", "language", "source_path", "chunk_id"]
        )
        .with_hybrid(query=query, alpha=alpha)
        .with_limit(k)
        .with_additional(["score"])
    )

    if filters:
        query_builder = query_builder.with_where(filters)

    try:
        result = query_builder.do()
        objects = result["data"]["Get"].get(collection_name, [])

        retrieved_passages = []
        for o in objects:
            score = float(o["_additional"]["score"])  # Weaviate renvoie ce score sous forme de texte
            retrieved_passages.append({
                "chunk_id": o.get("chunk_id"),
                "document_id": o.get("doc_id"),
                "text": o.get("text"),
                "score": round(score, 4),
                "source_path": o.get("source_path"),
                "language": o.get("language")
            })
        logger.info(f"Hybrid search completed. Found {len(retrieved_passages)} passages.", extra={"query": query, "lang": lang, "collection": collection_name, "num_results": len(retrieved_passages), "alpha": alpha})
        return retrieved_passages
    except Exception as e:
        logger.error(f"❌ Erreur lors de la recherche hybride Weaviate: {e}. Veuillez vérifier si le module text2vec-openai est activé sur votre instance Weaviate.", exc_info=True, extra={"query": query, "lang": lang, "collection": collection_name})
        return []

def rerank_passages(query: str, passages: List[Dict[str, Any]], top_n: int = 3) -> List[Dict[str, Any]]:
    """
    Re-classe les passages en utilisant un modèle de chat OpenAI pour simuler un re-ranker.
    """
    if not passages:
        logger.info("No passages to rerank.", extra={"query": query})
        return []

    rerank_prompt = """
    Given the user query and a list of passages, rank the passages by their relevance to the query.
    Output only the ranked passage texts, one per line, in descending order of relevance.

    Query: {query}

    Passages:
    {passages_text}
    """
    passages_text = "\n".join([f"- {p['text']}" for p in passages])
    prompt = rerank_prompt.format(query=query, passages_text=passages_text)

    try:
        response = openai_client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that ranks text passages based on relevance to a query."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            max_tokens=500
        )
        ranked_texts = response.choices[0].message.content.strip().split("\n")
        ranked_texts = [t.lstrip("- ").strip() for t in ranked_texts if t.strip()]

        passage_map = {p["text"]: p for p in passages}
        re_ranked_passages = []
        for text in ranked_texts:
            if text in passage_map:
                re_ranked_passages.append(passage_map[text])
        
        logger.info(f"Passages reranked. Original: {len(passages)}, Reranked: {len(re_ranked_passages)}.", extra={"query": query, "num_original_passages": len(passages), "num_reranked_passages": len(re_ranked_passages)})
        return re_ranked_passages[:top_n]

    except Exception as e:
        logger.error(f"❌ Erreur lors du re-classement des passages: {e}", exc_info=True, extra={"query": query, "num_passages": len(passages)})
        return passages[:top_n]

def get_top_answer(
    query: str,
    lang: str,
    category: str,
    user_id: str,
    threshold: float = 0.5,
    k_dense: int = 8,
    k_hybrid: int = 8,
    rerank_top_n: int = 3
) -> List[str]:
    """
    Récupère les chunks pertinents en utilisant une recherche dense ou hybride, puis les re-classe.
    Retourne une liste de textes de chunks pertinents pour le module de génération RAG.
    """
    from db import get_weaviate_client
    client = get_weaviate_client()

    if category.lower() == "help":
        logger.info("Category is 'help' -> sending template.", extra={"user_id": user_id, "category": category})
        send_get_help_template(user_id)
        return []

    filters = {
        "path": ["language"],
        "operator": "Equal",
        "valueText": lang
    }
    if category and category.lower() != "unknown_class":
        filters = {
            "operator": "And",
            "operands": [
                filters,
                {
                    "path": ["category"],
                    "operator": "Equal",
                    "valueText": category
                }
            ]
        }

    retrieved_passages = hybrid_search(client, query, lang, k=k_hybrid, filters=filters)
    if not retrieved_passages:
        logger.warning("Hybrid search failed or returned no results, attempting dense search...", extra={"query": query, "lang": lang, "category": category})
        retrieved_passages = dense_search(client, query, lang, k=k_dense, filters=filters)

    if not retrieved_passages:
        logger.warning("⚠️ No relevant results found after both hybrid and dense search.", extra={"query": query, "lang": lang, "category": category})
        return []

    filtered_passages = [p for p in retrieved_passages if p["score"] >= threshold]

    if not filtered_passages:
        logger.warning(f"⚠️ No relevant results found above threshold ({threshold}).", extra={"query": query, "lang": lang, "category": category, "threshold": threshold, "num_retrieved": len(retrieved_passages)})
        return []

    deduplicated_passages = {}
    for p in filtered_passages:
        doc_id = p["document_id"]
        if doc_id not in deduplicated_passages or p["score"] > deduplicated_passages[doc_id]["score"]:
            deduplicated_passages[doc_id] = p
    
    final_passages = list(deduplicated_passages.values())
    logger.info(f"Deduplicated passages. Original filtered: {len(filtered_passages)}, Deduplicated: {len(final_passages)}.", extra={"query": query, "lang": lang, "category": category, "num_filtered": len(filtered_passages), "num_deduplicated": len(final_passages)})

    re_ranked_chunks = rerank_passages(query, final_passages, top_n=rerank_top_n)
    logger.info(f"Final re-ranked chunks. Count: {len(re_ranked_chunks)}.", extra={"query": query, "lang": lang, "category": category, "num_final_chunks": len(re_ranked_chunks)})

    return [p["text"] for p in re_ranked_chunks if p["text"]]
