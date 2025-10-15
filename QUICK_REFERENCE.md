# ⚡ Quick Reference Guide

Common tasks and commands for the hotel concierge bot.

---

## 🚀 Starting the Bot

```bash
cd /Users/rkr/Desktop/SUPA/backend
source venv/bin/activate
python -m app.main
```

---

## 📄 Uploading Documents

```bash
cd /Users/rkr/Desktop/SUPA/backend
source venv/bin/activate
python upload_docs.py
```

---

## 🔧 Common Code Patterns

### Accessing Configuration

```python
from app.config import settings

# Get any setting
api_key = settings.openrouter_api_key
model = settings.openrouter_model
```

### Database Operations

```python
from app.services.supabase_service import supabase_service

# Create hotel
hotel = await supabase_service.create_hotel(HotelCreate(
    name="My Hotel",
    location="Cairo"
))

# Get hotel
hotel = await supabase_service.get_hotel(hotel_id)

# Create session
session = await supabase_service.get_or_create_session(
    hotel_id="...",
    user_id="...",
    platform="telegram"
)
```

### Vector Operations

```python
from app.services.pinecone_service import pinecone_service

# Search for similar content
results = await pinecone_service.query_vectors(
    query_embedding=[0.1, 0.2, ...],
    namespace="hotel_123",
    top_k=5
)
```

### Get Embeddings

```python
from app.core.embeddings import embedding_service

# Convert text to vector
embedding = await embedding_service.embed_text("Check-in time")
# Returns: [0.1, 0.2, ..., 0.9]  (1024 numbers)
```

### RAG Engine

```python
from app.core.rag import rag_engine

# Generate answer
result = await rag_engine.generate_response(
    query="What time is breakfast?",
    hotel_id="hotel-uuid",
    language_code="en",
    user_id="12345"
)

print(result["response"])  # AI's answer with citations
```

---

## 🗄️ Database Quick Queries

### In Supabase SQL Editor

```sql
-- Get all hotels
SELECT * FROM hotels;

-- Get hotel ID
SELECT id, name FROM hotels;

-- Count documents per hotel
SELECT hotel_id, COUNT(*)
FROM documents
GROUP BY hotel_id;

-- See recent chat sessions
SELECT * FROM chat_sessions
ORDER BY created_at DESC
LIMIT 10;

-- See messages for a session
SELECT role, content, timestamp
FROM messages
WHERE session_id = 'session-uuid'
ORDER BY timestamp;

-- Delete all data for a hotel
DELETE FROM hotels WHERE id = 'hotel-uuid';
-- (CASCADE will delete related documents, sessions, messages)
```

---

## 🧪 Testing Commands

### Test embeddings

```python
from app.core.embeddings import embedding_service
import asyncio

async def test():
    result = await embedding_service.embed_text("test")
    print(f"Embedding dimensions: {len(result)}")
    print(f"First 5 values: {result[:5]}")

asyncio.run(test())
```

### Test Pinecone connection

```python
from app.services.pinecone_service import pinecone_service
import asyncio

async def test():
    stats = await pinecone_service.get_index_stats()
    print(stats)

asyncio.run(test())
```

### Test Supabase connection

```python
from app.services.supabase_service import supabase_service
import asyncio

async def test():
    hotels = await supabase_service.list_hotels()
    print(f"Found {len(hotels)} hotels")
    for hotel in hotels:
        print(f"- {hotel['name']}")

asyncio.run(test())
```

---

## 📝 Environment Variables Reference

```bash
# Required
TELEGRAM_BOT_TOKEN=your_token
OPENROUTER_API_KEY=your_key
PINECONE_API_KEY=your_key
PINECONE_ENVIRONMENT=us-east-1
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=your_anon_key
SUPABASE_SERVICE_KEY=your_service_key

# Optional (have defaults)
OPENROUTER_MODEL=deepseek/deepseek-chat-v3.1:free
EMBEDDING_MODEL=llama-text-embed-v2
EMBEDDING_DIMENSIONS=1024
PINECONE_INDEX_NAME=hotel-rag-index
ENVIRONMENT=development
LOG_LEVEL=INFO
MAX_TOKENS=2048
TEMPERATURE=0.7
CHUNK_SIZE=500
CHUNK_OVERLAP=50
TOP_K_RESULTS=5
```

---

## 🐛 Quick Debugging

### Check if bot is configured

```bash
cd backend
python -c "from app.config import settings; print(settings.telegram_bot_token[:10])"
# Should print first 10 chars of token
```

### Check if Supabase works

```bash
python -c "from app.services.supabase_service import supabase_service; import asyncio; asyncio.run(supabase_service.list_hotels())"
```

### Check if Pinecone works

```bash
python -c "from app.services.pinecone_service import pinecone_service; import asyncio; print(asyncio.run(pinecone_service.get_index_stats()))"
```

### View logs

```python
# Add to any file for debugging
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
```

---

## 📂 File Locations

```
Configuration:      backend/.env
Main entry:         backend/app/main.py
Upload script:      backend/upload_docs.py
Documents folder:   data/hotel_docs/

Key files:
- Config:           backend/app/config.py
- Database:         backend/app/models/database.py
- RAG Engine:       backend/app/core/rag.py
- Telegram Bot:     backend/app/adapters/telegram_bot.py
- Supabase:         backend/app/services/supabase_service.py
- Pinecone:         backend/app/services/pinecone_service.py
```

---

## 🔄 Common Workflows

### Adding a New Hotel

1. Insert in Supabase:

```sql
INSERT INTO hotels (name, location, contact_info)
VALUES ('New Hotel', 'Location', '+123456789')
RETURNING id;
```

2. Copy the returned ID

3. Upload documents with that ID:

```python
# In upload_docs.py
HOTEL_ID = "the-uuid-you-copied"
```

4. Run upload script

### Updating Documents

1. Delete old vectors from Pinecone:

```python
await pinecone_service.delete_namespace(f"hotel_{hotel_id}")
```

2. Delete old document records:

```sql
DELETE FROM documents WHERE hotel_id = 'hotel-uuid';
```

3. Re-upload documents:

```bash
python upload_docs.py
```

### Changing Bot Response Style

Edit the system prompt in `backend/app/core/rag.py`:

```python
def _build_system_prompt(self, language_code: str) -> str:
    system_prompt = f"""You are a [YOUR STYLE HERE] hotel concierge...

    RULES:
    - [YOUR RULES]
    """
    return system_prompt
```

---

## 💡 Tips & Tricks

### Make responses more formal

```python
# In rag.py, change temperature
settings.temperature = 0.3  # More consistent, less creative
```

### Retrieve more context

```python
# In config.py or .env
TOP_K_RESULTS=10  # Get more document chunks (default is 5)
```

### Adjust chunk size

```python
# In config.py or .env
CHUNK_SIZE=1000  # Larger chunks (default is 500)
CHUNK_OVERLAP=100  # More overlap (default is 50)
```

### Test specific queries

```python
# Create test_query.py
from app.core.rag import rag_engine
import asyncio

async def test():
    result = await rag_engine.generate_response(
        query="What time is check-in?",
        hotel_id="your-hotel-id",
        language_code="en",
        user_id="test-user"
    )
    print(result["response"])

asyncio.run(test())
```

---

## 🆘 Emergency Commands

### Stop the bot

```
Ctrl+C
```

### Clear all Pinecone vectors

```python
from app.services.pinecone_service import pinecone_service
import asyncio

async def clear():
    await pinecone_service.delete_namespace("hotel_YOUR_HOTEL_ID")

asyncio.run(clear())
```

### Reset database

```sql
-- In Supabase SQL Editor
TRUNCATE TABLE messages CASCADE;
TRUNCATE TABLE chat_sessions CASCADE;
TRUNCATE TABLE documents CASCADE;
TRUNCATE TABLE hotels CASCADE;
```

---

**Keep this guide handy!** 📌
