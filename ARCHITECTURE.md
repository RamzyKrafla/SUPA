# 🏗️ System Architecture - Complete Technical Overview

This document explains how all components work together in your hotel concierge bot.

---

## 📊 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER (Telegram)                         │
│                  "What time is check-in?"                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  TELEGRAM BOT (telegram_bot.py)                 │
│              - Receives messages via polling                    │
│              - Routes to chat service                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                CHAT SERVICE (chat_service.py)                   │
│           - Manages sessions & conversation history             │
│           - Detects language                                    │
│           - Calls RAG engine                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    RAG ENGINE (rag.py)                          │
│                                                                 │
│  ┌───────────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ 1. EMBED      │→ │ 2. SEARCH    │→ │ 3. GENERATE       │  │
│  │ Question      │  │ Pinecone     │  │ Answer            │  │
│  │ (OpenAI)      │  │              │  │ (OpenRouter)      │  │
│  └───────────────┘  └──────────────┘  └───────────────────┘  │
│                                                                 │
└─────┬─────────────┬────────────────────┬────────────────┬─────┘
      │             │                    │                │
      ▼             ▼                    ▼                ▼
┌──────────┐  ┌──────────┐        ┌──────────┐    ┌──────────┐
│ OPENAI   │  │ PINECONE │        │OPENROUTER│    │ SUPABASE │
│(Embeddin)│  │(Vectors) │        │  (LLM)   │    │(Database)│
└──────────┘  └──────────┘        └──────────┘    └──────────┘
```

---

## 🔧 Component Details

### **1. Embeddings Layer (embeddings.py)**

```
SERVICE: OpenAI
API: https://api.openai.com/v1/embeddings
KEY: OPENAI_API_KEY
MODEL: text-embedding-3-small

FUNCTION: Convert text to 384-dimensional vectors

INPUT:  "Check-in is at 3pm"
OUTPUT: [0.234, -0.123, 0.456, ..., 0.789] (384 numbers)

USAGE:
- Document upload: chunk → vector
- User query: question → vector
```

### **2. Vector Storage (pinecone_service.py)**

```
SERVICE: Pinecone
API: https://api.pinecone.io
KEY: PINECONE_API_KEY
INDEX: hotel-rag-index (384 dimensions, cosine metric)

FUNCTION: Store and search vectors

STORAGE:
- Namespace per hotel: hotel_{uuid}
- Each vector has metadata (text, filename, type)

SEARCH:
- Input: query vector [0.235, ...]
- Output: Top 5 similar vectors with metadata
```

### **3. LLM Generation (rag.py)**

```
SERVICE: OpenRouter
API: https://openrouter.ai/api/v1/chat/completions
KEY: OPENROUTER_API_KEY
MODEL: deepseek/deepseek-chat-v3.1:free

FUNCTION: Generate natural language responses

INPUT: System prompt + Context chunks + User question
OUTPUT: Natural language answer

EXAMPLE:
Prompt: "Based on: 'Check-in at 3pm', answer: What time is check-in?"
Output: "Check-in is at 3:00 PM."
```

### **4. Database (supabase_service.py)**

```
SERVICE: Supabase (Postgres)
API: https://{project}.supabase.co/rest/v1
KEYS: SUPABASE_KEY (anon) + SUPABASE_SERVICE_KEY

FUNCTION: Store structured data

TABLES:
- hotels: Hotel information
- documents: Uploaded document metadata
- chat_sessions: User conversations
- messages: Individual messages with sources
```

### **5. User Interface (telegram_bot.py)**

```
SERVICE: Telegram
API: https://api.telegram.org
KEY: TELEGRAM_BOT_TOKEN
MODE: Polling (checks for messages every 2 seconds)

FUNCTION: Receive/send messages

COMMANDS:
- /start → Send greeting
- /help → Show help
- Text message → Process through RAG
```

---

## 🔄 Complete Message Flow

### **Step-by-Step: User asks "What time is check-in?"**

```
1. USER SENDS MESSAGE
   Telegram app → Telegram servers

2. BOT RECEIVES (telegram_bot.py)
   Bot polls → Telegram API → "New message!"
   Extracts: user_id="12345", text="What time is check-in?"

3. CHAT SERVICE (chat_service.py)
   - get_or_create_session() → Supabase
     Creates/finds session in database
   - detect_language() → "en" (English)
   - create_message() → Supabase
     Saves user message to database

4. RAG ENGINE - RETRIEVE (rag.py)
   - embed_query() → OpenAI API
     "What time is check-in?" → [0.235, -0.120, ...]
   - query_vectors() → Pinecone API
     Search namespace "hotel_abc123" for similar vectors
     Returns 5 most similar chunks:
       * "Check-in is at 3pm..." (score: 0.89)
       * "Early check-in available..." (score: 0.82)
       * ... (3 more chunks)

5. RAG ENGINE - GENERATE (rag.py)
   - _build_system_prompt() → "You are a hotel concierge..."
   - _build_user_prompt() → "Context: [...chunks...]\nQuestion: ..."
   - client.chat.completions.create() → OpenRouter API
     Sends: system prompt + user prompt
     Receives: "Check-in is at 3:00 PM. Early check-in..."

6. POST-PROCESSING (rag.py)
   - check_hallucination_indicators() → Verify answer grounded
   - sanitize_response() → Clean output
   - format_sources() → Add citations
     Result: "Check-in is at 3:00 PM...\n\n📚 Sources:\n1. policies.pdf"

7. SAVE RESPONSE (chat_service.py)
   - create_message() → Supabase
     Saves bot response with source IDs

8. SEND TO USER (telegram_bot.py)
   - reply_text() → Telegram API
     Sends response to user

9. USER RECEIVES
   Telegram servers → User's Telegram app
   User sees: "Check-in is at 3:00 PM...\n\n📚 Sources:..."
```

**Total time: ~2-3 seconds**

---

## 🔐 Security & API Key Usage

### **Where Each Key is Used:**

| API Key                  | File                | Purpose                | Calls Per User Message |
| ------------------------ | ------------------- | ---------------------- | ---------------------- |
| OPENAI_API_KEY           | embeddings.py       | Create query embedding | 1                      |
| OPENROUTER_API_KEY       | rag.py              | Generate answer        | 1                      |
| TELEGRAM_BOT_TOKEN       | telegram_bot.py     | Send/receive messages  | 2-3                    |
| PINECONE_API_KEY         | pinecone_service.py | Search vectors         | 1                      |
| SUPABASE_KEY/SERVICE_KEY | supabase_service.py | Database ops           | 3-5                    |

### **Key Storage:**

```
.env file (YOUR computer/server)
    ↓ Loaded by
config.py
    ↓ Used by
Individual service files
    ↓ Send in
API requests to external services
```

**Keys never exposed to users!**
**Keys never in code (only in .env)**
**Keys never committed to Git (.env in .gitignore)**

---

## 📦 Data Storage

### **What's Stored Where:**

| Data Type                | Storage                        | Why There            |
| ------------------------ | ------------------------------ | -------------------- |
| **Document text chunks** | Pinecone metadata              | Fast semantic search |
| **Document embeddings**  | Pinecone vectors               | Similarity matching  |
| **Hotel info**           | Supabase `hotels` table        | Structured data      |
| **Document metadata**    | Supabase `documents` table     | Track uploads        |
| **Conversations**        | Supabase `chat_sessions` table | Track users          |
| **Messages**             | Supabase `messages` table      | Conversation history |
| **API keys**             | .env file                      | Security             |
| **Configuration**        | config.py                      | Defaults             |

### **Why Two Databases:**

**Pinecone (Vector Database):**

- Specialized for vector similarity search
- Fast cosine similarity calculations
- Not good for structured data

**Supabase (Relational Database):**

- Specialized for structured data (tables, relations)
- Good for filtering, joining, transactions
- Not good for vector similarity search

**They complement each other!**

---

## 🔄 Update Flow

### **When You Update Documents:**

```
1. You upload new PDF
   ↓
2. document_processor.py
   - Extracts text
   - Chunks text
   - embed_texts() → OpenAI (creates embeddings)
   - upsert_vectors() → Pinecone (stores vectors)
   - create_document() → Supabase (records metadata)
   ↓
3. Document immediately searchable
   ↓
4. Users get updated information automatically
```

**No restart needed!**

---

## 🎯 Critical Configurations

### **Must Match Across System:**

| Setting        | config.py              | Pinecone Index | Actual Model                 |
| -------------- | ---------------------- | -------------- | ---------------------------- |
| **Dimensions** | 384                    | 384            | 384 (text-embedding-3-small) |
| **Metric**     | -                      | cosine         | cosine                       |
| **Model**      | text-embedding-3-small | -              | text-embedding-3-small       |

**If ANY of these mismatch:**

```
❌ Dimension mismatch → "Vector dimension error"
❌ Wrong model → Inconsistent embeddings
❌ Wrong metric → Poor search results
```

---

## ✅ Architecture Checklist

**Your system is correctly configured if:**

- [ ] config.py has `openai_api_key` and `openrouter_api_key` (both!)
- [ ] config.py has `embedding_dimensions = 384`
- [ ] embeddings.py uses OpenAI API (not OpenRouter)
- [ ] rag.py uses OpenRouter API (not OpenAI)
- [ ] Pinecone index has 384 dimensions
- [ ] All .env keys are filled in
- [ ] Supabase tables created

---

## 🚀 Deployment Architecture

### **Development (Your Laptop):**

```
Your Computer
├── Python code running
├── .env with API keys
├── Connects to:
│   ├─→ OpenAI (embeddings)
│   ├─→ OpenRouter (LLM)
│   ├─→ Pinecone (vectors)
│   ├─→ Supabase (database)
│   └─→ Telegram (bot interface)
└── Bot active while terminal open
```

### **Production (Cloud Server):**

```
Railway/Render Server
├── Python code running 24/7
├── .env with API keys (in dashboard)
├── Connects to:
│   ├─→ OpenAI (embeddings)
│   ├─→ OpenRouter (LLM)
│   ├─→ Pinecone (vectors)
│   ├─→ Supabase (database)
│   └─→ Telegram (bot interface)
└── Bot always active
```

**Everything is cloud-based API calls!**
**No local compute except your Python code**

---

## 📈 Scalability

### **Current Capacity (Free Tier):**

```
Pinecone: 100k vectors
- ~300 chunks per hotel
- = 333 hotels supported

Supabase: 500MB database
- ~1MB per 1000 conversations
- = 500,000 conversations

OpenAI: Pay per use
- No limits (just costs)

OpenRouter: Free models
- Rate limits vary by model
- Generally sufficient for small/medium hotels
```

---

**Your architecture is clean, coherent, and ready to go!** 🎉
