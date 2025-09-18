
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Configuration des modèles OpenAI
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-large")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")

def get_openai_client() -> OpenAI:
    """
    Retourne une instance du client OpenAI, en s'assurant que la clé API est définie.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is not set in environment variables.")
    return OpenAI(api_key=api_key)

# Exposer les noms de modèles pour une utilisation facile
__all__ = ["get_openai_client", "OPENAI_EMBED_MODEL", "OPENAI_CHAT_MODEL"]


