#!/bin/bash
set -e

# Exécute tous les tests. Aucun service externe n'est appelé.
OPENAI_API_KEY="${OPENAI_API_KEY:-test}" python3 -m unittest test_db test_classifier test_search_weaviate test_app
