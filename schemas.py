
from pydantic import BaseModel, Field
from typing import Optional

class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Identifiant unique de la session utilisateur.")
    message: str = Field(..., description="Le message de l'utilisateur.")

class ChatResponse(BaseModel):
    answer: str = Field(..., description="La réponse générée par le chatbot.")
    sources: Optional[list[str]] = Field(None, description="Liste des sources utilisées pour générer la réponse.")
    status: str = Field("success", description="Statut de la réponse (success/error).")
    error_message: Optional[str] = Field(None, description="Message d'erreur en cas d'échec.")

class HealthResponse(BaseModel):
    status: str = Field(..., description="Statut général de l'application.")
    weaviate: str = Field(..., description="Statut de la connexion Weaviate.")
    database: str = Field(..., description="Statut de la connexion à la base de données MySQL.")



