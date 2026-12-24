import unittest
from unittest.mock import patch, MagicMock
from classifier import QuestionClassifier, classify_category
from imports import get_openai_client, OPENAI_CHAT_MODEL

class TestClassifier(unittest.TestCase):

    @patch("classifier.get_openai_client")
    def test_classify_question_success(self, mock_get_openai_client):
        mock_client = MagicMock()
        mock_get_openai_client.return_value = mock_client
        mock_client.chat.completions.create.return_value.choices[0].message.content = "produits_mens"

        classifier = QuestionClassifier()
        result = classifier.classify_question("Quelle est la meilleure serviette hygiénique ?")
        self.assertEqual(result, "produits_mens")
        mock_client.chat.completions.create.assert_called_once()

    @patch("classifier.get_openai_client")
    def test_classify_question_failure(self, mock_get_openai_client):
        mock_client = MagicMock()
        mock_get_openai_client.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        classifier = QuestionClassifier()
        result = classifier.classify_question("Test question")
        self.assertEqual(result, "unknown_class")

    @patch("classifier.QuestionClassifier")
    def test_classify_category_sticker(self, MockQuestionClassifier):
        mock_classifier_instance = MockQuestionClassifier.return_value
        mock_classifier_instance.classify_question.return_value = "sticker_sport"

        result = classify_category("Je veux un sticker de sport")
        self.assertEqual(result, "sticker_sport")

    @patch("classifier.QuestionClassifier")
    def test_classify_category_help(self, MockQuestionClassifier):
        mock_classifier_instance = MockQuestionClassifier.return_value
        mock_classifier_instance.classify_question.return_value = "help"

        result = classify_category("J'ai besoin d'aide")
        self.assertEqual(result, "help")

    @patch("classifier.QuestionClassifier")
    def test_classify_category_rag(self, MockQuestionClassifier):
        mock_classifier_instance = MockQuestionClassifier.return_value
        mock_classifier_instance.classify_question.return_value = "mens_cycle"

        result = classify_category("Comment fonctionne le cycle menstruel ?")
        self.assertEqual(result, "mens_cycle")

    @patch("classifier.QuestionClassifier")
    def test_classify_category_unknown(self, MockQuestionClassifier):
        mock_classifier_instance = MockQuestionClassifier.return_value
        mock_classifier_instance.classify_question.return_value = "unknown_class"

        result = classify_category("Ceci est une question inconnue")
        self.assertEqual(result, "unknown_class")

if __name__ == "__main__":
    unittest.main()
