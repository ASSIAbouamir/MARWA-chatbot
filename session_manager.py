
import os
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from db import connect_db

# Configuration du logging
logging.basicConfig(level=logging.INFO, format=
    "{\"time\":\"%(asctime)s\", \"level\":\"%(levelname)s\", \"message\":\"%(message)s\", \"module\":\"%(module)s\", \"funcName\":\"%(funcName)s\"}"
)
logger = logging.getLogger(__name__)

SESSION_TIMEOUT = timedelta(minutes=30)

def generate_user_id(phone_number: str) -> str:
    """
    Génère un ID utilisateur unique à partir du numéro de téléphone.
    """
    salt = os.getenv("HASH_SALT")
    if not salt:
        raise ValueError("HASH_SALT must be set: without a private salt, the phone number can be guessed from the ID.")
    base = salt + phone_number
    return "user_" + hashlib.sha256(base.encode()).hexdigest()[:8]

def get_session(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Récupère la session utilisateur depuis la base de données.
    """
    conn = connect_db()
    if not conn:
        logger.error(f"Échec de la connexion à la base de données pour get_session() avec l'utilisateur {user_id}")
        return None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        if row:
            session_start = row[3]
            last_seen = row[4]
            # Convertir les chaînes ISO au format datetime si nécessaire
            if isinstance(session_start, str):
                session_start = datetime.fromisoformat(session_start)
            if isinstance(last_seen, str):
                last_seen = datetime.fromisoformat(last_seen)
            
            # Vérifier si la session est toujours active
            if datetime.utcnow() - last_seen < SESSION_TIMEOUT:
                return {
                    "user_id": row[0],
                    "state": row[1],
                    "preferred_language": row[2] or "ar", # Default to 'ar' if None
                    "session_start": session_start,
                    "last_seen": last_seen,
                    "last_question": row[5],
                    "last_answer": row[6],
                    "last_message_id": row[7],
                    "last_audio_id": row[8]
                }
            else:
                logger.info(f"Session expirée pour l'utilisateur {user_id}")
                return None
        return None
    except Exception as e:
        logger.error(f"Erreur dans get_session pour {user_id}: {e}")
        return None
    finally:
        if conn:
            conn.close()

def start_new_session(user_id: str):
    """
    Démarre une nouvelle session utilisateur ou met à jour une session existante.
    """
    now = datetime.utcnow().isoformat()
    conn = connect_db()
    if not conn:
        logger.error(f"Échec de la connexion à la base de données pour start_new_session() avec l'utilisateur {user_id}")
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sessions (
                user_id, state, preferred_language, session_start, last_seen,
                last_question, last_answer, last_message_id, last_audio_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                state = VALUES(state),
                preferred_language = VALUES(preferred_language),
                session_start = VALUES(session_start),
                last_seen = VALUES(last_seen),
                last_question = VALUES(last_question),
                last_answer = VALUES(last_answer),
                last_message_id = VALUES(last_message_id),
                last_audio_id = VALUES(last_audio_id)
        """, (
            user_id, "begin_conversation", None, now, now,
            None, None, None, None
        ))
        conn.commit()
        logger.info(f"Nouvelle session démarrée/mise à jour pour {user_id}")
    except Exception as e:
        logger.error(f"Erreur dans start_new_session pour {user_id}: {e}")
    finally:
        if conn:
            conn.close()

def update_session_activity(user_id: str, state: Optional[str] = None, preferred_language: Optional[str] = None, last_audio_id: Optional[str] = None):
    """
    Met à jour l'activité de la session utilisateur.
    """
    now = datetime.utcnow().isoformat()
    conn = connect_db()
    if not conn:
        logger.error(f"Échec de la connexion à la base de données pour update_session_activity pour {user_id}")
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE sessions
            SET state = COALESCE(%s, state),
                preferred_language = COALESCE(%s, preferred_language),
                last_audio_id = COALESCE(%s, last_audio_id),
                last_seen = %s
            WHERE user_id = %s
        """, (state, preferred_language, last_audio_id, now, user_id))
        conn.commit()
        logger.info(f"Activité de session mise à jour pour {user_id}")
    except Exception as e:
        logger.error(f"Échec de la mise à jour de l'activité de session pour {user_id}: {e}")
    finally:
        if conn:
            conn.close()

def save_last_answer(user_id: str, question: str, answer: str, message_id: str):
    """
    Sauvegarde la dernière question, réponse et ID de message dans la session.
    """
    conn = connect_db()
    if not conn:
        logger.error(f"Échec de la connexion à la base de données pour save_last_answer pour {user_id}")
        return
    try:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE sessions
            SET last_question = %s,
                last_answer = %s,
                last_message_id = %s
            WHERE user_id = %s
        """, (question, answer, message_id, user_id))
        conn.commit()
        logger.info(f"Dernière réponse sauvegardée pour {user_id}")
    except Exception as e:
        logger.error(f"Échec de la sauvegarde de la dernière réponse pour {user_id}: {e}")
    finally:
        if conn:
            conn.close()
