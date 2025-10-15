# 🏨 AI Hotel Concierge - Phase 1: RAG-Powered Telegram Bot

An intelligent hotel concierge bot that answers guest questions using Retrieval-Augmented Generation (RAG). The bot searches through your hotel documents and provides accurate, cited answers in multiple languages via Telegram.

---

## 📋 Table of Contents

1. [What This Project Does](#what-this-project-does)
2. [Prerequisites](#prerequisites)
3. [Project Architecture](#project-architecture)
4. [Setup Instructions](#setup-instructions)
5. [Running the Bot](#running-the-bot)
6. [Uploading Hotel Documents](#uploading-hotel-documents)
7. [Testing the Bot](#testing-the-bot)
8. [Troubleshooting](#troubleshooting)
9. [Project Structure](#project-structure)

---

## 🎯 What This Project Does

This bot allows hotel guests to ask questions via Telegram and receive accurate answers based on your hotel's documents (FAQs, house rules, amenities info, etc.).

**Example Conversation:**

```
Guest: "What time is check-in?"
Bot: "Check-in is at 3:00 PM. Early check-in may be available upon request.

📚 Sources:
1. hotel_policies.pdf (policies)"

Guest: "ما هي مواعيد الإفطار؟" (Arabic)
Bot: "الإفطار يُقدم من الساعة 7:00 صباحاً حتى 10:00 صباحاً في المطعم الرئيسي.

📚 Sources:
1. amenities.pdf (amenities)"
```

**Key Features:**

- ✅ Multi-language support (auto-detects user's language)
- ✅ Citation tracking (shows which documents were used)
- ✅ Hallucination prevention (only answers from your documents)
- ✅ Rate limiting (prevents spam)
- ✅ Conversation history (tracks what guests ask)

---

## 📦 Prerequisites

Before you start, you need accounts and API keys from these services:

### 1. **Telegram Bot Token**

- Open Telegram and search for `@BotFather`
- Send `/newbot` and follow the instructions
- Copy the bot token (looks like: `1234567890:ABCdefGHIjklMNOpqrs`)
- **Cost:** Free ✅

### 2. **OpenRouter API Key**

- Go to https://openrouter.ai
- Sign up for a free account
- Get your API key from the dashboard
- **Cost:** Free tier available (some models are free) ✅

### 3. **Pinecone API Key**

- Go to https://pinecone.io
- Create a free account
- Create a new index with these settings:
  - **Name:** `hotel-rag-index`
  - **Dimensions:** `1024`
  - **Metric:** `cosine`
  - **Cloud:** AWS
  - **Region:** `us-east-1`
- Copy your API key from the dashboard
- **Cost:** Free tier (1 index, 100k vectors) ✅

### 4. **Supabase Database**

- Go to https://supabase.com
- Create a new project (choose a region close to you)
- Wait for the database to initialize (~2 minutes)
- Go to **Settings → API** and copy:
  - `Project URL` (looks like: `https://xxxxx.supabase.co`)
  - `anon` public key (starts with `eyJh...`)
  - `service_role` key (starts with `eyJh...`)
- **Cost:** Free tier (500 MB database) ✅

---

## 🏗️ Project Architecture

```
User (Telegram) ←→ Your Bot ←→ Services
                      │
                      ├─→ Pinecone (vector search)
                      ├─→ OpenRouter (AI responses)
                      └─→ Supabase (data storage)
```

**How it works:**

1. User sends a question via Telegram
2. Bot converts question to vector embedding
3. Searches Pinecone for relevant document chunks
4. Sends chunks + question to AI (OpenRouter)
5. AI generates answer based only on provided chunks
6. Bot sends answer back to user with citations
7. Conversation is logged in Supabase

---

## 🚀 Setup Instructions

### Step 1: Clone or Download This Project

```bash
cd /Users/rkr/Desktop/SUPA
```

You should see this structure:

```
SUPA/
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── .env (you'll create this)
└── data/
    └── hotel_docs/ (put your PDFs here)
```

---

### Step 2: Create Python Virtual Environment

```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Mac/Linux
# OR
venv\Scripts\activate  # On Windows
```

You should see `(venv)` in your terminal prompt.

---

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will take a few minutes. It installs all the libraries needed.

---

### Step 4: Create `.env` File

Create a file called `.env` in the `backend/` folder:

```bash
cd /Users/rkr/Desktop/SUPA/backend
touch .env
```

Open it and add your API keys:

```bash
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here

# OpenRouter
OPENROUTER_API_KEY=your_openrouter_key_here
OPENROUTER_MODEL=deepseek/deepseek-chat-v3.1:free

# Pinecone
PINECONE_API_KEY=your_pinecone_key_here
PINECONE_ENVIRONMENT=us-east-1

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key_here
SUPABASE_SERVICE_KEY=your_supabase_service_key_here

# Embedding Model Settings
EMBEDDING_MODEL=llama-text-embed-v2
EMBEDDING_DIMENSIONS=1024
```

**Replace all the placeholder values with your actual keys!**

---

### Step 5: Set Up Supabase Database

Go to your Supabase project → **SQL Editor** → Create a new query

Copy and paste this SQL code (from `backend/app/models/database.py` lines 112-158):

```sql
-- Hotels table
CREATE TABLE IF NOT EXISTS hotels (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    contact_info TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    document_type TEXT NOT NULL,
    pinecone_namespace TEXT NOT NULL,
    chunk_count INTEGER DEFAULT 0,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Chat sessions table
CREATE TABLE IF NOT EXISTS chat_sessions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    platform TEXT NOT NULL,
    language TEXT DEFAULT 'en',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Messages table
CREATE TABLE IF NOT EXISTS messages (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_documents_hotel_id ON documents(hotel_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_hotel_id ON chat_sessions(hotel_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id);
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
```

Click **Run** to create all the tables.

---

### Step 6: Create Your Hotel in the Database

In Supabase SQL Editor, run this to create your hotel:

```sql
INSERT INTO hotels (name, location, contact_info)
VALUES (
    'Grand Plaza Hotel',  -- Your hotel name
    'Cairo, Egypt',       -- Your hotel location
    '+20 123 456 789'     -- Your contact info
)
RETURNING id;
```

**Copy the `id` that is returned!** It looks like: `a1b2c3d4-5678-90ab-cdef-1234567890ab`

---

### Step 7: Update Hotel ID in Code

Open `backend/app/adapters/telegram_bot.py`

Find line 16 and replace `"default_hotel_id"` with your actual hotel ID:

```python
DEFAULT_HOTEL_ID = "a1b2c3d4-5678-90ab-cdef-1234567890ab"  # ← Your hotel ID here
```

---

## 📄 Uploading Hotel Documents

### Step 1: Prepare Your Documents

Put your hotel documents in `data/hotel_docs/`:

```bash
data/hotel_docs/
├── hotel_faq.pdf
├── house_rules.pdf
├── amenities.pdf
└── directions.txt
```

**Supported formats:** PDF, DOCX, TXT

---

### Step 2: Create Upload Script

Create a file called `upload_docs.py` in the `backend/` folder:

```python
# Script to upload hotel documents to the RAG system
import asyncio
from app.services.document_processor import document_processor
from app.models.database import DocumentType

async def upload_document(file_path, hotel_id, doc_type):
    """Upload a single document"""
    result = await document_processor.process_and_store_document(
        file_path=file_path,
        hotel_id=hotel_id,
        document_type=doc_type
    )
    print(f"Uploaded: {result}")

async def main():
    # Replace with your hotel ID from Step 6
    HOTEL_ID = "your-hotel-id-here"

    # Upload your documents
    await upload_document(
        "../data/hotel_docs/hotel_faq.pdf",
        HOTEL_ID,
        DocumentType.FAQ
    )

    await upload_document(
        "../data/hotel_docs/house_rules.pdf",
        HOTEL_ID,
        DocumentType.HOUSE_RULES
    )

    print("All documents uploaded successfully!")

if __name__ == "__main__":
    asyncio.run(main())
```

---

### Step 3: Run the Upload Script

```bash
cd backend
source venv/bin/activate  # Make sure venv is active
python upload_docs.py
```

You should see output like:

```
Uploaded: {'success': True, 'filename': 'hotel_faq.pdf', 'chunks': 15, ...}
Uploaded: {'success': True, 'filename': 'house_rules.pdf', 'chunks': 8, ...}
All documents uploaded successfully!
```

---

## ▶️ Running the Bot

### Step 1: Start the Bot

```bash
cd backend
source venv/bin/activate
python -m app.adapters.telegram_bot
```

You should see:

```
INFO - Telegram bot initialized
INFO - Telegram handlers registered
INFO - Starting Telegram bot in polling mode...
```

**Keep this terminal window open!** The bot is now running.

---

### Step 2: Test on Telegram

1. Open Telegram on your phone or computer
2. Search for your bot (the name you gave it in BotFather)
3. Send `/start`
4. Try asking questions like:
   - "What time is check-in?"
   - "Tell me about breakfast"
   - "What are the house rules?"

---

## 🧪 Testing the Bot

### Test Multi-Language Support

Try sending messages in different languages:

```
English: "What amenities do you have?"
Arabic: "ما هي المرافق المتوفرة؟"
Spanish: "¿Qué servicios tienen?"
French: "Quels sont les équipements disponibles?"
```

The bot should auto-detect the language and respond accordingly!

---

### Test Citation Tracking

Ask a question and check if the bot shows sources at the bottom:

```
User: "What's your cancellation policy?"
Bot: "Our cancellation policy allows free cancellation up to 48 hours before check-in. Cancellations within 48 hours will incur a one-night charge.

📚 Sources:
1. policies.pdf (policies)"
```

---

### Test Off-Topic Filtering

Try asking something unrelated:

```
User: "How do I bake a cake?"
Bot: "I'm a hotel concierge assistant and can only help with hotel-related questions..."
```

---

## 🐛 Troubleshooting

### Error: "Could not find .env file"

**Solution:** Make sure you created the `.env` file in the `backend/` folder with all your API keys.

---

### Error: "Invalid token" (Telegram)

**Solution:** Check that your `TELEGRAM_BOT_TOKEN` in `.env` is correct. Get a new token from @BotFather if needed.

---

### Error: "Connection refused" (Supabase)

**Solution:**

1. Check that your `SUPABASE_URL` and keys are correct
2. Make sure your Supabase project is running (not paused)
3. Check that you ran the SQL to create tables

---

### Error: "Index not found" (Pinecone)

**Solution:**

1. Go to Pinecone dashboard
2. Make sure you created an index called `hotel-rag-index`
3. Check that dimensions = 1024 and metric = cosine

---

### Bot doesn't respond to questions

**Solution:**

1. Check that you uploaded documents (Step: Uploading Hotel Documents)
2. Make sure the upload script completed successfully
3. Check Pinecone dashboard to see if vectors were stored

---

### Bot gives irrelevant answers

**Solution:**

1. Your documents might not contain the information
2. Try uploading more comprehensive documents
3. Check that document chunks uploaded correctly

---

## 📁 Project Structure

```
SUPA/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   │   └── telegram_bot.py       # Telegram bot interface
│   │   ├── core/
│   │   │   ├── embeddings.py         # Text to vector conversion
│   │   │   ├── guardrails.py         # Safety & validation
│   │   │   └── rag.py                # Main RAG engine
│   │   ├── models/
│   │   │   └── database.py           # Database schemas
│   │   ├── services/
│   │   │   ├── chat_service.py       # Conversation management
│   │   │   ├── document_processor.py # Document upload handler
│   │   │   ├── pinecone_service.py   # Vector database ops
│   │   │   └── supabase_service.py   # Database operations
│   │   ├── utils/
│   │   │   ├── citations.py          # Source formatting
│   │   │   └── language_detector.py  # Multi-language support
│   │   ├── config.py                 # Configuration management
│   │   └── main.py                   # FastAPI app (optional)
│   ├── .env                          # Your API keys (create this)
│   ├── requirements.txt              # Python dependencies
│   └── upload_docs.py                # Document upload script
├── data/
│   └── hotel_docs/                   # Put your PDFs here
└── README.md                         # This file
```

---

## 🎓 Understanding the Code

Each Python file has extensive comments explaining:

- **File purpose** (at the top)
- **Function purpose** (before each function)
- **Line-by-line explanations** (inline comments)

Start reading from these files in order:

1. `config.py` - Configuration management
2. `models/database.py` - Database structure
3. `core/embeddings.py` - How text becomes vectors
4. `services/pinecone_service.py` - Vector storage
5. `core/rag.py` - The main AI logic
6. `adapters/telegram_bot.py` - Telegram interface

---

## 🚀 Next Steps

Once your bot is working:

### Phase 2: Add Booking System

- Integrate booking links
- Add pricing information
- Implement upsell features

### Phase 3: Deploy to Production

- Deploy to Railway/Render for 24/7 operation
- Add WhatsApp Business integration
- Build admin dashboard

---

## 📞 Support

If you encounter issues:

1. Check the **Troubleshooting** section above
2. Review the inline comments in the code
3. Verify all API keys are correct in `.env`
4. Make sure all setup steps were completed

---

## 📝 License

This project is for educational and commercial use.

---

**Built with ❤️ for low-budget hotels**
