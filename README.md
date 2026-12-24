# Marwa, a WhatsApp assistant for menstrual health questions

Marwa answers questions about periods, puberty and sexual health on WhatsApp, in Arabic (including Moroccan darija), French and English. It accepts text and voice messages.

> **Prototype.** Marwa gives general information and does not replace a health professional. The automated tests use simulated services. The full chain (WhatsApp, Weaviate, OpenAI, MySQL) has not been run on this version.

## How an answer is built

1. WhatsApp sends the message to a FastAPI webhook.
2. Voice messages are transcribed with Google Speech-to-Text.
3. An OpenAI model detects the language and sorts the question into a category.
4. Weaviate searches the knowledge base by keywords and meaning. If that finds nothing, a search by meaning alone is tried.
5. The best passages are ranked, and the model writes an answer from them only.
6. The answer goes back to the user, who can react to it to give feedback.

## Code

| File | Role |
|---|---|
| `app.py` | FastAPI application: `/webhook`, `/chat`, `/health` |
| `conversation_manager.py` | Conversation steps, commands, voice messages, answer writing |
| `classifier.py` | Question category |
| `search_weaviate.py` | Search and ranking of passages |
| `messaging.py` | WhatsApp messages, templates and stickers |
| `session_manager.py` | User sessions and anonymous IDs |
| `db.py` | Weaviate and MySQL access |
| `Marwa_data/` | Question and answer files, stickers, data preparation notebooks |
| `examples.md` | Sample conversations (in French) |

## Run it

You need Python 3.11, ffmpeg, a MySQL server, a Weaviate instance, and OpenAI and WhatsApp Cloud API accounts. Voice messages also need a Google Cloud key.

```bash
git clone https://github.com/ASSIAbouamir/MARWA-chatbot.git
cd MARWA-chatbot
python3.11 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # then fill in the values
uvicorn app:app --port 8000
```

## Tests

```bash
./run_tests.sh
```

## Privacy

- Phone numbers are turned into anonymous IDs with a private value, `HASH_SALT`.
- Phone numbers and message contents are not written to the application logs.
- Questions and answers are stored in MySQL with the anonymous ID. Anyone running the bot must tell users and protect that database.

## Limits

- The script that creates the MySQL tables is not in this repository. The code expects `sessions`, `freq_questions_log`, `feedback` and `user_templates`.
- The English data file is empty, so English questions have no knowledge base yet.
- Stickers are sent from local paths, while WhatsApp expects a public link or an uploaded file.
- `/chat` has no authentication, and the API accepts calls from any website.
