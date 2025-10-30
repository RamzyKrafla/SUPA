# 🔬 Technical Overview

_Last fully synced with backend code: 25 October 2025_

Complete technical documentation for developers working on the hotel concierge system.

---

## 📋 Table of Contents

1. [System Architecture](#system-architecture)
2. [Technology Stack](#technology-stack)
3. [Code Structure](#code-structure)
4. [Data Flow](#data-flow)
5. [Core Components](#core-components)
6. [API Integrations](#api-integrations)
7. [Database Schema](#database-schema)
8. [Extending the System](#extending-the-system)
9. [Deployment](#deployment)
10. [Performance & Scaling](#performance--scaling)

---

## 🏗️ System Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────────┐
│                         USER (Telegram)                     │
│                  "What time is check-in?"                   │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│           TELEGRAM BOT (telegram_bot.py)                    │
│        - Receives messages via polling                      │
│        - Routes to chat service                             │
│        - Sends responses back                               │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│           CHAT SERVICE (chat_service.py)                    │
│        - Manages sessions & history                         │
│        - Detects language                                   │
│        - Orchestrates RAG pipeline                          │
└────────────────────────────┬────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│               RAG ENGINE (rag.py)                           │
│                                                             │
│  ┌──────────────┐  ┌───────────┐  ┌────────────────────┐  │
│  │ 1. EMBED     │→ │ 2. SEARCH │→ │ 3. GENERATE        │  │
│  │ Question     │  │ Pinecone  │  │ Answer             │  │
│  │ (OpenAI)     │  │           │  │ (OpenRouter)       │  │
│  └──────────────┘  └───────────┘  └────────────────────┘  │
│                                                             │
└─────┬──────────┬──────────────────┬────────────────┬───────┘
      │          │                  │                │
      ▼          ▼                  ▼                ▼
┌─────────┐ ┌─────────┐      ┌──────────┐    ┌──────────┐
│ OPENAI  │ │PINECONE │      │OPENROUTER│    │ SUPABASE │
│(Embeds) │ │(Vectors)│      │  (LLM)   │    │(Database)│
└─────────┘ └─────────┘      └──────────┘    └──────────┘
```

---

### Component Details

#### **1. Embeddings Layer** (`embeddings.py`)

```
SERVICE: OpenAI
API: https://api.openai.com/v1/embeddings
KEY: OPENAI_API_KEY
MODEL: text-embedding-3-small
OUTPUT: 384-dimensional vectors

FUNCTION: Convert text to numerical vectors

INPUT:  "Check-in is at 3pm"
OUTPUT: [0.234, -0.123, 0.456, ..., 0.789] (384 numbers)

USAGE:
- Document upload: chunk → vector
- User query: question → vector
```

#### **2. Vector Storage** (`pinecone_service.py`)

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

#### **3. LLM Generation** (`rag.py`)

```
SERVICE: OpenRouter
API: https://openrouter.ai/api/v1/chat/completions
KEY: OPENROUTER_API_KEY
MODEL: meta-llama/llama-3.3-8b-instruct:free

FUNCTION: Generate natural language responses

INPUT: System prompt + Context chunks + User question
OUTPUT: Natural language answer

EXAMPLE:
Prompt: "Based on: 'Check-in at 3pm', answer: What time is check-in?"
Output: "Check-in is at 3:00 PM."
```

#### **4. Database** (`supabase_service.py`)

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

#### **5. User Interface** (`telegram_bot.py`)

```
SERVICE: Telegram
API: https://api.telegram.org
KEY: TELEGRAM_BOT_TOKEN
MODE: Polling (checks for messages every 2 seconds)

FUNCTION: Receive/send messages

COMMANDS:
- /start → Send greeting
- /help → Show help
- /language → Show language info
- Text message → Process through RAG
```

---

## 💻 Technology Stack

### Core Framework

- **FastAPI** - Web framework (optional, for API endpoints)
- **Python 3.9+** - Programming language
- **asyncio** - Asynchronous programming

### AI & ML

- **OpenAI** - text-embedding-3-small (384 dimensions)
- **OpenRouter** - meta-llama/llama-3.3-8b-instruct:free
- **LangChain** - Text splitting and chunking

### Databases

- **Pinecone** - Vector database (384 dimensions, cosine similarity)
- **Supabase** - PostgreSQL database (via REST API)

### Bot Framework

- **python-telegram-bot** - Telegram API wrapper

### Document Processing

- **PyPDF2** - PDF text extraction
- **python-docx** - Word document extraction
- **langdetect** - Language detection

### Utilities

- **Pydantic** - Data validation
- **python-dotenv** - Environment variables
- **logging** - Application logging

---

## 📂 Code Structure

```
backend/app/
├── adapters/              # External interfaces
│   └── telegram_bot.py    # Telegram integration
│
├── core/                  # Core AI logic
│   ├── embeddings.py      # OpenAI embeddings
│   ├── guardrails.py      # Safety & validation
│   └── rag.py             # RAG engine (main AI logic)
│
├── models/                # Data models
│   └── database.py        # Pydantic models & SQL schema
│
├── services/              # Business logic
│   ├── chat_service.py    # Conversation orchestration
│   ├── document_processor.py  # Document upload pipeline
│   ├── pinecone_service.py    # Vector operations
│   └── supabase_service.py    # Database operations
│
├── utils/                 # Utilities
│   ├── citations.py       # Source formatting
│   └── language_detector.py   # (Not present: language detection is handled inline in current implementation; extensibility for more languages is a future/roadmap task.)
│
├── config.py              # Configuration management
└── main.py                # FastAPI entry point
```

---

## 🔄 Complete Data Flow

### Message Flow: "What time is check-in?"

```
STEP 1: USER SENDS MESSAGE
   Telegram app → Telegram servers

STEP 2: BOT RECEIVES (telegram_bot.py)
   Bot polls → Telegram API → "New message!"
   Extracts: user_id="12345", text="What time is check-in?"

STEP 3: CHAT SERVICE (chat_service.py)
   - get_or_create_session() → Supabase
     Creates/finds session in database
   - detect_language() → "en" (English)
   - create_message() → Supabase
     Saves user message to database

STEP 4: RAG ENGINE - RETRIEVE (rag.py)
   - embed_query() → OpenAI API
     "What time is check-in?" → [0.235, -0.120, ...]
   - query_vectors() → Pinecone API
     Search namespace "hotel_abc123" for similar vectors
     Returns 5 most similar chunks:
       * "Check-in is at 3pm..." (score: 0.89)
       * "Early check-in available..." (score: 0.82)
       * ... (3 more chunks)

STEP 5: RAG ENGINE - GENERATE (rag.py)
   - _build_system_prompt() → "You are a hotel concierge..."
   - _build_user_prompt() → "Context: [...chunks...]\nQuestion: ..."
   - client.chat.completions.create() → OpenRouter API
     Sends: system prompt + user prompt
     Receives: "Check-in is at 3:00 PM. Early check-in..."

STEP 6: POST-PROCESSING (rag.py)
   - check_hallucination_indicators() → Verify answer grounded
   - sanitize_response() → Clean output
   - format_sources() → Add citations
     Result: "Check-in is at 3:00 PM...\n\n📚 Sources:\n1. policies.pdf"

STEP 7: SAVE RESPONSE (chat_service.py)
   - create_message() → Supabase
     Saves bot response with source IDs

STEP 8: SEND TO USER (telegram_bot.py)
   - reply_text() → Telegram API
     Sends response to user

STEP 9: USER RECEIVES
   Telegram servers → User's Telegram app
   User sees: "Check-in is at 3:00 PM...\n\n📚 Sources:..."
```

**Total time:** ~2-3 seconds

---

## 🧩 Core Components

### 1. Configuration Management (`config.py`)

**Purpose:** Centralized configuration using Pydantic

```python
class Settings(BaseSettings):
    # OpenAI (embeddings)
    openai_api_key: str  # Required

    # OpenRouter (LLM)
    openrouter_api_key: str  # Required
    openrouter_model: str = "meta-llama/llama-3.3-8b-instruct:free"

    # Telegram
    telegram_bot_token: str  # Required

    # Pinecone
    pinecone_api_key: str  # Required
    pinecone_environment: str  # Required
    pinecone_index_name: str = "hotel-rag-index"

    # Supabase
    supabase_url: str  # Required
    supabase_key: str  # Required
    supabase_service_key: str  # Required

    # Embedding settings
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 384  # MUST match Pinecone index!

    # Application settings
    max_tokens: int = 2048
    temperature: float = 0.7
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_results: int = 5
```

**Usage:**

```python
from app.config import settings
api_key = settings.openrouter_api_key
```

---

### 2. Embeddings Service (`embeddings.py`)

**Purpose:** Convert text to 384-dimensional vectors using OpenAI

**Key Methods:**

```python
class EmbeddingService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = "text-embedding-3-small"
        self.dimensions = 384

    async def embed_text(self, text: str) -> List[float]:
        """Convert single text to embedding"""
        response = self.client.embeddings.create(
            input=text,
            model=self.model,
            dimensions=self.dimensions
        )
        return response.data[0].embedding

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Batch embed multiple texts (efficient)"""
        response = self.client.embeddings.create(
            input=texts,
            model=self.model,
            dimensions=self.dimensions
        )
        return [item.embedding for item in response.data]
```

**Why OpenAI not OpenRouter:**

- OpenRouter doesn't have embeddings endpoint
- OpenAI embeddings are very cheap ($0.00002/1k tokens)
- High quality for semantic search

---

### 3. RAG Engine (`rag.py`)

**Purpose:** Orchestrate Retrieval-Augmented Generation

**Key Methods:**

```python
class RAGEngine:
    def __init__(self):
        # OpenRouter client for LLM
        self.client = OpenAI(
            api_key=settings.openrouter_api_key,
            base_url="https://openrouter.ai/api/v1"
        )

    async def retrieve_context(
        self, query: str, hotel_id: str
    ) -> List[Dict]:
        """Retrieve relevant document chunks"""
        # 1. Convert query to embedding
        query_embedding = await embedding_service.embed_query(query)

        # 2. Search Pinecone
        namespace = f"hotel_{hotel_id}"
        matches = await pinecone_service.query_vectors(
            query_embedding, namespace
        )

        return matches

    async def generate_response(
        self, query: str, hotel_id: str, language_code: str, user_id: str
    ) -> Dict:
        """Complete RAG pipeline"""
        # 1. Apply guardrails (rate limit, topic check)
        # 2. Retrieve context
        # 3. Build prompts
        # 4. Call LLM
        # 5. Verify response
        # 6. Add citations
        # 7. Return result
```

**Why OpenRouter not OpenAI:**

- Free LLM models available
- Cheaper than OpenAI GPT-3.5/4
- Same API format (OpenAI client compatible)

---

### 4. Pinecone Service (`pinecone_service.py`)

**Purpose:** Vector database operations

**Key Methods:**

```python
class PineconeService:
    def __init__(self):
        self.pc = Pinecone(api_key=settings.pinecone_api_key)
        self.index = self.pc.Index("hotel-rag-index")

    async def upsert_vectors(
        self, vectors: List[tuple], namespace: str
    ):
        """Upload vectors to Pinecone"""
        # vectors format: [(id, embedding, metadata), ...]
        self.index.upsert(vectors=vectors, namespace=namespace)

    async def query_vectors(
        self, query_embedding: List[float], namespace: str, top_k: int = 5
    ) -> List[Dict]:
        """Search for similar vectors"""
        results = self.index.query(
            vector=query_embedding,
            namespace=namespace,
            top_k=top_k,
            include_metadata=True
        )
        return results.matches
```

**Namespaces:**

- Each hotel has own namespace: `hotel_{uuid}`
- Prevents cross-hotel data leakage
- One index supports multiple hotels

---

### 5. Supabase Service (`supabase_service.py`)

**Purpose:** Database CRUD operations

**Key Methods:**

```python
class SupabaseService:
    def __init__(self):
        self.client = create_client(
            settings.supabase_url,
            settings.supabase_service_key
        )

    async def create_hotel(self, hotel: HotelCreate):
        """Create hotel record"""
        return self.client.table("hotels").insert(
            hotel.model_dump()
        ).execute()

    async def get_or_create_session(
        self, hotel_id: str, user_id: str, platform: str
    ):
        """Get existing session or create new"""
        # Try to find existing
        response = self.client.table("chat_sessions") \
            .select("*") \
            .eq("hotel_id", hotel_id) \
            .eq("user_id", user_id) \
            .eq("platform", platform) \
            .limit(1) \
            .execute()

        if response.data:
            return response.data[0]

        # Create new if not found
        return await self.create_session(...)

    async def create_message(self, message: MessageCreate):
        """Save message to database"""
        return self.client.table("messages").insert(
            message.model_dump()
        ).execute()
```

---

### 6. Document Processor (`document_processor.py`)

**Purpose:** Upload pipeline (file → vectors)

**Pipeline:**

```python
class DocumentProcessor:
    async def process_and_store_document(
        self, file_path: str, hotel_id: str, document_type: DocumentType
    ):
        """Complete upload pipeline"""

        # 1. Extract text
        text = await self.extract_text_from_file(file_path)

        # 2. Chunk text
        chunks = await self.chunk_text(text)

        # 3. Generate embeddings (batch)
        embeddings = await embedding_service.embed_texts(chunks)

        # 4. Prepare vectors with metadata
        namespace = f"hotel_{hotel_id}"
        vectors = []
        for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            vector_id = f"{hotel_id}_{filename}_{idx}"
            metadata = {
                "chunk_text": chunk,
                "source_doc": filename,
                "chunk_index": idx,
                "hotel_id": hotel_id,
                "doc_type": document_type.value
            }
            vectors.append((vector_id, embedding, metadata))

        # 5. Upload to Pinecone
        await pinecone_service.upsert_vectors(vectors, namespace)

        # 6. Record in Supabase
        await supabase_service.create_document(...)
```

**Chunking Strategy:**

```python
self.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,  # Target size
    chunk_overlap=50,  # Overlap between chunks
    separators=["\n\n", "\n", ". ", " ", ""]  # Priority order
)
```

---

### 7. Guardrails (`guardrails.py`)

**Purpose:** Safety checks and validation

**Checks:**

```python
class Guardrails:
    def check_rate_limit(self, user_id: str) -> tuple[bool, Optional[str]]:
        """Prevent spam (max 10 msgs/minute)"""
        # Sliding window algorithm
        # Tracks timestamps per user

    def is_hotel_related(self, query: str) -> tuple[bool, Optional[str]]:
        """Reject off-topic questions"""
        # Keyword matching
        # "How to bake cake?" → Rejected

    def check_hallucination_indicators(
        self, response: str, sources: list
    ) -> tuple[bool, Optional[str]]:
        """Detect AI making things up"""
        # Long response with no sources → Suspicious
        # Uncertainty phrases → Flag it

    def sanitize_response(self, response: str) -> str:
        """Clean and truncate output"""
        # Remove code blocks
        # Truncate very long responses
```

---

### 8. Chat Service (`chat_service.py`)

**Purpose:** Orchestrate conversations

```python
class ChatService:
    async def handle_user_message(
        self, hotel_id: str, user_id: str,
        message_text: str, platform: PlatformType
    ):
        """Process user message through RAG"""

        # 1. Get/create session
        session = await supabase_service.get_or_create_session(...)

        # 2. Detect language
        language = language_detector.detect_language(message_text)

        # 3. Save user message
        await supabase_service.create_message(...)

        # 4. Generate RAG response
        rag_result = await rag_engine.generate_response(...)

        # 5. Save bot response
        await supabase_service.create_message(...)

        # 6. Return result
        return {"success": True, "response": ..., ...}
```

---

## 🔌 API Integrations

### OpenAI Embeddings API

**Endpoint:** `POST https://api.openai.com/v1/embeddings`

**Request:**

```json
{
  "input": "What time is check-in?",
  "model": "text-embedding-3-small",
  "dimensions": 384
}
```

**Response:**

```json
{
  "data": [{
    "embedding": [0.234, -0.123, 0.456, ...],  // 384 numbers
    "index": 0
  }],
  "model": "text-embedding-3-small",
  "usage": {"total_tokens": 5}
}
```

**Cost:** $0.00002 per 1k tokens

---

### OpenRouter LLM API

**Endpoint:** `POST https://openrouter.ai/api/v1/chat/completions`

**Request:**

```json
{
  "model": "meta-llama/llama-3.3-8b-instruct:free",
  "messages": [
    { "role": "system", "content": "You are a hotel concierge..." },
    {
      "role": "user",
      "content": "Context: [...]\nQuestion: What time is check-in?"
    }
  ],
  "max_tokens": 2048,
  "temperature": 0.7
}
```

**Response:**

```json
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "Check-in is at 3:00 PM..."
      }
    }
  ],
  "usage": { "total_tokens": 150 }
}
```

**Cost:** $0 (free model)

---

### Pinecone Vector Search API

**Upsert Request:**

```python
index.upsert(
    vectors=[
        ("id1", [0.1, 0.2, ...], {"text": "..."}),
        ("id2", [0.3, 0.4, ...], {"text": "..."})
    ],
    namespace="hotel_abc123"
)
```

**Query Request:**

```python
results = index.query(
    vector=[0.235, -0.120, ...],  # Query embedding
    namespace="hotel_abc123",
    top_k=5,
    include_metadata=True
)
```

**Response:**

```python
{
    "matches": [
        {
            "id": "id1",
            "score": 0.89,  # Similarity score (0-1)
            "metadata": {"chunk_text": "...", "source_doc": "..."}
        },
        ...
    ]
}
```

---

### Supabase REST API

**Insert:**

```python
client.table("messages").insert({
    "session_id": "uuid",
    "role": "user",
    "content": "What time is check-in?",
    "sources": []
}).execute()
```

**Query:**

```python
client.table("chat_sessions") \
    .select("*") \
    .eq("user_id", "12345") \
    .execute()
```

---

## 🗄️ Database Schema

### Tables

```sql
-- Hotels
CREATE TABLE hotels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    contact_info TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Documents (metadata only, vectors in Pinecone)
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    document_type TEXT NOT NULL,
    pinecone_namespace TEXT NOT NULL,
    chunk_count INTEGER DEFAULT 0,
    uploaded_at TIMESTAMPTZ DEFAULT NOW()
);

-- Chat sessions
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hotel_id UUID REFERENCES hotels(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    platform TEXT NOT NULL,
    language TEXT DEFAULT 'en',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Messages
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL,  -- 'user', 'assistant', 'system'
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',  -- Document IDs used
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- Performance indexes
CREATE INDEX idx_documents_hotel_id ON documents(hotel_id);
CREATE INDEX idx_chat_sessions_hotel_id ON chat_sessions(hotel_id);
CREATE INDEX idx_chat_sessions_user_id ON chat_sessions(user_id);
CREATE INDEX idx_messages_session_id ON messages(session_id);
CREATE INDEX idx_messages_timestamp ON messages(timestamp);
```

### Data Relationships

```
hotels (1) ──< documents (many)
hotels (1) ──< chat_sessions (many)
chat_sessions (1) ──< messages (many)
```

---

## 🔧 Extending the System

### Add New Document Type

1. **Update enum:**

```python
# models/database.py
class DocumentType(str, Enum):
    FAQ = "faq"
    HOUSE_RULES = "house_rules"
    AMENITIES = "amenities"
    DIRECTIONS = "directions"
    POLICIES = "policies"
    OTHER = "other"
    # Add your custom types here, e.g. MENUS = "menus"
```

2. **Upload documents:**

```python
# upload_docs.py
await upload_document(
    "menu.pdf",
    HOTEL_ID,
    DocumentType.MENUS
)
```

---

### Add New Language

1. **Add greeting:**

```python
# utils/language_detector.py
greetings = {
    "en": "Hello!...",
    "hi": "नमस्ते!..."  # ← NEW (Hindi)
}
```

Language detection is automatic!

---

### Add WhatsApp Support

1. **Create adapter:**

```python
# adapters/whatsapp_bot.py
class WhatsAppBot:
    async def handle_message(self, message):
        result = await chat_service.handle_user_message(
            hotel_id=DEFAULT_HOTEL_ID,
            user_id=message.from_phone,
            message_text=message.text,
            platform=PlatformType.WHATSAPP
        )
```

2. **Core stays unchanged!**

- Same RAG engine
- Same database
- Just new adapter layer

---

### Add Booking Integration

```python
# services/booking_service.py
class BookingService:
    async def create_booking_link(self, hotel_id: str, dates: dict):
        # Generate booking URL
        # Return link to user
```

Integrate in RAG responses:

```python
# In system prompt:
"If user asks about booking, provide this link: {booking_url}"
```

---

## 🚀 Deployment

### Development (Local)

```bash
# Run bot
python -m app.adapters.telegram_bot

# Keep terminal open
# Bot runs while terminal is active
```

---

### Production (Cloud)

#### **Option 1: Railway.app**

1. Create account at railway.app
2. New Project → Deploy from GitHub
3. Add environment variables (.env keys)
4. Add start command: `python -m app.adapters.telegram_bot`
5. Deploy

**Cost:** $5-10/month

---

#### **Option 2: Render.com**

1. Create account at render.com
2. New → Background Worker
3. Connect GitHub repo
4. Build command: `pip install -r requirements.txt`
5. Start command: `python -m app.adapters.telegram_bot`
6. Add environment variables
7. Deploy

**Cost:** Free tier available!

---

#### **Option 3: DigitalOcean/AWS**

```bash
# SSH into server
ssh user@server

# Clone repo
git clone <repo>
cd SUPA/backend

# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env
nano .env
# Add all keys

# Run with systemd or screen
screen -S bot
python -m app.adapters.telegram_bot
# Ctrl+A, D to detach
```

---

### Environment Variables in Production

**Never commit .env to git!**

Add keys in hosting platform:

- Railway: Settings → Variables
- Render: Environment → Environment Variables
- AWS: Parameter Store / Secrets Manager

---

## 📊 Performance & Scaling

### Current Capacity (Free Tiers)

```
Pinecone:
- 100k vectors total
- ~300 vectors per hotel
- = ~333 hotels supported

Supabase:
- 500MB database
- ~1MB per 1,000 conversations
- = 500,000 conversations

OpenAI:
- Pay per use (no limits)
- $0.002/month typical usage

OpenRouter:
- Free models
- Rate limits vary by model
- Generally 1,000+ queries/day
```

---

### Optimization Strategies

#### **1. Caching**

```python
# Cache embeddings for common questions
from functools import lru_cache

@lru_cache(maxsize=1000)
async def cached_embed(text: str):
    return await embedding_service.embed_text(text)
```

#### **2. Batch Processing**

```python
# Already implemented in embed_texts()
# Processes multiple chunks in one API call
embeddings = await embedding_service.embed_texts(chunks)
```

#### **3. Connection Pooling**

```python
# Reuse same client connections
# Already implemented via singletons
```

#### **4. Reduce Dimensions**

```
Current: 384 dimensions
Smaller: 256 dimensions (faster, cheaper, slightly lower quality)
Larger: 768 dimensions (slower, more expensive, higher quality)

384 is the sweet spot for hotel Q&A!
```

---

### Monitoring

```python
# Add logging
import logging
logging.basicConfig(level=logging.INFO)

# Track metrics
- Response time per query
- API call counts
- Error rates
- User satisfaction (thumbs up/down)
```

---

### Scaling Beyond Free Tier

**When you outgrow free tier:**

```
Pinecone: $70/month (1M vectors)
Supabase: $25/month (8GB database)
OpenAI: Pay-as-you-go
OpenRouter: Paid models ($0.001-0.01 per query)

Total: ~$100-150/month for ~1000 hotels
```

---

## 🔍 Debugging Tips

### Bot Not Responding

```bash
# Check logs
python -m app.adapters.telegram_bot

# Test components individually
python -c "from app.config import settings; print(settings.telegram_bot_token[:10])"
python -c "from app.services.supabase_service import supabase_service; import asyncio; print(asyncio.run(supabase_service.list_hotels()))"
```

---

### Wrong Answers

```bash
# Check what's retrieved
# Add to rag.py:
logger.info(f"Retrieved chunks: {context_chunks}")

# Adjust settings:
# config.py
top_k_results: int = 10  # Get more chunks
chunk_size: int = 1000  # Larger chunks
```

---

### Performance Issues

```bash
# Profile code
import cProfile
cProfile.run('asyncio.run(rag_engine.generate_response(...))')

# Check API latencies
# Add timing logs
import time
start = time.time()
# ... operation ...
logger.info(f"Took {time.time() - start}s")
```

---

## 📚 Further Reading

- **Pinecone Docs:** https://docs.pinecone.io
- **OpenAI Docs:** https://platform.openai.com/docs
- **OpenRouter Docs:** https://openrouter.ai/docs
- **Supabase Docs:** https://supabase.com/docs
- **python-telegram-bot:** https://docs.python-telegram-bot.org

---

**Ready to build amazing features!** 🚀
