# 🔧 Complete Setup Guide

Step-by-step instructions to get your hotel concierge bot running.

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Getting API Keys](#getting-api-keys)
3. [Project Setup](#project-setup)
4. [Database Configuration](#database-configuration)
5. [Document Upload](#document-upload)
6. [Running the Bot](#running-the-bot)
7. [Testing](#testing)
8. [Troubleshooting](#troubleshooting)
9. [Verification Checklist](#verification-checklist)

---

## 📦 Prerequisites

### System Requirements

- **Python 3.9+** (check: `python3 --version`)
- **pip** (package manager)
- **Terminal/Command line** access
- **Text editor** for .env file

### Required Services

You'll need accounts for 5 services (all have free tiers):

| Service    | Purpose       | Account Type           | Sign Up Link                                       |
| ---------- | ------------- | ---------------------- | -------------------------------------------------- |
| OpenAI     | Embeddings    | Free trial + pay-as-go | [platform.openai.com](https://platform.openai.com) |
| OpenRouter | LLM responses | Free tier              | [openrouter.ai](https://openrouter.ai)             |
| Telegram   | Bot interface | Free                   | Telegram app                                       |
| Pinecone   | Vector DB     | Free tier              | [pinecone.io](https://pinecone.io)                 |
| Supabase   | PostgreSQL DB | Free tier              | [supabase.com](https://supabase.com)               |

---

## 🔑 Getting API Keys

### 1. OpenAI API Key (For Embeddings)

**What it's for:** Converting text to vector embeddings (semantic search)

**Cost:** ~$0.002/month (essentially free)

**Steps:**

1. Go to https://platform.openai.com
2. Sign up or log in
3. Navigate to https://platform.openai.com/api-keys
4. Click **"Create new secret key"**
5. Name it: `Hotel Bot Embeddings`
6. **Copy the key** (starts with `sk-proj-`)
7. ⚠️ Save it immediately - you can't see it again!

**Example key format:**

```
sk-proj-abc123def456ghi789jklmno
```

---

### 2. OpenRouter API Key (For LLM)

**What it's for:** Generating AI responses to user questions

**Cost:** $0 (using free models)

**Steps:**

1. Go to https://openrouter.ai
2. Click **"Sign in"** → Sign in with Google (or email)
3. Navigate to https://openrouter.ai/keys
4. Click **"Create Key"**
5. Name it: `Hotel Bot LLM`
6. **Copy the key** (starts with `sk-or-v1-`)

**Example key format:**

```
sk-or-v1-abc123def456ghi789jklmno
```

**Free models available:**

- `google/gemini-2.5-flash-lite-preview-09-2025` ✅ (recommended - fast and high quality)
- `mistralai/mistral-7b-instruct:free` ✅
- `google/gemma-7b-it:free` ✅
- `deepseek/deepseek-chat-v3.1:free` (good quality but slower)

---

### 3. Telegram Bot Token

**What it's for:** Connecting your code to Telegram

**Cost:** Free forever

**Steps:**

1. Open Telegram (mobile or desktop)
2. Search for: **@BotFather**
3. Send: `/newbot`
4. Choose bot name: `My Hotel Concierge` (display name)
5. Choose username: `myhotel_bot` (must end with `_bot`)
6. **Copy the token** (format: `1234567890:ABCdef...`)

**Example token format:**

```
1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
```

---

### 4. Pinecone API Key

**What it's for:** Storing document embeddings for fast search

**Cost:** Free (1 index, 100k vectors)

**Steps:**

**A. Create Account**

1. Go to https://www.pinecone.io
2. Sign up (free tier)
3. Create a new project

**B. Create Index**

1. Go to **"Indexes"** in left sidebar
2. Click **"Create Index"**
3. Configure:
   - **Name:** `hotel-rag-index`
   - **Dimensions:** `384` ⚠️ MUST BE 384!
   - **Metric:** `cosine`
   - **Cloud:** AWS
   - **Region:** `us-east-1`
4. Click **"Create Index"**

**C. Get API Key**

1. Go to **"API Keys"** in left sidebar
2. **Copy your API key**

**Example key format:**

```
12345678-abcd-1234-efgh-567890abcdef
```

⚠️ **Critical:** Index MUST have 384 dimensions to match the embedding model!

---

### 5. Supabase Keys

**What it's for:** Storing conversations, messages, hotel data

**Cost:** Free (500MB database, unlimited API requests)

**Steps:**

**A. Create Project**

1. Go to https://supabase.com
2. Sign up (free tier)
3. Click **"New Project"**
4. Fill in:
   - **Name:** `hotel-concierge`
   - **Database Password:** (create strong password, save it!)
   - **Region:** Choose closest to you
5. Click **"Create Project"**
6. Wait ~2 minutes for initialization

**B. Get API Keys**

1. Go to **Settings** → **API** (in sidebar)
2. You'll see three values:
   - **Project URL** - Copy this
   - **anon public** key - Copy this (starts with `eyJh...`)
   - **service_role** key - Copy this (starts with `eyJh...`)

**Example format:**

```
URL:         https://abcdefghijklmno.supabase.co
anon key:    eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
service key: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## 🛠️ Project Setup

### Step 1: Install Python Dependencies

```bash
# Navigate to project
cd /Users/rkr/Desktop/SUPA/backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate  # Windows

# You should see (venv) in your prompt

# Install dependencies
pip install -r requirements.txt
```

**Expected output:**

```
Successfully installed fastapi-0.109.0 uvicorn-0.27.0 ...
```

---

### Step 2: Create .env File

```bash
# Create .env file
cd /Users/rkr/Desktop/SUPA/backend
touch .env

# Open in text editor
nano .env
# OR use VS Code, TextEdit, Notepad, etc.
```

**Add this content:**

```bash
# ═══════════════════════════════════════════════════════════
# OPENAI - For Embeddings (text → vectors)
# ═══════════════════════════════════════════════════════════
OPENAI_API_KEY=sk-proj-your-key-here

# ═══════════════════════════════════════════════════════════
# OPENROUTER - For LLM Text Generation
# ═══════════════════════════════════════════════════════════
OPENROUTER_API_KEY=sk-or-v1-your-key-here
OPENROUTER_MODEL=google/gemini-2.5-flash-lite-preview-09-2025

# ═══════════════════════════════════════════════════════════
# TELEGRAM
# ═══════════════════════════════════════════════════════════
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrs

# ═══════════════════════════════════════════════════════════
# PINECONE (Index must have 384 dimensions!)
# ═══════════════════════════════════════════════════════════
PINECONE_API_KEY=your-uuid-key-here
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=hotel-rag-index

# ═══════════════════════════════════════════════════════════
# SUPABASE
# ═══════════════════════════════════════════════════════════
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJhbGc...your-anon-key...
SUPABASE_SERVICE_KEY=eyJhbGc...your-service-key...

# ═══════════════════════════════════════════════════════════
# OPTIONAL (Have defaults in config.py)
# ═══════════════════════════════════════════════════════════
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=384
```

**Replace all placeholder values with your actual API keys!**

Save and close the file.

---

### Step 3: Test Configuration

```bash
# Test that config loads
python -c "from app.config import settings; print('✅ Config loaded successfully')"
```

**Expected output:**

```
✅ Config loaded successfully
```

**If you get errors:**

- Check .env file exists in `backend/` directory
- Verify all required keys are present
- Check for typos in key names
- Make sure no extra spaces around `=`

---

## 🗄️ Database Configuration

### Step 1: Create Database Tables

1. Go to your Supabase project
2. Click **SQL Editor** in left sidebar
3. Click **"New query"**
4. Copy and paste this SQL:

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

5. Click **"Run"**
6. Should see: `Success. No rows returned`

---

### Step 2: Create Your Hotel Record

In Supabase SQL Editor, run:

```sql
INSERT INTO hotels (name, location, contact_info)
VALUES (
    'Grand Plaza Hotel',  -- Your hotel name
    'Cairo, Egypt',       -- Your location
    '+20 123 456 789'     -- Your contact
)
RETURNING id;
```

**Copy the returned UUID!** Example: `a1b2c3d4-5678-90ab-cdef-1234567890ab`

---

### Step 3: Update Hotel ID in Code

Open `backend/app/adapters/telegram_bot.py`

Find line ~156 and replace with your hotel UUID:

```python
DEFAULT_HOTEL_ID = "a1b2c3d4-5678-90ab-cdef-1234567890ab"  # ← Your UUID here
```

Open `backend/upload_docs.py`

Find line ~115 and replace with your hotel UUID:

```python
HOTEL_ID = "a1b2c3d4-5678-90ab-cdef-1234567890ab"  # ← Your UUID here
```

Save both files.

---

## 📄 Document Upload

### Step 1: Prepare Documents

Place your hotel documents in: `data/hotel_docs/`

**Supported formats:**

- PDF (`.pdf`)
- Word (`.docx`)
- Text (`.txt`)

**Example:**

```
data/hotel_docs/
├── hotel_faq.pdf
├── house_rules.pdf
├── amenities.pdf
├── policies.pdf
└── directions.txt
```

---

### Step 2: Configure Upload Script

Open `backend/upload_docs.py`

Update the document list in the `main()` function:

```python
async def main():
    HOTEL_ID = "your-hotel-uuid-here"  # Already updated in Step 3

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

    await upload_document(
        "../data/hotel_docs/amenities.pdf",
        HOTEL_ID,
        DocumentType.AMENITIES
    )

    # Add more documents as needed
```

---

### Step 3: Run Upload

```bash
cd /Users/rkr/Desktop/SUPA/backend
source venv/bin/activate
python upload_docs.py
```

**Expected output:**

```
🚀 Starting document upload...
──────────────────────────────────────────────────
📄 Processing: ../data/hotel_docs/hotel_faq.pdf
✅ Uploaded: hotel_faq.pdf (15 chunks)
📄 Processing: ../data/hotel_docs/house_rules.pdf
✅ Uploaded: house_rules.pdf (8 chunks)
📄 Processing: ../data/hotel_docs/amenities.pdf
✅ Uploaded: amenities.pdf (12 chunks)
──────────────────────────────────────────────────
✨ All documents uploaded successfully!
```

**This process:**

1. Extracts text from PDFs/DOCX/TXT
2. Splits into ~500 character chunks
3. Converts chunks to embeddings (OpenAI)
4. Uploads embeddings to Pinecone
5. Records metadata in Supabase

**Time:** 2-5 seconds per document

---

### Step 4: Verify Upload

**Check Pinecone:**

1. Go to Pinecone dashboard
2. Click on `hotel-rag-index`
3. Should see vector count > 0

**Check Supabase:**

```sql
SELECT * FROM documents;
```

Should see your uploaded documents.

---

## ▶️ Running the Bot

### Start the Bot

```bash
cd /Users/rkr/Desktop/SUPA/backend
source venv/bin/activate
python -m app.adapters.telegram_bot
```

**Expected output:**

```
🤖 Starting Hotel Concierge Bot...
📱 Bot will be active on Telegram
⏸️  Press Ctrl+C to stop
──────────────────────────────────────────────────
INFO - Telegram bot initialized
INFO - Telegram handlers registered
INFO - Starting Telegram bot in polling mode...
```

**Keep this terminal window open!** The bot is now running.

---

## 🧪 Testing

### Test 1: Start Conversation

1. Open Telegram
2. Search for your bot (the name you gave @BotFather)
3. Send: `/start`

**Expected response:**

```
Hello! I'm your hotel concierge assistant. How can I help you today?

You can ask me about:
• Hotel amenities and facilities
• Check-in and check-out times
• House rules and policies
• Directions and location
• Nearby attractions

Just send me a message in any language!
```

---

### Test 2: Ask Questions

Try these questions:

**English:**

```
User: What time is check-in?
Bot: Check-in is at 3:00 PM...

📚 Sources:
1. policies.pdf (policies)
```

**Arabic:**

```
User: ما هي مواعيد الإفطار؟
Bot: الإفطار يُقدم من الساعة 7:00 صباحاً...

📚 Sources:
1. amenities.pdf (amenities)
```

**Spanish:**

```
User: ¿Qué servicios tienen?
Bot: Tenemos piscina, gimnasio, spa...

📚 Sources:
1. amenities.pdf (amenities)
```

---

### Test 3: Verify Citations

Every response should include sources:

```
📚 Sources:
1. filename.pdf (document_type)
```

If no sources → bot says "I don't have information about that"

---

### Test 4: Check Off-Topic Handling

```
User: How do I bake a cake?
Bot: I'm a hotel concierge assistant and can only help with hotel-related questions...
```

✅ **Bot correctly rejects off-topic queries**

---

## 🐛 Troubleshooting

### Error: "Could not find .env file"

**Solution:**

- Make sure `.env` file exists in `backend/` directory
- Check file name (exactly `.env`, not `.env.txt`)
- On Mac: Use `ls -la` to see hidden files

---

### Error: "Invalid token" (Telegram)

**Solution:**

- Verify `TELEGRAM_BOT_TOKEN` in `.env` is correct
- No extra spaces or quotes around the token
- Get new token from @BotFather if needed

---

### Error: "Connection refused" (Supabase)

**Solution:**

- Check `SUPABASE_URL` starts with `https://`
- Verify `SUPABASE_KEY` and `SUPABASE_SERVICE_KEY` are different keys
- Make sure Supabase project is not paused (free tier pauses after 1 week inactivity)
- Check you ran the SQL to create tables

---

### Error: "Index not found" (Pinecone)

**Solution:**

- Go to Pinecone dashboard
- Verify index exists: `hotel-rag-index`
- Check dimensions = **384** (not 1024!)
- Check metric = `cosine`
- Verify `PINECONE_INDEX_NAME` in `.env` matches

---

### Error: "Dimension mismatch" (Pinecone)

**Solution:**

```
Your Pinecone index has wrong dimensions!

1. Go to Pinecone dashboard
2. Delete index: hotel-rag-index
3. Create new index:
   - Name: hotel-rag-index
   - Dimensions: 384 ← MUST BE 384!
   - Metric: cosine
4. Re-run: python upload_docs.py
```

---

### Bot doesn't respond to questions

**Possible causes:**

**A. No documents uploaded**

```bash
# Check if documents exist
python -c "
from app.services.supabase_service import supabase_service
import asyncio
docs = asyncio.run(supabase_service.get_documents_by_hotel('your-hotel-id'))
print(f'Documents: {len(docs)}')
"

# If 0, run:
python upload_docs.py
```

**B. Wrong hotel ID**

- Check `DEFAULT_HOTEL_ID` in `telegram_bot.py` matches database
- Run in Supabase: `SELECT id FROM hotels;`
- Copy the UUID and update code

**C. Pinecone has no vectors**

- Check Pinecone dashboard
- Should see vector count > 0
- If 0, re-run `python upload_docs.py`

---

### Bot gives wrong answers

**Possible causes:**

**A. Documents don't contain the info**

- Add more comprehensive documents
- Upload FAQs that cover common questions

**B. Chunks too small**

- Edit `config.py`:
  ```python
  chunk_size: int = 1000  # Increase from 500
  ```
- Re-upload documents

**C. Not retrieving enough context**

- Edit `config.py`:
  ```python
  top_k_results: int = 10  # Increase from 5
  ```

---

### Rate limiting errors

```
User getting: "You're sending messages too quickly"
```

**Solution:**

- Edit `backend/app/core/guardrails.py`:
  ```python
  self.max_requests_per_minute = 20  # Increase from 10
  ```

---

### Bot is slow

**Expected response time:** 2-3 seconds

**If slower:**

- Check internet connection
- Verify Pinecone region matches (us-east-1)
- Check API limits on OpenAI/OpenRouter
- Try different OpenRouter model

---

## ✅ Verification Checklist

### API Keys

- [ ] ✅ `OPENAI_API_KEY` starts with `sk-proj-`
- [ ] ✅ `OPENROUTER_API_KEY` starts with `sk-or-v1-`
- [ ] ✅ `TELEGRAM_BOT_TOKEN` contains `:`
- [ ] ✅ `PINECONE_API_KEY` is UUID format
- [ ] ✅ `SUPABASE_URL` starts with `https://`
- [ ] ✅ `SUPABASE_KEY` starts with `eyJh`
- [ ] ✅ `SUPABASE_SERVICE_KEY` starts with `eyJh` (different from anon key)

### Pinecone Configuration

- [ ] ✅ Index name: `hotel-rag-index`
- [ ] ✅ Dimensions: **384** (critical!)
- [ ] ✅ Metric: `cosine`
- [ ] ✅ Region: `us-east-1`

### Supabase Configuration

- [ ] ✅ Tables created (run SQL script)
- [ ] ✅ Hotel record created
- [ ] ✅ Hotel UUID copied
- [ ] ✅ UUID updated in `telegram_bot.py`
- [ ] ✅ UUID updated in `upload_docs.py`

### Documents

- [ ] ✅ Documents in `data/hotel_docs/`
- [ ] ✅ Upload script configured
- [ ] ✅ `python upload_docs.py` completed successfully
- [ ] ✅ Vectors visible in Pinecone dashboard
- [ ] ✅ Document records visible in Supabase

### Bot Testing

- [ ] ✅ Bot starts without errors
- [ ] ✅ `/start` command works
- [ ] ✅ Bot responds to questions
- [ ] ✅ Citations show up
- [ ] ✅ Multi-language works
- [ ] ✅ Off-topic rejection works

---

## 🎯 System Architecture Verification

Your system is correctly configured if:

```
✅ config.py has openai_api_key AND openrouter_api_key (both!)
✅ config.py has embedding_dimensions = 384
✅ embeddings.py uses OpenAI API (not OpenRouter)
✅ rag.py uses OpenRouter API (not OpenAI)
✅ Pinecone index has 384 dimensions
✅ All .env keys are filled in
✅ Supabase tables created
✅ Documents uploaded successfully
✅ Bot responds to test questions
```

---

## 🚀 You're Ready!

If all checks pass:

✅ **Bot is fully configured**  
✅ **Documents are uploaded**  
✅ **Database is set up**  
✅ **Ready for production use**

---

## 📞 Next Steps

1. **Run the bot:** `python -m app.adapters.telegram_bot`
2. **Test thoroughly** with various questions
3. **Monitor conversations** in Supabase dashboard
4. **Review TECHNICAL_OVERVIEW.md** to understand the code
5. **Plan Phase 2** features (booking integration, etc.)

---

## 💡 Pro Tips

### Keep Bot Running 24/7

**Development (your computer):**

```bash
# Run in background
nohup python -m app.adapters.telegram_bot > bot.log 2>&1 &
```

**Production (deploy to cloud):**

- Railway.app
- Render.com
- DigitalOcean
- AWS EC2

See TECHNICAL_OVERVIEW.md for deployment details.

### Monitor Usage

**Check API costs:**

- OpenAI: platform.openai.com/usage
- OpenRouter: openrouter.ai/activity

**Check database:**

- Supabase: Dashboard → Database → Tables

**Check vectors:**

- Pinecone: Dashboard → Indexes → Stats

### Backup Strategy

**Database backup:**

```sql
-- In Supabase SQL Editor
-- Export tables regularly
```

**Documents backup:**

- Keep original PDFs safe
- Can re-upload anytime with `upload_docs.py`

---

**Setup complete! Your AI hotel concierge is ready to assist guests** 🎉
