# 🔑 API Keys Setup Guide

Complete guide to getting all API keys needed for the hotel concierge bot.

---

## 📋 Overview - What You Need

Your bot uses **5 services** that require API keys:

| Service        | Purpose        | Cost       | Priority    |
| -------------- | -------------- | ---------- | ----------- |
| **OpenAI**     | Embeddings     | ~$0.002/mo | ⚠️ Required |
| **OpenRouter** | LLM responses  | Free tier  | ⚠️ Required |
| **Telegram**   | Bot interface  | Free       | ⚠️ Required |
| **Pinecone**   | Vector storage | Free tier  | ⚠️ Required |
| **Supabase**   | Database       | Free tier  | ⚠️ Required |

---

## 🎯 Important: Two AI Services

**Why two AI services?**

```
┌──────────────────────────────────────────┐
│ OPENAI (platform.openai.com)             │
│ ├─ For: EMBEDDINGS only                 │
│ ├─ Model: text-embedding-3-small        │
│ ├─ Cost: $0.00002 per 1k tokens         │
│ └─ Why: OpenRouter doesn't have         │
│         embeddings endpoint              │
└──────────────────────────────────────────┘

┌──────────────────────────────────────────┐
│ OPENROUTER (openrouter.ai)               │
│ ├─ For: LLM TEXT GENERATION only        │
│ ├─ Model: deepseek-chat (free!)         │
│ ├─ Cost: Free models available           │
│ └─ Why: Free LLMs, cheaper than OpenAI   │
└──────────────────────────────────────────┘
```

**You need BOTH API keys!**

- OPENAI_API_KEY → For embeddings
- OPENROUTER_API_KEY → For text generation

---

## 1️⃣ OpenAI API Key (For Embeddings)

### **What It's Used For:**

- Converting text to vector embeddings
- Enables semantic search
- Used when uploading documents and processing queries

### **How to Get It:**

1. Go to https://platform.openai.com
2. Click "Sign up" (or "Log in" if you have account)
3. Verify your email
4. Go to https://platform.openai.com/api-keys
5. Click "Create new secret key"
6. Give it a name: "Hotel Bot Embeddings"
7. **Copy the key** (starts with `sk-proj-...`)
8. ⚠️ **Save it immediately** - you can't see it again!

### **Cost:**

```
text-embedding-3-small pricing:
- $0.00002 per 1,000 tokens

Your usage (typical small hotel):
- Upload 5 docs (~5,000 chunks): $0.02 ONE TIME
- 1,000 user queries/month: $0.002/month

Total: ~$0.002/month (negligible!)
```

### **Add to .env:**

```bash
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxx
```

---

## 2️⃣ OpenRouter API Key (For LLM)

### **What It's Used For:**

- Generating AI responses to user questions
- The "brain" that reads context and writes answers
- Used for every user message

### **How to Get It:**

1. Go to https://openrouter.ai
2. Click "Sign in" → "Sign in with Google" (or email)
3. Go to https://openrouter.ai/keys
4. Click "Create Key"
5. Give it a name: "Hotel Bot LLM"
6. **Copy the key** (starts with `sk-or-v1-...`)

### **Free Models Available:**

- `deepseek/deepseek-chat-v3.1:free` ✅ (recommended)
- `mistralai/mistral-7b-instruct:free` ✅
- `google/gemma-7b-it:free` ✅
- Many others!

### **Cost:**

```
Using free models: $0/month ✅

If you want better quality (optional):
- GPT-3.5-turbo: ~$0.50/month
- GPT-4: ~$5/month
```

### **Add to .env:**

```bash
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxx
OPENROUTER_MODEL=deepseek/deepseek-chat-v3.1:free
```

---

## 3️⃣ Telegram Bot Token

### **What It's Used For:**

- Connecting your code to Telegram
- Receiving messages from users
- Sending responses back

### **How to Get It:**

1. Open Telegram (phone or desktop)
2. Search for: `@BotFather`
3. Send: `/newbot`
4. Follow instructions:
   - Choose bot name: "Grand Plaza Concierge" (display name)
   - Choose username: "grandplaza_bot" (must end with \_bot)
5. **Copy the token** (looks like: `1234567890:ABCdefGHIjklMNOpqrs`)

### **Cost:**

```
Free! ✅
```

### **Add to .env:**

```bash
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrs
```

---

## 4️⃣ Pinecone API Key

### **What It's Used For:**

- Storing document embeddings
- Searching for relevant content
- Vector similarity search

### **How to Get It:**

1. Go to https://www.pinecone.io
2. Sign up (free tier available)
3. Create a new project
4. Go to "API Keys" in left sidebar
5. **Copy your API key**

### **Create Index:**

After getting API key, create an index:

1. Go to "Indexes" in Pinecone dashboard
2. Click "Create Index"
3. Settings:
   - **Name:** `hotel-rag-index`
   - **Dimensions:** `384` ⚠️ MUST BE 384!
   - **Metric:** `cosine`
   - **Cloud:** AWS
   - **Region:** `us-east-1`
4. Click "Create Index"

### **Cost:**

```
Free tier:
- 1 index ✅
- 100k vectors ✅
- 2GB storage ✅

Enough for ~300 small hotels!
```

### **Add to .env:**

```bash
PINECONE_API_KEY=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=hotel-rag-index
```

---

## 5️⃣ Supabase API Keys

### **What It's Used For:**

- Storing hotel information
- Storing chat sessions and messages
- Tracking conversation history

### **How to Get It:**

1. Go to https://supabase.com
2. Sign up (free tier available)
3. Click "New Project"
4. Fill in:
   - Name: "hotel-concierge"
   - Database Password: (choose strong password)
   - Region: Choose closest to you
5. Wait ~2 minutes for database to initialize
6. Go to **Settings** → **API**
7. You'll see:
   - **Project URL** (https://xxxxx.supabase.co)
   - **anon public** key (starts with `eyJh...`)
   - **service_role** key (starts with `eyJh...`)
8. **Copy all three values**

### **Set Up Database Tables:**

After getting keys, run this SQL in Supabase SQL Editor:

```sql
-- Copy this from backend/app/models/database.py lines 112-158
-- Or see README.md Step 5
CREATE TABLE IF NOT EXISTS hotels (...);
CREATE TABLE IF NOT EXISTS documents (...);
CREATE TABLE IF NOT EXISTS chat_sessions (...);
CREATE TABLE IF NOT EXISTS messages (...);
```

### **Cost:**

```
Free tier:
- 500MB database ✅
- Unlimited API requests ✅
- 50k monthly active users ✅

More than enough!
```

### **Add to .env:**

```bash
SUPABASE_URL=https://xxxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJhbGc...your-anon-key...
SUPABASE_SERVICE_KEY=eyJhbGc...your-service-key...
```

---

## ✅ Complete .env File Template

After getting all keys, your `.env` file should look like this:

```bash
# ═══════════════════════════════════════════════════════
# OPENAI - For Embeddings
# ═══════════════════════════════════════════════════════
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxx

# ═══════════════════════════════════════════════════════
# OPENROUTER - For LLM Text Generation
# ═══════════════════════════════════════════════════════
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxxx
OPENROUTER_MODEL=deepseek/deepseek-chat-v3.1:free

# ═══════════════════════════════════════════════════════
# TELEGRAM
# ═══════════════════════════════════════════════════════
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrs

# ═══════════════════════════════════════════════════════
# PINECONE (Index must have 384 dimensions!)
# ═══════════════════════════════════════════════════════
PINECONE_API_KEY=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=hotel-rag-index

# ═══════════════════════════════════════════════════════
# SUPABASE
# ═══════════════════════════════════════════════════════
SUPABASE_URL=https://xxxxxxxxxxxxx.supabase.co
SUPABASE_KEY=eyJhbGc...your-anon-key...
SUPABASE_SERVICE_KEY=eyJhbGc...your-service-key...

# ═══════════════════════════════════════════════════════
# OPTIONAL (Have defaults in config.py)
# ═══════════════════════════════════════════════════════
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=384
```

---

## 🔍 Verification Checklist

Before running the bot, verify:

- [ ] ✅ OPENAI_API_KEY starts with `sk-proj-`
- [ ] ✅ OPENROUTER_API_KEY starts with `sk-or-v1-`
- [ ] ✅ TELEGRAM_BOT_TOKEN contains `:`
- [ ] ✅ PINECONE_API_KEY is a UUID format
- [ ] ✅ Pinecone index created with **384 dimensions**
- [ ] ✅ SUPABASE_URL starts with `https://`
- [ ] ✅ SUPABASE_KEY and SUPABASE_SERVICE_KEY start with `eyJh`
- [ ] ✅ Supabase database tables created (ran SQL)

---

## 💰 Total Monthly Cost

```
OpenAI embeddings:  $0.002
OpenRouter LLM:     $0.000 (using free model)
Telegram:           $0.000
Pinecone:           $0.000 (free tier)
Supabase:           $0.000 (free tier)
────────────────────────────
Total:              ~$0.002/month

Essentially FREE! 🎉
```

---

## 🚨 Common Mistakes

### ❌ Using OpenRouter key for OpenAI

```bash
# WRONG:
OPENAI_API_KEY=sk-or-v1-xxx  # This is OpenRouter key!

# CORRECT:
OPENAI_API_KEY=sk-proj-xxx   # OpenAI key
OPENROUTER_API_KEY=sk-or-v1-xxx  # OpenRouter key
```

### ❌ Wrong Pinecone dimensions

```
Pinecone index: 1024 dimensions
config.py: embedding_dimensions = 384
❌ MISMATCH! Will cause errors!

✅ BOTH must be 384
```

### ❌ Swapping anon and service keys

```bash
# WRONG:
SUPABASE_KEY=eyJh...service-role...  # This is service key!
SUPABASE_SERVICE_KEY=eyJh...anon...  # This is anon key!

# CORRECT:
SUPABASE_KEY=eyJh...anon...          # Anon/public key
SUPABASE_SERVICE_KEY=eyJh...service-role...  # Service key
```

---

## 🧪 Testing API Keys

After adding keys to `.env`, test each one:

### **Test OpenAI:**

```bash
cd backend
source venv/bin/activate
python -c "from app.core.embeddings import embedding_service; import asyncio; print(asyncio.run(embedding_service.embed_text('test'))[:5])"
```

Should print: `[0.123, -0.456, 0.789, ...]`

### **Test OpenRouter:**

```bash
python -c "from app.core.rag import rag_engine; print('OpenRouter client initialized')"
```

Should print: `OpenRouter client initialized`

### **Test Pinecone:**

```bash
python -c "from app.services.pinecone_service import pinecone_service; import asyncio; print(asyncio.run(pinecone_service.get_index_stats()))"
```

Should print index statistics

### **Test Supabase:**

```bash
python -c "from app.services.supabase_service import supabase_service; import asyncio; print(len(asyncio.run(supabase_service.list_hotels())))"
```

Should print number of hotels

---

## ✅ Next Steps

After collecting all API keys:

1. Create `/Users/rkr/Desktop/SUPA/backend/.env`
2. Copy template from this guide
3. Fill in your actual API keys
4. Follow README.md to set up database and upload documents
5. Start the bot!

---

## 🆘 Troubleshooting

### "Invalid API key" (OpenAI)

- Check key starts with `sk-proj-`
- Key might be expired, create new one
- Check you copied entire key (no spaces)

### "Invalid API key" (OpenRouter)

- Check key starts with `sk-or-v1-`
- Make sure you activated the key
- Check you're using correct key for correct service

### "Index not found" (Pinecone)

- Check index name matches: `hotel-rag-index`
- Check index has 384 dimensions (not 1024)
- Check you're using correct API key

### "Connection refused" (Supabase)

- Check URL starts with `https://`
- Check project is not paused
- Check you have both keys (anon and service_role)

---

**Need help?** See README.md troubleshooting section!
