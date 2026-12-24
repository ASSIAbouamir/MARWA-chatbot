
import os
import weaviate
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv
import mysql.connector
import logging

from imports import OPENAI_CHAT_MODEL, OPENAI_EMBED_MODEL # Importez les variables de imports.py

load_dotenv()

# Configuration du logging
logging.basicConfig(level=logging.INFO, format=
    "{\"time\":\"%(asctime)s\", \"level\":\"%(levelname)s\", \"message\":\"%(message)s\", \"module\":\"%(module)s\", \"funcName\":\"%(funcName)s\"}"
)
logger = logging.getLogger(__name__)

# Configuration Weaviate
WEAVIATE_ENDPOINT = os.getenv("WEAVIATE_ENDPOINT")
WEAVIATE_API_KEY = os.getenv("WEAVIATE_API_KEY")

def get_weaviate_client() -> weaviate.Client:
    """
    Initialise et retourne le client Weaviate.
    Utilise les variables d'environnement pour la configuration.
    """
    if not WEAVIATE_ENDPOINT or not WEAVIATE_API_KEY:
        logger.error("WEAVIATE_ENDPOINT and WEAVIATE_API_KEY must be set in .env")
        raise ValueError("WEAVIATE_ENDPOINT and WEAVIATE_API_KEY must be set in .env")

    try:
        client = weaviate.Client(
            url=WEAVIATE_ENDPOINT,
            auth_client_secret=weaviate.AuthApiKey(WEAVIATE_API_KEY),
            additional_headers={
                "X-OpenAI-Api-Key": os.getenv("OPENAI_API_KEY"), # Toujours nécessaire pour Weaviate
            },
            timeout_config=(5, 15) # Connexion timeout, read timeout
        )
        # Health check
        if not client.is_ready():
            raise ConnectionError("Weaviate client could not connect.")
        logger.info("Connexion Weaviate réussie.")
        return client
    except Exception as e:
        logger.error(f"Erreur de connexion Weaviate: {e}", exc_info=True)
        raise

def ensure_schema(client: weaviate.Client, class_name: str):
    """
    Crée le schéma Weaviate si il n'existe pas.
    """
    language = class_name.split("_")[-1]
    schema = {
        "class": class_name,
        "description": f"Documents for Marwa chatbot in {language} language",
        "vectorizer": "none", # Les embeddings sont fournis manuellement
        "properties": [
            {"name": "doc_id", "dataType": ["text"], "description": "ID du document parent"},
            {"name": "text", "dataType": ["text"], "description": "Contenu du chunk"},
            {"name": "language", "dataType": ["text"], "description": "Langue du chunk"},
            {"name": "source_path", "dataType": ["text"], "description": "Chemin du fichier source"},
            {"name": "created_at", "dataType": ["date"], "description": "Date de création/indexation"},
            {"name": "chunk_id", "dataType": ["text"], "description": "ID unique du chunk"}
        ]
    }
    try:
        client.schema.create_class(schema)
        logger.info(f"Schéma pour la classe {class_name} créé.")
    except weaviate.exceptions.UnexpectedStatusCodeException as e:
        if "already exists" in str(e):
            logger.info(f"Schéma pour la classe {class_name} existe déjà.")
        else:
            logger.error(f"Erreur lors de la création du schéma pour la classe {class_name}: {e}", exc_info=True)
            raise e

def upsert_batch(client: weaviate.Client, class_name: str, items: List[Dict[str, Any]]):
    """
    Insère ou met à jour un lot d'éléments dans Weaviate.
    Chaque élément doit contenir 'properties' et 'vector'.
    """
    try:
        with client.batch as batch:
            for item in items:
                batch.add_data_object(
                    properties=item["properties"],
                    class_name=class_name,
                    vector=item["vector"]
                )
        logger.info(f"Lot de {len(items)} éléments upserted dans {class_name}.")
    except Exception as e:
        logger.error(f"Erreur lors de l'upsertion du lot dans {class_name}: {e}", exc_info=True)
        raise

def delete_by_doc_id(client: weaviate.Client, class_name: str, doc_id: str):
    """
    Supprime les objets Weaviate par doc_id.
    """
    where_filter = {
        "path": ["doc_id"],
        "operator": "Equal",
        "valueText": doc_id
    }
    try:
        response = client.batch.delete_objects(
            class_name=class_name,
            where=where_filter,
            output="verbose",
            dry_run=False,
        )
        logger.info(f"Suppression des objets avec doc_id='{doc_id}' dans {class_name}: {response}")
    except Exception as e:
        logger.error(f"Erreur lors de la suppression par doc_id: {e}", exc_info=True)
        raise

def close_weaviate_client(client: weaviate.Client):
    """
    Ferme la connexion Weaviate si nécessaire (pour les clients HTTP).
    """
    if client:
        try:
            # Le client 3.x n'a pas toujours de méthode close().
            getattr(client, "close", lambda: None)()
            logger.info("Connexion Weaviate fermée.")
        except Exception as e:
            logger.error(f"Erreur lors de la fermeture du client Weaviate: {e}", exc_info=True)

# Fonctions MySQL existantes
def connect_db():
    missing = [name for name in ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME") if not os.getenv(name)]
    if missing:
        logger.error(f"Base de données non configurée. Variables manquantes : {', '.join(missing)}")
        return None
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            port=int(os.getenv("DB_PORT", 3306)),
            autocommit=True
        )
        logger.info("Connexion MySQL réussie.")
        return conn
    except Exception as e:
        logger.error(f"❌ Échec de la connexion à la base de données MySQL: {e}", exc_info=True)
        return None

def log_frequent_question(user_id, question, answer, matched, category, language, source_type="text"):
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": user_id,
        "question": question,
        "answer": answer,
        "matched": matched,
        "category": category,
        "language": language,
        "source_type": source_type
    }
    conn = connect_db()
    if not conn:
        logger.error("❌ Impossible de se connecter à la base de données pour enregistrer la question fréquente.", extra={"user_id": user_id, "question": question})
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO freq_questions_log
            (timestamp, user_id, question, answer, matched, category, language, source_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            entry["timestamp"], entry["user_id"], entry["question"],
            entry["answer"], entry["matched"], entry["category"],
            entry["language"], entry["source_type"]
        ))
        conn.commit()
        logger.info("Question fréquente enregistrée.", extra=entry)
    except Exception as e:
        logger.error(f"❌ Échec de l'enregistrement de la question fréquente: {e}", exc_info=True, extra=entry)
    finally:
        if conn:
            conn.close()

def save_reacted_message(user_id, question, answer, reaction):
    conn = connect_db()
    if not conn:
        logger.error("❌ Échec de la connexion à la base de données dans save_reacted_message.", extra={"user_id": user_id})
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO feedback (user_id, question, answer, reaction)
            VALUES (%s, %s, %s, %s)
        """, (user_id, question, answer, reaction))
        conn.commit()
        logger.info("Message réagi enregistré.", extra={"user_id": user_id, "question": question, "reaction": reaction})
    except Exception as e:
        logger.error(f"❌ Échec de l'enregistrement du feedback: {e}", exc_info=True, extra={"user_id": user_id, "question": question, "reaction": reaction})
    finally:
        if conn:
            conn.close()

def get_last_template(user_id):
    conn = connect_db()
    if not conn:
        logger.error("❌ Échec de la connexion à la base de données dans get_last_template.", extra={"user_id": user_id})
        return "fallback"
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT last_template FROM user_templates WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        template = row[0] if row and row[0] else "fallback"
        logger.info("Dernier template récupéré.", extra={"user_id": user_id, "template": template})
        return template
    except Exception as e:
        logger.error(f"❌ Échec de la récupération du dernier template: {e}", exc_info=True, extra={"user_id": user_id})
        return "fallback"
    finally:
        if conn:
            conn.close()

def set_last_template(user_id, template):
    conn = connect_db()
    if not conn:
        logger.error("❌ Échec de la connexion à la base de données dans set_last_template.", extra={"user_id": user_id, "template": template})
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO user_templates (user_id, last_template)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE last_template = VALUES(last_template)
        """, (user_id, template))
        conn.commit()
        logger.info("Dernier template défini.", extra={"user_id": user_id, "template": template})
    except Exception as e:
        logger.error(f"❌ Échec de la définition du dernier template: {e}", exc_info=True, extra={"user_id": user_id, "template": template})
    finally:
        if conn:
            conn.close()
