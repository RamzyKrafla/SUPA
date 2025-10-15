# 🧑‍💻 Development Guide - Understanding the Codebase

This guide explains every component of the hotel concierge bot in detail.

---

## 📚 Table of Contents

1. [System Architecture](#system-architecture)
2. [File-by-File Breakdown](#file-by-file-breakdown)
3. [Data Flow](#data-flow)
4. [Key Concepts](#key-concepts)
5. [Extending the System](#extending-the-system)

---

## 🏗️ System Architecture

### The Big Picture

```
┌─────────────────────────────────────────────────────────────┐
│                       USER (Telegram)                       │
└──────────────────────┬──────────────────────────────────────┘
                       │ "What time is check-in?"
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              TELEGRAM BOT (telegram_bot.py)                 │
│  - Receives messages                                        │
│  - Sends to chat service                                    │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              CHAT SERVICE (chat_service.py)                 │
│  - Manages conversation                                     │
│  - Detects language                                         │
│  - Calls RAG engine                                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  RAG ENGINE (rag.py)                        │
│  - Converts question to embedding                           │
│  - Searches Pinecone for relevant chunks                    │
│  - Sends chunks + question to AI                            │
│  - Returns answer with citations                            │
└─────┬───────────────┬────────────────┬─────────────────────┘
      │               │                │
      ▼               ▼                ▼
┌──────────┐  ┌──────────────┐  ┌──────────────┐
│ PINECONE │  │  OPENROUTER  │  │   SUPABASE   │
│ (vectors)│  │     (AI)     │  │  (database)  │
└──────────┘  └──────────────┘  └──────────────┘
```

---

## 📂 File-by-File Breakdown

### 🔧 Configuration Layer

#### `backend/app/config.py`

**PURPOSE:** Central configuration management

**WHAT IT CONTAINS:**

- All API keys (Telegram, OpenRouter, Pinecone, Supabase)
- Model settings (embedding dimensions, chunk size, etc.)
- Application settings (log level, environment)

**HOW IT WORKS:**

1. Reads `.env` file on startup
2. Validates all required fields exist
3. Provides type-safe access to settings

**EXAMPLE USAGE:**

```python
from app.config import settings

# Access any setting
api_key = settings.openrouter_api_key
max_tokens = settings.max_tokens
```

---

### 📊 Data Models Layer

#### `backend/app/models/database.py`

**PURPOSE:** Define database structure and data validation

**WHAT IT CONTAINS:**

- **Enums:** PlatformType, MessageRole, DocumentType
- **Pydantic Models:** Hotel, Document, ChatSession, Message
- **SQL Schema:** Table creation commands

**KEY CONCEPTS:**

**1. Enums (Controlled Values)**

```python
class PlatformType(str, Enum):
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
```

- Only allows specific values
- Prevents typos and errors

**2. Pydantic Models (Data Validation)**

```python
class HotelCreate(BaseModel):
    name: str        # Required
    location: str    # Required
    contact_info: Optional[str] = None  # Optional
```

- Validates data types automatically
- Used for API requests/responses

**3. Database Tables (Actual Storage)**

```sql
CREATE TABLE hotels (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    ...
);
```

- Physical tables in Supabase
- Store actual data

**RELATIONSHIP BETWEEN THEM:**

```
Python Code          Validation          Database
    ↓                   ↓                    ↓
hotel_data    →    HotelCreate    →    hotels table
```

---

### 🔌 Service Layer

#### `backend/app/services/supabase_service.py`

**PURPOSE:** All database operations

**KEY METHODS:**

**1. Hotel Operations**

```python
await create_hotel(hotel: HotelCreate)
# Creates new hotel in database
# Returns: dict with hotel ID

await get_hotel(hotel_id: str)
# Retrieves hotel by ID
# Returns: hotel data or None
```

**2. Document Operations**

```python
await create_document(document: DocumentCreate)
# Records document metadata
# Links to hotel via hotel_id
```

**3. Chat Session Operations**

```python
await get_or_create_session(hotel_id, user_id, platform)
# Finds existing conversation or creates new one
# Returns: session data with session_id
```

**4. Message Operations**

```python
await create_message(message: MessageCreate)
# Saves message (user or bot) to database
# Updates session timestamp
```

**HOW IT CONNECTS TO SUPABASE:**

```python
self.client = create_client(
    settings.supabase_url,        # Your project URL
    settings.supabase_service_key # Admin key
)
```

- Makes HTTP requests to Supabase API
- Supabase executes SQL and returns results

---

#### `backend/app/services/pinecone_service.py`

**PURPOSE:** Vector database operations (document search)

**KEY CONCEPTS:**

**1. What is a Vector?**

```
Text: "Check-in is at 3pm"
  ↓ (embedding)
Vector: [0.234, -0.123, 0.456, ...] (1024 numbers)
```

- Numbers represent meaning
- Similar meanings = similar vectors

**2. Why Vectors?**

```
User asks: "What's the arrival time?"
System converts to: [0.245, -0.118, 0.461, ...]

Searches Pinecone for similar vectors:
- [0.234, -0.123, 0.456, ...] ← "Check-in is at 3pm" (MATCH!)
- [0.891, 0.234, -0.567, ...] ← "Breakfast hours" (not match)
```

- Finds semantically similar content
- Not just keyword matching!

**KEY METHODS:**

```python
await upsert_vectors(vectors, namespace)
# Uploads document chunks as vectors
# namespace = "hotel_{hotel_id}"

await query_vectors(query_embedding, namespace, top_k)
# Searches for similar vectors
# Returns top_k most similar chunks
```

---

#### `backend/app/services/document_processor.py`

**PURPOSE:** Convert documents to searchable vectors

**THE PIPELINE:**

```
PDF File
  ↓
extract_text_from_file()  # Get all text
  ↓
"Check-in is at 3pm. Early check-in available..."
  ↓
chunk_text()  # Split into pieces
  ↓
Chunk 1: "Check-in is at 3pm. Early..."
Chunk 2: "...Early check-in available upon..."
  ↓
embed_texts()  # Convert to vectors
  ↓
Vector 1: [0.234, -0.123, ...]
Vector 2: [0.245, -0.118, ...]
  ↓
upsert_vectors()  # Upload to Pinecone
```

**WHY CHUNKING?**

```
Bad: Entire 50-page PDF as one vector
- Too much information
- Lost precision

Good: Split into 500-character chunks
- Each chunk is specific
- Better search accuracy
```

**KEY METHODS:**

```python
await extract_text_from_file(file_path)
# Reads PDF, DOCX, or TXT
# Returns: full text as string

await chunk_text(text)
# Splits text into 500-char pieces with 50-char overlap
# Returns: list of chunks

await process_and_store_document(file_path, hotel_id, doc_type)
# Complete pipeline: extract → chunk → embed → upload
# Returns: success/failure result
```

---

#### `backend/app/services/chat_service.py`

**PURPOSE:** Orchestrate conversations

**WHAT IT DOES:**

1. Receives user message
2. Finds/creates chat session
3. Detects language
4. Calls RAG engine for answer
5. Saves everything to database

**KEY METHOD:**

```python
await handle_user_message(hotel_id, user_id, message_text, platform)
```

**THE FLOW:**

```
1. get_or_create_session()  # Find conversation
2. language_detector.detect_language()  # Detect language
3. create_message() # Save user message
4. rag_engine.generate_response()  # Get AI answer
5. create_message()  # Save bot response
6. Return response to user
```

---

### 🧠 Core AI Layer

#### `backend/app/core/embeddings.py`

**PURPOSE:** Convert text to vectors

**KEY METHOD:**

```python
await embed_text(text: str) → List[float]
```

**EXAMPLE:**

```python
embedding = await embed_text("Check-in time")
# Returns: [0.234, -0.123, 0.456, ..., 0.789]  (1024 numbers)
```

**HOW IT WORKS:**

1. Sends text to OpenRouter API
2. Uses llama-text-embed-v2 model
3. Returns 1024-dimensional vector

---

#### `backend/app/core/rag.py`

**PURPOSE:** The brain of the system - RAG engine

**RAG = Retrieval-Augmented Generation**

- **Retrieval:** Find relevant document chunks
- **Augmented:** Add them to prompt
- **Generation:** AI creates answer based on chunks

**THE COMPLETE RAG FLOW:**

```
User Question: "What time is check-in?"
         ↓
1. EMBED THE QUESTION
   embed_query("What time is check-in?")
   → [0.245, -0.118, 0.461, ...]
         ↓
2. SEARCH PINECONE
   query_vectors([0.245, -0.118, ...])
   → Returns top 5 similar chunks:
     - "Check-in is at 3pm..."
     - "Early check-in available..."
     - "Reception opens at..."
         ↓
3. BUILD PROMPT
   System: "You are a hotel assistant. Answer using only this context:"
   Context: "Check-in is at 3pm. Early check-in available..."
   Question: "What time is check-in?"
         ↓
4. CALL LLM
   OpenRouter API with prompt
   → "Check-in is at 3:00 PM. Early check-in..."
         ↓
5. ADD CITATIONS
   "Check-in is at 3:00 PM...

   📚 Sources:
   1. policies.pdf (policies)"
         ↓
6. RETURN TO USER
```

**KEY METHOD:**

```python
await generate_response(query, hotel_id, language_code, user_id)
```

**INPUTS:**

- `query`: User's question
- `hotel_id`: Which hotel
- `language_code`: Response language
- `user_id`: For rate limiting

**OUTPUTS:**

```python
{
    "success": True,
    "response": "Check-in is at 3pm...\n\n📚 Sources:\n1. policies.pdf",
    "sources": ["doc-id-1", "doc-id-2"],
    "language": "en"
}
```

---

#### `backend/app/core/guardrails.py`

**PURPOSE:** Prevent bad outputs and abuse

**SAFETY CHECKS:**

**1. Rate Limiting**

```python
check_rate_limit(user_id)
# Prevents spam
# Max 10 requests per minute per user
```

**2. Topic Filtering**

```python
is_hotel_related(query)
# Rejects off-topic questions
# "How to bake a cake?" → REJECTED
# "What time is breakfast?" → ALLOWED
```

**3. Hallucination Detection**

```python
check_hallucination_indicators(response, sources)
# Checks if AI made things up
# No sources + long answer = SUSPICIOUS
```

**4. Response Sanitization**

```python
sanitize_response(response)
# Removes code blocks
# Truncates very long responses
```

---

### 🎨 Adapter Layer

#### `backend/app/adapters/telegram_bot.py`

**PURPOSE:** Connect to Telegram

**KEY COMPONENTS:**

**1. Initialization**

```python
Application.builder().token(settings.telegram_bot_token).build()
# Creates bot instance
# Connects to Telegram API
```

**2. Command Handlers**

```python
/start → start_command()
# Sends greeting
# Creates chat session

/help → help_command()
# Shows available commands

/language → language_command()
# Shows language info
```

**3. Message Handler**

```python
handle_message(update, context)
# Receives any text message
# Processes through chat_service
# Sends response back
```

**HOW IT RUNS:**

**Polling Mode (What We Use):**

```
Bot → "Any new messages?" → Telegram
      (every 2 seconds)
        ↓
Telegram → "Yes, user said X" → Bot
        ↓
Bot processes and responds
```

**THE FLOW:**

```
1. User sends "What time is check-in?"
2. Telegram stores the message
3. Bot polls: "Any messages?"
4. Telegram: "Yes, here's the message"
5. Bot calls handle_message()
6. handle_message() calls chat_service
7. chat_service calls RAG engine
8. RAG engine returns answer
9. Bot sends answer back to Telegram
10. User receives response
```

---

### 🛠️ Utilities Layer

#### `backend/app/utils/language_detector.py`

**PURPOSE:** Multi-language support

**KEY METHODS:**

```python
detect_language(text)
# Detects language from text
# Returns: "en", "ar", "es", etc.

get_greeting_message(language_code)
# Returns greeting in detected language
# English: "Hello! I'm your hotel concierge..."
# Arabic: "مرحباً! أنا مساعد الاستقبال..."

create_system_prompt(language_code)
# Tells AI to respond in specific language
# "IMPORTANT: Respond in Arabic."
```

**HOW IT WORKS:**

```
User message: "ما هو وقت تسجيل الدخول؟"
      ↓
detect_language()
      ↓
Returns: "ar" (Arabic)
      ↓
System prompt: "Respond in Arabic"
      ↓
AI responds: "تسجيل الدخول في الساعة 3 مساءً..."
```

---

#### `backend/app/utils/citations.py`

**PURPOSE:** Format source attributions

**KEY METHODS:**

```python
format_sources(sources)
# Converts source list to readable format
# Input: [{"metadata": {"source_doc": "faq.pdf"}}]
# Output: "\n\n📚 Sources:\n1. faq.pdf (faq)"

extract_source_ids(sources)
# Gets IDs for database storage
# Returns: ["doc-id-1", "doc-id-2"]

create_no_source_response(language_code)
# When no relevant docs found
# Returns: "I don't have information about that..."
```

---

## 🔄 Complete Data Flow Example

Let's trace a complete question through the system:

### User asks: "What time is check-in?"

**Step 1: Telegram Bot Receives Message**

```python
# telegram_bot.py
async def handle_message(update, context):
    user_id = str(update.effective_user.id)  # "12345678"
    message_text = update.message.text  # "What time is check-in?"

    # Call chat service
    result = await chat_service.handle_user_message(
        hotel_id="hotel-uuid",
        user_id=user_id,
        message_text=message_text
    )
```

**Step 2: Chat Service Processes**

```python
# chat_service.py
async def handle_user_message(...):
    # Get/create session
    session = await supabase_service.get_or_create_session(...)

    # Detect language
    language = language_detector.detect_language(message_text)  # "en"

    # Save user message
    await supabase_service.create_message(...)

    # Get AI response
    rag_result = await rag_engine.generate_response(...)
```

**Step 3: RAG Engine Generates Answer**

```python
# rag.py
async def generate_response(query, hotel_id, ...):
    # 3a. Convert question to vector
    query_embedding = await embedding_service.embed_query(query)
    # [0.245, -0.118, 0.461, ...]

    # 3b. Search Pinecone
    matches = await pinecone_service.query_vectors(
        query_embedding,
        namespace=f"hotel_{hotel_id}"
    )
    # Returns: [
    #   {"metadata": {"chunk_text": "Check-in is at 3pm..."}},
    #   ...
    # ]

    # 3c. Build prompt
    system_prompt = "You are a hotel assistant..."
    user_prompt = f"Context: {matches}\nQuestion: {query}"

    # 3d. Call AI
    response = openai_client.chat.completions.create(...)
    # "Check-in is at 3:00 PM..."

    # 3e. Add citations
    citations = citation_formatter.format_sources(matches)
    full_response = response + citations

    return {
        "success": True,
        "response": full_response
    }
```

**Step 4: Save and Return**

```python
# chat_service.py (continued)
# Save bot response
await supabase_service.create_message(...)

# Return to telegram bot
return {"response": full_response}

# telegram_bot.py (continued)
await update.message.reply_text(result["response"])
```

**Step 5: User Receives**

```
"Check-in is at 3:00 PM. Early check-in may be available upon request.

📚 Sources:
1. policies.pdf (policies)"
```

---

## 🔑 Key Concepts

### 1. Async/Await

**Why we use it:**

```python
# Without async (slow):
result1 = call_api()  # Wait 2 seconds
result2 = call_api()  # Wait 2 seconds
# Total: 4 seconds

# With async (fast):
result1, result2 = await asyncio.gather(
    call_api(),  # Start both
    call_api()   # at same time
)
# Total: 2 seconds
```

**How to use:**

```python
# Function definition
async def my_function():
    result = await some_async_operation()

# Calling it
await my_function()  # Inside async function
asyncio.run(my_function())  # From regular code
```

### 2. Embeddings

**Text → Numbers:**

```
"hotel" → [0.1, 0.5, 0.3, ...]
"motel" → [0.12, 0.48, 0.32, ...]  (similar!)
"car" → [0.9, 0.1, 0.7, ...]  (different!)
```

**Why it works:**

- Words with similar meanings have similar vectors
- Math can find similarities (cosine similarity)
- Language-independent

### 3. Namespaces (Pinecone)

**Organize vectors by hotel:**

```
hotel_abc123/
  ├─ chunk_1
  ├─ chunk_2
  └─ chunk_3

hotel_xyz789/
  ├─ chunk_1
  ├─ chunk_2
  └─ chunk_3
```

**Why:**

- One hotel's search doesn't see another's docs
- Can have multiple hotels in one Pinecone index
- Cheaper than separate indexes

### 4. Pydantic Validation

**Automatic checking:**

```python
class Hotel(BaseModel):
    name: str
    stars: int

# This works:
hotel = Hotel(name="Grand Plaza", stars=5)

# This fails automatically:
hotel = Hotel(name=123, stars="five")  # Wrong types!
```

---

## 🚀 Extending the System

### Add a New Document Type

**1. Add to enum:**

```python
# models/database.py
class DocumentType(str, Enum):
    FAQ = "faq"
    MENUS = "menus"  # ← NEW
```

**2. Upload documents:**

```python
# upload_docs.py
await upload_document(
    "menu.pdf",
    HOTEL_ID,
    DocumentType.MENUS
)
```

### Add a New Language

**1. Add greeting:**

```python
# utils/language_detector.py
greetings = {
    "en": "Hello!...",
    "hi": "नमस्ते!..."  # ← NEW (Hindi)
}
```

**2. Language automatically detected - no other changes needed!**

### Add WhatsApp Support (Phase 2)

**1. Create new adapter:**

```python
# adapters/whatsapp_bot.py
class WhatsAppBot:
    async def handle_message(self, message):
        # Similar to telegram_bot.py
        result = await chat_service.handle_user_message(...)
```

**2. Core stays the same!**

- RAG engine unchanged
- Database unchanged
- Just new adapter layer

---

## 🐛 Debugging Tips

### Bot Not Responding

**Check:**

1. Is `.env` configured correctly?
2. Run `python -m app.main` - any errors?
3. Check Telegram token is valid
4. Check Supabase connection

### Wrong Answers

**Check:**

1. Are documents uploaded? (Check Pinecone dashboard)
2. Try asking exact text from document
3. Check chunk size (maybe too small/large)
4. Check top_k (maybe too low)

### Language Not Detected

**Check:**

1. Message has enough text (at least 10 characters)
2. Language is supported (check language_detector.py)
3. Check logs for detection result

---

## 📞 Need Help?

1. Check README.md for setup instructions
2. Check this guide for understanding
3. Read inline comments in code files
4. Check Troubleshooting section in README.md

---

**Happy Coding! 🎉**
