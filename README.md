# WhatsApp Marwa Bot 🌸​💛​

---

## Project Structure & Module Descriptions

| File / Folder               | Description |
|----------------------------|-------------|
| `main.py`                  | Entry point for FastAPI app; handles webhook events from WhatsApp. |
| `conversation_manager.py`  | Core logic to manage session state, handle audio/text messages, detect language, query response engine, and send replies. |
| `classifier.py`            | Classifies the user’s query into a category (e.g. period, mood, help). |
| `messaging.py`             | Handles all message sending logic (text, templates, audio, stickers) using WhatsApp Cloud API. |
| `search_weaviate.py`       | Uses Weaviate vector database to search and retrieve the best-matching response. |
| `session_manager.py`       | Manages session state for each user (active, idle, preferred language, etc.). |
| `db.py`                    | Handles connection to MySQL and operations like logging queries and managing templates. |
| `requirements.txt`         | Python dependencies required for the project. |
| `Procfile`                 | Tells Heroku how to start your FastAPI server. |

---

## 🧪 Prerequisites

1. **Python 3.11+**
2. **MySQL server**
3. **ffmpeg** installed and in Heroku
4. **Google Cloud** project with:
   - Speech-to-Text API enabled
   - Service account JSON key (base64-encoded and passed via env in Heroku)
5. **Weaviate**
6. **OpenAI API key**

---

## 🔧 Setup Instructions

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd Marwa_chatbot-master
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables:**
    Create a `.env` file in the root directory of the project with the following content:
    ```dotenv
    # Weaviate Configuration
    WEAVIATE_ENDPOINT=YOUR_WEAVIATE_CLUSTER_URL
    WEAVIATE_API_KEY=YOUR_WEAVIATE_API_KEY

    # OpenAI Configuration
    OPENAI_API_KEY=YOUR_OPENAI_API_KEY
    OPENAI_EMBED_MODEL=text-embedding-3-large # or text-embedding-ada-002
    OPENAI_CHAT_MODEL=gpt-4o-mini # or gpt-3.5-turbo

    # WhatsApp Webhook Verification Token
    VERIFY_TOKEN=YOUR_WHATSAPP_VERIFY_TOKEN

    # System Token (if used for WhatsApp Cloud API media download)
    SYSTEM_TOKEN=YOUR_WHATSAPP_SYSTEM_TOKEN

    # Google Cloud for Speech-to-Text (Base64 encoded service account key)
    # GOOGLE_KEY_BASE64=YOUR_BASE64_ENCODED_GOOGLE_SERVICE_ACCOUNT_KEY
    ```
    *Replace placeholder values with your actual credentials.*

5.  **Run the application (for local development):**
    ```bash
    uvicorn app:app --host 0.0.0.0 --port 8000 --reload
    ```

6.  **Deployment (e.g., Heroku):**
    *   Push code to Heroku:
        ```bash
        git push heroku your_branch_name:main  # or use :master if main is not configured
        ```
    *   Restart the Heroku app:
        ```bash
        heroku restart -a whatsapapi
        ```
    *   View real-time logs:
        ```bash
        heroku logs --tail -a whatsapapi
        ```
    *   Set or update environment variables (for Heroku, these should be set directly in Heroku config vars, not via `.env` file):
        ```bash
        heroku config:set WEAVIATE_ENDPOINT=YOUR_WEAVIATE_CLUSTER_URL -a whatsapapi
        heroku config:set WEAVIATE_API_KEY=YOUR_WEAVIATE_API_KEY -a whatsapapi
        heroku config:set OPENAI_API_KEY=YOUR_OPENAI_API_KEY -a whatsapapi
        heroku config:set OPENAI_EMBED_MODEL=text-embedding-3-large -a whatsapapi
        heroku config:set OPENAI_CHAT_MODEL=gpt-4o-mini -a whatsapapi
        heroku config:set VERIFY_TOKEN=YOUR_WHATSAPP_VERIFY_TOKEN -a whatsapapi
        heroku config:set SYSTEM_TOKEN=YOUR_WHATSAPP_SYSTEM_TOKEN -a whatsapapi
        # heroku config:set GOOGLE_KEY_BASE64=YOUR_BASE64_ENCODED_GOOGLE_SERVICE_ACCOUNT_KEY -a whatsapapi
        ```


