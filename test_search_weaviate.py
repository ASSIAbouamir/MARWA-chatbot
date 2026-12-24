import unittest
from unittest.mock import MagicMock, patch

from search_weaviate import dense_search, embed_query, get_top_answer, hybrid_search, rerank_passages


def weaviate_client(collection, additional):
    """Client Weaviate simulé, dont chaque appel renvoie le même constructeur de requête."""
    client = MagicMock()
    query = client.query.get.return_value
    for method in ("with_near_vector", "with_hybrid", "with_limit", "with_additional", "with_where"):
        getattr(query, method).return_value = query
    query.do.return_value = {"data": {"Get": {collection: [{"text": "chunk1", "doc_id": "d1", "_additional": additional}]}}}
    return client


class TestSearchWeaviate(unittest.TestCase):
    @patch("search_weaviate.openai_client")
    def test_embed_query(self, openai_client):
        openai_client.embeddings.create.return_value.data = [MagicMock(embedding=[0.1, 0.2])]
        self.assertEqual(embed_query("test query"), [0.1, 0.2])

    @patch("search_weaviate.embed_query", return_value=[0.1, 0.2])
    def test_dense_search_turns_distance_into_score(self, _):
        results = dense_search(weaviate_client("MarwaDoc_FR", {"distance": 0.25}), "question", "fr")
        self.assertEqual((results[0]["text"], results[0]["score"]), ("chunk1", 0.75))

    def test_hybrid_search_accepts_text_scores(self):
        results = hybrid_search(weaviate_client("MarwaDoc_FR", {"score": "0.81234"}), "question", "fr")
        self.assertEqual(results[0]["score"], 0.8123)

    @patch("search_weaviate.openai_client")
    def test_rerank_puts_the_best_passage_first(self, openai_client):
        openai_client.chat.completions.create.return_value.choices = [MagicMock()]
        openai_client.chat.completions.create.return_value.choices[0].message.content = "- second\n- first"
        passages = [{"text": "first", "score": 0.9}, {"text": "second", "score": 0.8}]
        self.assertEqual(rerank_passages("question", passages)[0]["text"], "second")

    @patch("db.get_weaviate_client")
    @patch("search_weaviate.rerank_passages", side_effect=lambda query, passages, top_n: passages)
    @patch("search_weaviate.hybrid_search")
    def test_get_top_answer_filters_and_deduplicates(self, hybrid, _rerank, _client):
        hybrid.return_value = [
            {"text": "good", "score": 0.9, "document_id": "a"},
            {"text": "same document", "score": 0.7, "document_id": "a"},
            {"text": "too low", "score": 0.1, "document_id": "b"},
        ]
        self.assertEqual(get_top_answer("question", "fr", "pain", "user"), ["good"])


if __name__ == "__main__":
    unittest.main()
