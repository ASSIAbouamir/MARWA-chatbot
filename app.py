
import os
import json
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from dotenv import load_dotenv

from conversation_manager import ConversationManager
from session_manager import generate_user_id, get_session, save_last_answer
from db import save_reacted_message, get_weaviate_client # Importez get_weaviate_client
from schemas import ChatRequest, ChatResponse, HealthResponse # Importez les schémas Pydantic

load_dotenv()

# Configuration du logging
logging.basicConfig(level=logging.INFO, format=
    "{\"time\":\"%(asctime)s\", \"level\":\"%(levelname)s\", \"message\":\"%(message)s\", \"module\":\"%(module)s\", \"funcName\":\"%(funcName)s\"}"
)
logger = logging.getLogger(__name__)

# ✅ Create FastAPI app
app = FastAPI(
    title="Marwa Chatbot API",
    description="API for the Marwa chatbot, integrating RAG with Weaviate and OpenAI.",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Permettre toutes les origines pour le développement. À ajuster en production.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Load verify token from env
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN") # Utiliser VERIFY_TOKEN pour cohérence

# ✅ Create conversation manager instance
cm = ConversationManager()

@app.on_event("startup")
async def startup_event():
    """Événement de démarrage pour initialiser les clients ou les connexions."""
    try:
        # Initialiser le client Weaviate au démarrage
        app.state.weaviate_client = get_weaviate_client()
        logger.info("Client Weaviate initialisé au démarrage.")
    except Exception as e:
        logger.error(f"Échec de l'initialisation du client Weaviate au démarrage: {e}", exc_info=True)
        # Vous pouvez choisir de lever l'exception ou de gérer la défaillance gracieusement

@app.on_event("shutdown")
async def shutdown_event():
    """Événement d'arrêt pour fermer les clients ou les connexions."""
    if hasattr(app.state, "weaviate_client") and app.state.weaviate_client:
        try:
            app.state.weaviate_client.close()
            logger.info("Client Weaviate fermé à l'arrêt.")
        except Exception as e:
            logger.error(f"Erreur lors de la fermeture du client Weaviate: {e}", exc_info=True)

@app.get("/webhook")
async def verify_webhook(request: Request):
    params = request.query_params
    if params.get("hub.mode") == "subscribe" and params.get("hub.verify_token") == VERIFY_TOKEN:
        logger.info("Webhook verified successfully.")
        return int(params.get("hub.challenge", 0))
    logger.warning("Webhook verification failed.", extra={"details": {"mode": params.get("hub.mode"), "token_match": params.get("hub.verify_token") == VERIFY_TOKEN}})
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def whatsapp_webhook(request: Request):
    try:
        data = await request.json()

        # 🧾 Print JSON compacted (1 line)
        compact_data = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        logger.info(f"📩 Raw Webhook JSON (1-line): {compact_data}")

        message_data = data.get("entry", [{}])[0].get("changes", [{}])[0].get("value", {})
        messages = message_data.get("messages", [])

        if not messages:
            logger.info("No valid message received in webhook.", extra={"webhook_data": data})
            return JSONResponse(content={"status": "No valid message received"})

        message = messages[0]
        real_number = message.get("from")
        user_id = generate_user_id(real_number)
        message_type = message.get("type")

        # 🧠 Basic summary print
        msg_body = (
            message.get("text", {}).get("body")
            or message.get("reaction", {}).get("emoji")
            or message.get("audio", {}).get("id", "🔊(audio)")
            or f"(media:{message_type})"
        )
        logger.info(f"📩 From {real_number} (user_id={user_id}) | Type: {message_type} | Content: {msg_body}", extra={"user_id": user_id, "message_type": message_type, "message_content": msg_body})

        if message_type in ["text", "audio"]:
            cm.handle_incoming_message(real_number, user_id, message)

        elif message_type == "button":
            selected = message["button"]["text"].strip()
            logger.info(f"🔘 Button clicked: '{selected}' by user {user_id}", extra={"user_id": user_id, "button_text": selected})

            # ✅ Fallback template button (handled like text)
            # TEMPLATE_INPUT_MAP n'est plus utilisé directement ici, la logique est dans conversation_manager
            cm.handle_incoming_message(real_number, user_id, {
                "type": "text",
                "text": {"body": selected}
            })

        elif message_type == "reaction":
            reaction = message["reaction"]["emoji"]
            message_id = message["reaction"]["message_id"]
            session = get_session(user_id)

            if session and session.get("last_message_id") == message_id:
                logger.info(f"❤️ Feedback received from {user_id}: {reaction}", extra={"user_id": user_id, "reaction": reaction, "message_id": message_id})
                save_reacted_message(
                    user_id=user_id,
                    question=session.get("last_question"),
                    answer=session.get("last_answer"),
                    reaction=reaction
                )
            else:
                logger.warning(f"⚠️ Feedback message ID does not match last message for {user_id}", extra={"user_id": user_id, "received_message_id": message_id, "expected_message_id": session.get("last_message_id") if session else "N/A"})

        return JSONResponse(content={"status": "OK"})

    except ValidationError as e:
        logger.error(f"❌ Validation error in webhook: {e.errors()}", exc_info=True, extra={"validation_errors": e.errors()})
        raise HTTPException(status_code=422, detail=json.dumps(e.errors()))
    except Exception as e:
        logger.error(f"❌ Webhook handling error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Endpoint pour interagir avec le chatbot.
    """
    try:
        # La logique de conversation est déjà dans ConversationManager
        # Nous allons simuler l'appel à handle_incoming_message pour obtenir la réponse
        # Note: handle_incoming_message envoie directement le message via messaging.py
        # Pour cet endpoint, nous devons modifier ConversationManager pour qu'il retourne la réponse
        # ou créer une nouvelle méthode dans ConversationManager qui retourne la réponse.
        # Pour l'instant, je vais adapter l'appel pour qu'il utilise la logique existante
        # et renvoie une réponse générique ou la dernière réponse de la session.

        # Pour un endpoint RESTful, il est préférable que ConversationManager.handle_incoming_message
        # retourne la réponse au lieu de l'envoyer directement.
        # Pour l'exercice, je vais supposer qu'une modification sera faite dans CM
        # ou que nous allons récupérer la dernière réponse de la session.

        # Simuler l'appel à handle_incoming_message
        # real_number n'est pas pertinent pour cet endpoint, on peut utiliser user_id
        # message_data doit être formaté comme attendu par handle_incoming_message
        message_data = {"type": "text", "text": {"body": request.message}}
        
        # Temporairement, je vais appeler la logique de CM et récupérer la dernière réponse de la session
        # Une meilleure approche serait que CM.handle_incoming_message retourne la réponse
        cm.handle_incoming_message(request.session_id, request.session_id, message_data)
        
        session = get_session(request.session_id)
        answer = session.get("last_answer", "Désolé, je n'ai pas pu générer de réponse.")
        # Les sources ne sont pas directement exposées par la logique actuelle, à implémenter si nécessaire
        sources = [] # Placeholder

        logger.info("Chat endpoint processed successfully.", extra={"session_id": request.session_id, "query": request.message, "answer_length": len(answer)})
        return ChatResponse(answer=answer, sources=sources, status="success")
    except Exception as e:
        logger.error(f"❌ Erreur lors du traitement de la requête /chat: {e}", exc_info=True, extra={"session_id": request.session_id, "query": request.message})
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Endpoint de vérification de l'état de santé de l'application.
    """
    weaviate_status = "unreachable"
    mysql_status = "unreachable"

    # Vérifier Weaviate
    try:
        if hasattr(app.state, "weaviate_client") and app.state.weaviate_client.is_connected():
            weaviate_status = "connected"
        else:
            # Tenter de se reconnecter si non connecté
            app.state.weaviate_client = get_weaviate_client()
            if app.state.weaviate_client.is_connected():
                weaviate_status = "reconnected"
    except Exception as e:
        logger.error(f"Weaviate health check failed: {e}", exc_info=True)
        weaviate_status = f"error: {e}"

    # Vérifier MySQL (si la fonction connect_db est toujours pertinente et fonctionnelle)
    try:
        from db import connect_db # Importation locale pour éviter les dépendances circulaires
        conn = connect_db()
        if conn:
            mysql_status = "connected"
            conn.close()
        else:
            mysql_status = "disconnected"
    except Exception as e:
        logger.error(f"MySQL health check failed: {e}", exc_info=True)
        mysql_status = f"error: {e}"

    logger.info("Health check performed.", extra={"weaviate_status": weaviate_status, "mysql_status": mysql_status})
    return HealthResponse(status="ok", weaviate=weaviate_status, database=mysql_status)




