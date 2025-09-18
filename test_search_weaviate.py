
import unittest
from unittest.mock import patch, MagicMock
from search_weaviate import embed_query, dense_search, hybrid_search, rerank_passages, get_top_answer

class TestSearchWeaviate(unittest.TestCase):

    @patch("search_weaviate.get_openai_client")
    def test_embed_query(self, mock_get_openai_client):
        mock_client = MagicMock()
        mock_get_openai_client.return_value = mock_client
        mock_client.embeddings.create.return_value.data[0].embedding = [0.1, 0.2, 0.3]

        embedding = embed_query("test query")
        self.assertEqual(embedding, [0.1, 0.2, 0.3])
        mock_client.embeddings.create.assert_called_once_with(
            input="test query",
            model="text-embedding-ada-002"
        )

    @patch("search_weaviate.get_weaviate_client")
    def test_dense_search(self, mock_get_weaviate_client):
        mock_client = MagicMock()
        mock_get_weaviate_client.return_value = mock_client
        mock_client.query.get.return_value.with_near_vector.return_value.with_where.return_value.with_limit.return_value.do.return_value = {
            "data": {"Get": {"Chunk": [{"text": "chunk1"}, {"text": "chunk2"}]}}
        }

        results = dense_search([0.1, 0.2], "fr", "test_class")
        self.assertEqual(results, [{"text": "chunk1"}, {"text": "chunk2"}])

    @patch("search_weaviate.get_weaviate_client")
    def test_hybrid_search(self, mock_get_weaviate_client):
        mock_client = MagicMock()
        mock_get_weaviate_client.return_value = mock_client
        mock_client.query.get.return_value.with_hybrid.return_value.with_where.return_value.with_limit.return_value.do.return_value = {
            "data": {"Get": {"Chunk": [{"text": "chunk3"}, {"text": "chunk4"}]}}
        }

        results = hybrid_search("test query", "fr", "test_class")
        self.assertEqual(results, [{"text": "chunk3"}, {"text": "chunk4"}])

    @patch("search_weaviate.get_openai_client")
    def test_rerank_passages(self, mock_get_openai_client):
        mock_client = MagicMock()
        mock_get_openai_client.return_value = mock_client
        mock_client.chat.completions.create.return_value.choices[0].message.content = "1,0"

        query = "best food"
        passages = ["pizza is good", "burger is better"]
        reranked = rerank_passages(query, passages)
        self.assertEqual(reranked, ["pizza is good", "burger is better"])

    @patch("search_weaviate.embed_query")
    @patch("search_weaviate.hybrid_search")
    @patch("search_weaviate.rerank_passages")
    def test_get_top_answer(self, mock_rerank_passages, mock_hybrid_search, mock_embed_query):
        mock_embed_query.return_value = [0.1, 0.2]
        mock_hybrid_search.return_value = [
            {"text": "chunk1", "_additional": {"score": 0.9}},
            {"text": "chunk2", "_additional": {"score": 0.8}}
        ]
        mock_rerank_passages.return_value = ["chunk1", "chunk2"]

        answer = get_top_answer("test query", "fr", "test_category", "user123")
        self.assertEqual(answer, ["chunk1", "chunk2"])

if __name__ == "__main__":
    unittest.main()


