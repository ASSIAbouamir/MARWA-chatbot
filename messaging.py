
import os
import requests
import json
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO, format=
    "{\"time\":\"%(asctime)s\", \"level\":\"%(levelname)s\", \"message\":\"%(message)s\", \"module\":\"%(module)s\", \"funcName\":\"%(funcName)s\"}"
)
logger = logging.getLogger(__name__)


def mask_phone(phone: str) -> str:
    """Garde seulement les deux derniers chiffres, pour ne pas écrire de numéro dans les journaux."""
    return "***" + str(phone)[-2:]


WHATSAPP_ACCESS_TOKEN = os.getenv("SYSTEM_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")

# === Send plain text message ===
def send_message(user_id: str, message: str) -> str | None:
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "text",
        "text": {
            "body": message
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status() # Lève une exception pour les codes d'état HTTP d'erreur
        result = response.json()
        logger.info(f"📤 Sent TEXT to {mask_phone(user_id)}")
        return result["messages"][0]["id"] if "messages" in result else None
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du message texte à {mask_phone(user_id)}: {e}")
        return None

# === Send AUDIO HELP Template ===
def send_audio_help_template(user_id: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": "audio_help",
            "language": {"code": "ar_MA"}  # adjust if you have different versions
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent AUDIO HELP TEMPLATE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template audio_help à {mask_phone(user_id)}: {e}")

# === Send INTRO ===
def send_intro(user_id: str, language_code: str):
    if language_code == "fr":
        message = (
            "🌸 Coucou! Moi, c’est Marwa, une professionnelle de santé et ton chatbot de confiance. \n\n"
            "Ici, tu peux poser toutes tes questions sur les règles et la santé sexuelle, sans peur et sans jugement.\n\n "
            "Mon but est de t’aider à mieux comprendre ton corps et à te sentir plus à l’aise avec ces sujets.\n\n "
            "Peu importe ta question, je suis là pour te donner des réponses claires et fiables.\n\n "
            "Tu n’es pas seule, alors demande-moi ce que tu veux! ✨\n\n"
        )
    elif language_code == "ar":
        message = (
            "🌸 سلاام! أنا مروة، أخصائية صحة و شات بوت الموثوقة ديالك. \n\n"
            "يمكن ليك هنا طرحي أي أسئلة عن الدورة الشهرية، البلوغ، والصحة الجنسية - بلا خوف ولا أحكام. \n\n"
            "الهدف ديالي هو نعاونك على فهم جسمك بشكل أفضل و تحسي براحة أكبر مع هذه المواضيع.\n\n "
            "كيفما كان السؤال ديالك، أنا هنا باش نعطيك إجابات واضحة وموثوقة. \n\n"
            "نتي ماشي بوحدك ،فبلاما تترددي باش تسوليني على أي حاجة بغيتي !✨\n\n"
        )
    else:
        message = (
            "🌸 Hey there! I'm Marwa, a health professional and your trusted chatbot. \n\n"
            "Here, you can ask any questions about periods, puberty and sexual health - without fear or judgment.\n\n "
            "My goal is to help you better understand your body and feel more comfortable with these topics. \n\n"
            "Whatever your question is, I’m here to give you clear and reliable answers. \n\n"
            "You’re not alone, so ask me anything you want! ✨\n\n"
        )

    logger.info(f"📤 Sending INTRO message to {mask_phone(user_id)} in language: {language_code}")
    send_message(user_id, message)

# === Send AUDIO ===
def send_audio_message(user_id: str, audio_url: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "audio",
        "audio": {
            "link": audio_url
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent AUDIO to {mask_phone(user_id)} | Audio URL: {audio_url}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du message audio à {mask_phone(user_id)}: {e}")

# === Send STICKER ===
def send_sticker(user_id: str, sticker_path: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    # WhatsApp API requires a publicly accessible URL for stickers/images
    # For local files, you would need to upload them first and get a URL
    # For now, assuming sticker_path is a URL or needs to be handled by an upload mechanism
    # If sticker_path is a local file path, this will fail.
    # For this example, let's assume it's a URL for simplicity or a placeholder for future upload logic.
    # If it's a local path, you'd need to implement media upload to WhatsApp Cloud API.
    
    # Placeholder for actual media upload if sticker_path is a local file
    # For now, we'll treat sticker_path as a direct link for testing purposes.
    # In a real scenario, you'd upload the file to WhatsApp and get a media ID or URL.
    
    # Example of how you might upload a local file (requires more complex logic):
    # if not sticker_path.startswith("http"):
    #     media_id = upload_media_to_whatsapp(sticker_path) # This function would need to be implemented
    #     if media_id:
    #         payload["image"] = {"id": media_id}
    #     else:
    #         logger.error(f"Failed to upload sticker {sticker_path}")
    #         return
    # else:
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "image",
        "image": {
            "link": sticker_path # Assuming sticker_path is already a public URL
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent STICKER to {mask_phone(user_id)} | Sticker URL: {sticker_path}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du sticker à {mask_phone(user_id)}: {e}")

# === Send GET HELP Template ===
def send_get_help_template(user_id: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": "get_help",
            "language": {"code": "en"}
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent GET HELP TEMPLATE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template get_help à {mask_phone(user_id)}: {e}")

# === Send FEEDBACK Template ===
def send_provide_feedback_template(user_id: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": "provide_feedback",
            "language": {"code": "en"}
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent FEEDBACK TEMPLATE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template provide_feedback à {mask_phone(user_id)}: {e}")

# === Send POLICY Template ===
def send_conf_policy_template(user_id: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": "conf_policy",
            "language": {"code": "fr"}
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent CONF POLICY TEMPLATE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template conf_policy à {mask_phone(user_id)}: {e}")

# === Send TOPICS Template ===
def send_topics_template(user_id: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": "topics_and_fallback",
            "language": {"code": "en"}
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent TOPICS TEMPLATE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template topics_and_fallback à {mask_phone(user_id)}: {e}")

# === Send INFO IMAGE ===
def send_info_image(user_id: str):
    info_image_url = "https://pub-e42d7de0d8d0422599849b445ff08c04.r2.dev/info.png"
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "image",
        "image": {
            "link": info_image_url
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent INFO IMAGE to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi de l'image d'info à {mask_phone(user_id)}: {e}")

# === Send ANY named template (for fallback tree navigation) ===
def send_named_template(user_id: str, template_name: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": user_id,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": "ar_MA"} 
        }
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        logger.info(f"📤 Sent TEMPLATE '{template_name}' to {mask_phone(user_id)}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Erreur lors de l'envoi du template nommé '{template_name}' à {mask_phone(user_id)}: {e}")
