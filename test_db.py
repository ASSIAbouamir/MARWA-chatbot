
import unittest
import os
from unittest.mock import patch, MagicMock
from db import get_weaviate_client, ensure_schema, upsert_batch, delete_by_doc_id, connect_db, log_frequent_question, save_reacted_message, get_last_template, set_last_template
from weaviate.exceptions import UnexpectedStatusCodeException

class TestDB(unittest.TestCase):

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_get_weaviate_client_success(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.is_connected.return_value = True
        
        client = get_weaviate_client()
        self.assertIsNotNone(client)
        mock_client_instance.is_connected.assert_called_once()

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_get_weaviate_client_connection_error(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.is_connected.return_value = False
        
        with self.assertRaises(ConnectionError):
            get_weaviate_client()

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_ensure_schema_create(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.schema.create_class.return_value = None
        
        ensure_schema(mock_client_instance, "TestClass")
        mock_client_instance.schema.create_class.assert_called_once()

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_ensure_schema_exists(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.schema.create_class.side_effect = UnexpectedStatusCodeException("already exists", 400)
        
        ensure_schema(mock_client_instance, "TestClass")
        mock_client_instance.schema.create_class.assert_called_once()

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_upsert_batch(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.batch = MagicMock()
        
        items = [
            {"properties": {"text": "test1"}, "vector": [0.1, 0.2]},
            {"properties": {"text": "test2"}, "vector": [0.3, 0.4]}
        ]
        upsert_batch(mock_client_instance, "TestClass", items)
        self.assertEqual(mock_client_instance.batch.add_data_object.call_count, 2)

    @patch("weaviate.Client")
    @patch.dict(os.environ, {"WEAVIATE_ENDPOINT": "http://localhost:8080", "WEAVIATE_API_KEY": "test_key", "OPENAI_API_KEY": "test_openai_key"})
    def test_delete_by_doc_id(self, MockWeaviateClient):
        mock_client_instance = MockWeaviateClient.return_value
        mock_client_instance.batch = MagicMock()
        
        delete_by_doc_id(mock_client_instance, "TestClass", "doc123")
        mock_client_instance.batch.delete_objects.assert_called_once()

    @patch("mysql.connector.connect")
    def test_connect_db_success(self, mock_connect):
        mock_connect.return_value = MagicMock()
        conn = connect_db()
        self.assertIsNotNone(conn)
        mock_connect.assert_called_once()

    @patch("mysql.connector.connect", side_effect=Exception("DB Error"))
    def test_connect_db_failure(self, mock_connect):
        conn = connect_db()
        self.assertIsNone(conn)
        mock_connect.assert_called_once()

    @patch("db.connect_db")
    def test_log_frequent_question(self, mock_connect_db):
        mock_conn = MagicMock()
        mock_connect_db.return_value = mock_conn
        
        log_frequent_question("user1", "question1", "answer1", 1, "category1", "en")
        mock_conn.cursor.return_value.execute.assert_called_once()
        mock_conn.cursor.return_value.close.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("db.connect_db")
    def test_save_reacted_message(self, mock_connect_db):
        mock_conn = MagicMock()
        mock_connect_db.return_value = mock_conn
        
        save_reacted_message("user1", "question1", "answer1", "👍")
        mock_conn.cursor.return_value.execute.assert_called_once()
        mock_conn.cursor.return_value.close.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("db.connect_db")
    def test_get_last_template(self, mock_connect_db):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_connect_db.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        mock_cursor.fetchone.return_value = ("test_template",)
        
        template = get_last_template("user1")
        self.assertEqual(template, "test_template")
        mock_cursor.execute.assert_called_once()
        mock_cursor.close.assert_called_once()
        mock_conn.close.assert_called_once()

    @patch("db.connect_db")
    def test_set_last_template(self, mock_connect_db):
        mock_conn = MagicMock()
        mock_connect_db.return_value = mock_conn
        
        set_last_template("user1", "new_template")
        mock_conn.cursor.return_value.execute.assert_called_once()
        mock_conn.cursor.return_value.close.assert_called_once()
        mock_conn.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()


