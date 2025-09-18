
import os
import io
import requests
import subprocess
import tempfile
import base64
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from langdetect import detect
from google.cloud import speech
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from classifier import classify_category
from search_weaviate import get_top_answer, embed_query, dense_search, hybrid_search, rerank_passages
from session_manager import get_session, start_new_session, update_session_activity, save_last_answer
from db import log_frequent_question, get_last_template, set_last_template, get_weaviate_client
from messaging import (
    send_message, send_intro, send_audio_message, send_sticker,
    send_audio_help_template, send_info_image, send_get_help_template,
    send_provide_feedback_template, send_conf_policy_template, send_named_template
)
from imports import get_openai_client, OPENAI_CHAT_MODEL # Importez les variables de imports.py

# Configuration du logging
logging.basicConfig(level=logging.INFO, format=
    "{\"time\":\"%(asctime)s\", \"level\":\"%(levelname)s\", \"message\":\"%(message)s\", \"module\":\"%(module)s\", \"funcName\":\"%(funcName)s\"}"
)
logger = logging.getLogger(__name__)

# === Google STT credentials setup ===
if os.getenv("GOOGLE_KEY_BASE64"):
    try:
        key_data = base64.b64decode(os.getenv("GOOGLE_KEY_BASE64"))
        key_path = "/tmp/google-key.json"
        with open(key_path, "wb") as f:
            f.write(key_data)
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = key_path
    except Exception as e:
        logger.error(f"Erreur lors de la configuration des identifiants Google STT: {e}")

# Template navigation hierarchy
TEMPLATE_PARENTS = {
    "fallback_period": "fallback",
    "fallback_period_color": "fallback_period",
    "fallback_period_quantity": "fallback_period",
    "fallback_period_hygiene": "fallback_period",
    "fallback_hygiene_shower": "fallback_period_hygiene",
    "fallback_hygiene_underwear": "fallback_period_hygiene",
    "fallback_pain_and_mood": "fallback",
    "fallback_mood": "fallback_pain_and_mood",
    "fallback_pain": "fallback_pain_and_mood",
    "fallback_cycle": "fallback",
    "fallback_cycle_irregular": "fallback_cycle",
    "fallback_cycle_tracking": "fallback_cycle"
}

TEMPLATE_INPUT_MAP = {
    "/topics": "fallback",
    "الألم و تقلبات المزاج": "fallback_pain_and_mood",
    "تدبير الألم": "fallback_pain",
    "تقلبات المزاج": "fallback_mood",
    "العادة الشهرية": "fallback_period",
    "لون الدم": "fallback_period_color",
    "كمية الدم": "fallback_period_quantity",
    "نظافتك أثناء الحيض": "fallback_period_hygiene",
    "الدش و الحمام": "fallback_hygiene_shower",
    "الملابس الداخلية الخاصة": "fallback_hygiene_underwear",
    "الدورة الشهرية": "fallback_cycle",
    "عدم إنتظام الدورة": "fallback_cycle_irregular",
    "تتبع الدورة": "fallback_cycle_tracking",
    "رجوع إلى القائمة السابقة": "back"
}

CLOUDFLARE_BASE_URL = "https://pub-e42d7de0d8d0422599849b445ff08c04.r2.dev/"

def detect_language_with_openai(text: str) -> str:
    """
    Détecte la langue du texte en utilisant OpenAI.
    """
    try:
        client = get_openai_client()

        prompt = """
Vous êtes un détecteur de langue. Votre travail consiste à détecter la langue de la requête de l'utilisateur.

Il n'y a que 3 options possibles :
- ar : lorsque l'utilisateur parle arabe ou un dialecte marocain
- fr : lorsque l'utilisateur parle français
- en : lorsque l'utilisateur parle anglais

Vous devez sortir un seul jeton : soit `ar`, `fr`, ou `en`. Rien d'autre. N'essayez pas de répondre à la requête ou d'ajouter des explications.
"""

        response = client.chat.completions.create(
            model=OPENAI_CHAT_MODEL,
            messages=[
                {"role": "system", "content": prompt.strip()},
                {"role": "user", "content": text.strip()}
            ],
            temperature=0,
            max_tokens=5
        )
        language = response.choices[0].message.content.strip().lower()
        return language if language in {"ar", "fr", "en"} else "ar"  # fallback to 'ar'
    except Exception as e:
        logger.error(f"Erreur de détection de langue OpenAI: {e}")
        return "ar"

class ConversationManager:
    def __init__(self, session_timeout: int = 30):
        self.session_timeout = timedelta(minutes=session_timeout)
        self.weaviate_client = get_weaviate_client()

    def session_expired(self, session: Dict[str, Any]) -> bool:
        """
        Vérifie si la session a expiré.
        """
        return datetime.utcnow() - session["last_seen"] > self.session_timeout

    def build_system_prompt(self, lang: str) -> str:
        """
        Construit le prompt système pour le LLM en fonction de la langue.
        Inclut les règles de garde-fou et de formatage pour les citations.
        """
        prompts = {
            "ar": (
                "أنت مساعد افتراضي ودود ومفيد. أجب على الأسئلة بناءً فقط على السياق المقدم. "
                "إذا لم تكن الإجابة موجودة في السياق، قل أنك لا تعرف. "
                "استشهد بالمصادر باستخدام [source] أو [doc_id:line?] في نهاية الجملة ذات الصلة. "
                "ثم أضف قسمًا قصيرًا بعنوان 'المصادر:' في نهاية إجابتك يسرد جميع المصادر المستخدمة."
            ),
            "fr": (
                "Vous êtes un assistant virtuel amical et utile. Répondez aux questions en vous basant uniquement sur le contexte fourni. "
                "Si la réponse n'est pas dans le contexte, dites que vous ne savez pas. "
                "Citez les sources en utilisant [source] ou [doc_id:line?] à la fin de la phrase pertinente. "
                "Ajoutez ensuite une courte section 'Sources:' à la fin de votre réponse listant toutes les sources utilisées."
            ),
            "en": (
                "You are a friendly and helpful virtual assistant. Answer questions based only on the provided context. "
                "If the answer is not in the context, state that you don't know. "
                "Cite sources using [source] or [doc_id:line?] at the end of the relevant sentence. "
                "Then add a short 'Sources:' section at the end of your answer listing all used sources."
            )
        }
        return prompts.get(lang, prompts["en"])

    def retrieve_context(self, query: str, lang: str, category: str) -> List[str]:
        """
        Récupère les chunks pertinents en utilisant search_weaviate.py.
        """
        try:
            # get_top_answer retourne déjà une liste de textes de chunks
            chunks = get_top_answer(query, lang, category, "user_id_placeholder") # user_id n'est pas utilisé dans get_top_answer pour le moment
            return chunks
        except Exception as e:
            logger.error(f"Erreur lors de la récupération du contexte: {e}")
            return []

    def generate_answer(self, query: str, passages: List[str], lang: str) -> str:
        """
        Génère une réponse en utilisant le modèle de chat OpenAI avec les passages fournis comme contexte.
        """
        context = "\n\n".join(passages)
        if not context:
            return self.get_apology_text(lang)

        prompt = f"""
        Question: {query}

        Contexte:
        {context}

        Répondez à la question en utilisant uniquement le contexte fourni. Si la réponse n'est pas dans le contexte, dites que vous ne savez pas. Citez les sources en utilisant [source] ou [doc_id:line?] à la fin de la phrase pertinente. Ajoutez ensuite une courte section 'Sources:' à la fin de votre réponse listant toutes les sources utilisées.
        """
        try:
            client = get_openai_client()
            response = client.chat.completions.create(
                model=OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": self.build_system_prompt(lang)},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0, # Déterministe pour les chemins de production
                max_tokens=500
            )
            answer = response.choices[0].message.content.strip()
            return answer
        except Exception as e:
            logger.error(f"Erreur lors de la génération de la réponse par OpenAI: {e}")
            return self.get_apology_text(lang)

    def handle_incoming_message(self, real_number: str, user_id: str, message_data: Dict[str, Any]):
        session = get_session(user_id)
        if not session or self.session_expired(session):
            start_new_session(user_id)
            session = get_session(user_id)

        update_session_activity(user_id, state="in_conversation")
        msg_type = message_data.get("type")

        if msg_type == "audio":
            media_id = message_data["audio"].get("id")
            if not media_id:
                logger.warning("ID média audio manquant.")
                return
            duration = self.get_audio_duration(media_id)
            lang = session.get("preferred_language", "ar")
            if duration is None or duration > 60:
                msg = self.get_too_long_message(lang)
                send_message(real_number, msg)
                return
            update_session_activity(user_id, last_audio_id=media_id)
            send_audio_help_template(real_number)
            return

        if msg_type == "text":
            query = message_data["text"]["body"].strip()
            session_lang = session.get("preferred_language", "ar")
            try:
                lang = detect_language_with_openai(query)
                update_session_activity(user_id, preferred_language=lang)
            except Exception:
                lang = session_lang

            if self.handle_greeting(query.lower(), real_number, lang):
                return

            if self.check_and_handle_command(query.lower(), real_number, lang):
                return

            mapped_template = TEMPLATE_INPUT_MAP.get(query)
            if mapped_template == "back":
                current = get_last_template(user_id)
                parent = TEMPLATE_PARENTS.get(current, "fallback")
                set_last_template(user_id, parent)
                send_named_template(real_number, parent)
                return
            elif mapped_template:
                set_last_template(user_id, mapped_template)
                send_named_template(real_number, mapped_template)
                return

            category = classify_category(query)
            logger.info(f"Catégorie classifiée pour la requête '{query}': {category}")

            # Gestion des stickers
            if category.startswith("sticker_"):
                sticker_name = category.replace("sticker_", "")
                sticker_path = f"Marwa_data/sticker/{sticker_name}.png" # Assurez-vous que les extensions sont correctes
                if not os.path.exists(sticker_path):
                    sticker_path = f"Marwa_data/sticker/{sticker_name}.webp" # Essayer .webp si .png n'existe pas
                if os.path.exists(sticker_path):
                    send_sticker(real_number, sticker_path)
                    log_frequent_question(user_id, query, f"[STICKER: {sticker_name}]", 1, category, lang, source_type="text")
                else:
                    logger.warning(f"Sticker non trouvé pour la catégorie: {category} aux chemins {sticker_path}")
                    self.send_apology(real_number, lang)
                return

            if category == "help":
                send_get_help_template(real_number)
                return

            # --- Intégration RAG ---
            retrieved_passages = self.retrieve_context(query, lang, category)
            
            if not retrieved_passages:
                log_frequent_question(user_id, query, "[NO MATCH]", 0, category, lang, source_type="text")
                self.send_apology(real_number, lang)
                return

            answer = self.generate_answer(query, retrieved_passages, lang)

            log_frequent_question(user_id, query, answer, 1, category, lang, source_type="text")
            full_msg = answer + self.feedback_footer(lang)
            msg_id = send_message(real_number, full_msg)
            if msg_id:
                save_last_answer(user_id, query, answer, msg_id)

    def handle_audio_language_reply(self, real_number: str, user_id: str, language_button_text: str):
        lang_map = {
            "دارجة المغربية/ darija": "ar",
            "الفرنسية / français": "fr",
            "english / الإنجليزية": "en",
            "darija": "ar", "français": "fr", "english": "en"
        }
        lang = lang_map.get(language_button_text.strip().lower())
        if not lang:
            self.send_apology(real_number, "ar")
            return

        update_session_activity(user_id, preferred_language=lang)
        session = get_session(user_id)
        media_id = session.get("last_audio_id")
        if not media_id:
            send_message(real_number, "🚫 No recent audio found to transcribe.")
            return

        transcription = self.handle_audio_message(media_id, lang, user_id)
        if not transcription:
            self.send_apology(real_number, lang)
            return

        category = classify_category(transcription)
        logger.info(f"Catégorie classifiée pour la transcription audio '{transcription}': {category}")

        # Gestion des stickers pour l'audio
        if category.startswith("sticker_"):
            sticker_name = category.replace("sticker_", "")
            sticker_path = f"Marwa_data/sticker/{sticker_name}.png"
            if not os.path.exists(sticker_path):
                sticker_path = f"Marwa_data/sticker/{sticker_name}.webp"
            if os.path.exists(sticker_path):
                send_sticker(real_number, sticker_path)
                log_frequent_question(user_id, transcription, f"[STICKER: {sticker_name}]", 1, category, lang, source_type="audio")
            else:
                logger.warning(f"Sticker non trouvé pour la catégorie audio: {category} aux chemins {sticker_path}")
                self.send_apology(real_number, lang)
            return

        # --- Intégration RAG pour l'audio ---
        retrieved_passages = self.retrieve_context(transcription, lang, category)
        
        if not retrieved_passages:
            log_frequent_question(user_id, transcription, "[NO MATCH]", 0, category, lang, source_type="audio")
            self.send_apology(real_number, lang)
            return

        answer = self.generate_answer(transcription, retrieved_passages, lang)

        log_frequent_question(user_id, transcription, answer, 1, category, lang, source_type="audio")
        full_msg = answer + self.feedback_footer(lang)
        msg_id = send_message(real_number, full_msg)
        if msg_id:
            save_last_answer(user_id, transcription, answer, msg_id)

    def send_apology(self, real_number: str, lang: str):
        """
        Envoie un message d'excuses à l'utilisateur.
        """
        send_message(real_number, self.get_apology_text(lang))

    def get_apology_text(self, lang: str) -> str:
        """
        Retourne le texte d'excuses en fonction de la langue.
        """
        return {
            "ar": "عفواً، لم أفهم جيداً... هل يمكنك أن تشرح أكثر ؟ 💛",
            "fr": "Oups, pas compris… Peux-tu reformuler ? 💛",
            "en": "Oops, couldn't quite understand… Could you rephrase? 💛"
        }.get(lang, "Oops… could you clarify?")

    def get_too_long_message(self, lang: str) -> str:
        """
        Retourne le message pour les audios trop longs.
        """
        return {
            "ar": "هذا الصوت طويل جدًا...  من فضلك ارسل صوت اقل من دقيقه؟",
            "fr": "Ce message vocal est trop long… il ne peut pas dépasser 1 min !",
            "en": "This voice message is too long… please send under 1 minute."
        }.get(lang, self.get_apology_text(lang))

    def get_audio_duration(self, media_id: str) -> Optional[float]:
        """
        Récupère la durée d'un fichier audio via l'API WhatsApp Cloud.
        """
        try:
            token = os.getenv("SYSTEM_TOKEN")
            if not token:
                logger.error("SYSTEM_TOKEN non défini pour récupérer la durée audio.")
                return None

            headers = {"Authorization": f"Bearer {token}"}
            info_url = f"https://graph.facebook.com/v17.0/{media_id}"
            info_resp = requests.get(info_url, headers=headers)
            info_resp.raise_for_status() # Lève une exception pour les codes d'état HTTP d'erreur
            info = info_resp.json()
            url = info.get("url")
            if not url:
                logger.warning(f"URL média non trouvée dans la réponse: {info}")
                return None

            # Télécharger le fichier audio
            audio_resp = requests.get(url, headers=headers)
            audio_resp.raise_for_status()
            audio_data = audio_resp.content

            with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
                f.write(audio_resp.content)
                path = f.name

            # Utiliser ffprobe pour obtenir la durée
            cmd = [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path
            ]
            out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            if out.returncode != 0:
                logger.error(f"Erreur ffprobe: {out.stderr}")
                return None

            duration = float(out.stdout.strip())
            return duration
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur réseau lors de la transcription audio: {e}")
            return None
        except ValueError as e:
            logger.error(f"Erreur de valeur lors du traitement de la durée audio: {e}")
            return None
        except Exception as e:
            logger.error(f"Erreur inattendue lors de la récupération de la durée audio: {e}")
            return None
        finally:
            if 'path' in locals() and os.path.exists(path):
                os.remove(path)

    def handle_greeting(self, text: str, real_number: str, lang: str) -> bool:
        """
        Gère les salutations de l'utilisateur.
        """
        greets = {
            "ar": ["سلام", "مرحبا", "أهلا"],
            "fr": ["bonjour", "salut", "coucou"],
            "en": ["hello", "hi", "hey"]
        }
        if any(text.startswith(w) for w in greets.get(lang, [])):
            send_intro(real_number, lang)
            return True
        return False

    def check_and_handle_command(self, text: str, real_number: str, lang: str) -> bool:
        """
        Vérifie et gère les commandes spéciales de l'utilisateur.
        """
        cmds = {
            "/feedback": send_provide_feedback_template,
            "/info": send_info_image,
            "/topics": lambda num: send_named_template(num, "fallback"),
            "/policy": send_conf_policy_template,
            "/help": send_get_help_template
        }
        for cmd, fn in cmds.items():
            if text.startswith(cmd):
                fn(real_number)
                if cmd == "/topics":
                    set_last_template(real_number, "fallback")
                return True
        if text.lower() in ["exit", "bye"]:
            send_message(real_number, "👋 Bye! Take care 🌸")
            return True
        return False

    def feedback_footer(self, lang: str) -> str:
        """
        Retourne le pied de page de feedback en fonction de la langue.
        """
        footers = {
            "ar": "\n\n👍 👎 ❤️ يرجى التفاعل مع هذه الإجابة لمساعدتي على التحسن",
            "fr": "\n\n👍 👎 ❤️ Réagis à cette réponse pour nous aider !",
            "en": "\n\n👍 👎 ❤️ React to this answer to help me improve!"
        }
        return footers.get(lang, footers["en"])

    def handle_audio_message(self, media_id: str, user_lang: str = "ar", user_id: Optional[str] = None) -> Optional[str]:
        """
        Gère la transcription d'un message audio.
        """
        try:
            lang_map = {
                "ar": "ar-MA",
                "fr": "fr-FR",
                "en": "en-US"
            }
            google_lang_code = lang_map.get(user_lang, "ar-MA")

            token = os.getenv("SYSTEM_TOKEN")
            if not token:
                logger.error("Missing WhatsApp access token for audio transcription.")
                return None

            media_info_url = f"https://graph.facebook.com/v17.0/{media_id}"
            headers = {"Authorization": f"Bearer {token}"}

            media_url_resp = requests.get(media_info_url, headers=headers)
            media_url_resp.raise_for_status()
            media_json = media_url_resp.json()
            logger.info(f"Réponse métadonnées média pour {user_id or 'unknown'}: {media_json}")

            if "url" not in media_json:
                logger.warning(f"URL média non trouvée dans la réponse: {media_json}")
                return None

            media_download_url = media_json["url"]

            audio_resp = requests.get(media_download_url, headers=headers)
            audio_resp.raise_for_status()
            audio_data = audio_resp.content

            # Utiliser Google Cloud Speech-to-Text
            client_stt = speech.SpeechClient()
            audio = speech.RecognitionAudio(content=audio_data)
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.OGG_OPUS, # WhatsApp audio format
                sample_rate_hertz=16000, # Assumed sample rate
                language_code=google_lang_code,
            )

            response = client_stt.recognize(config=config, audio=audio)
            transcription = " ".join([result.alternatives[0].transcript for result in response.results])
            logger.info(f"Transcription audio: {transcription}")
            return transcription

        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur réseau lors de la transcription audio: {e}")
            return None
        except Exception as e:
            logger.error(f"Erreur inattendue lors de la transcription audio: {e}")
            return None




