# 🏨 AI Hotel Concierge - RAG-Powered Telegram Bot

_Last verified/synced with codebase: 25 October 2025_

An intelligent hotel concierge system that answers guest questions using Retrieval-Augmented Generation (RAG). Provides accurate, cited answers in multiple languages via Telegram.

---

## 🎯 What This Does

This bot allows hotel guests to ask questions via Telegram and receive accurate answers based on your hotel's documents (FAQs, house rules, amenities info, policies, etc.).

**Example Conversation:**

```
Guest: "What time is check-in?"
Bot: "Check-in is at 3:00 PM. Early check-in may be available upon request."

# Sources for every answer are tracked and can optionally be displayed, e.g.:
# 📚 Sources:
# 1. hotel_policies.pdf (policies)

Guest: "ما هي مواعيد الإفطار؟" (Arabic)
Bot: "الإفطار يُقدم من الساعة 7:00 صباحاً حتى 10:00 صباحاً في المطعم الرئيسي."
# Sources can be shown to user or not, depending on configuration/code changes.
# 📚 Sources:
# 1. amenities.pdf (amenities)
```

---

## ✨ Key Features

- ✅ **Multi-language support** - Auto-detects user's language (Arabic, Spanish, French, German, etc.)
  _Note: Language detection is performed automatically for each message, but there is no standalone `language_detector.py` utility in this codebase as of October 2025. Functionality may be integrated or handled inline. Extending greetings for new languages is illustrated as a roadmap/future task._
- ✅ **Citation tracking** - Tracks sources for every answer (citations can be included in user responses if you wish; by default, they are stored for internal use but not visibly shown)
- ✅ **Hallucination prevention** - Only answers from your documents, never makes things up
- ✅ **Rate limiting** - Prevents spam and abuse
- ✅ **Conversation history** - Tracks all guest interactions in database
- ✅ **Semantic search** - Finds relevant info even if exact words don't match
- ✅ **Cost-effective** - ~$0.002/month using free tier services

---

## 🏗️ How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                    USER (Telegram)                          │
│            "What time is check-in?"                         │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│               TELEGRAM BOT                                   │
│          Receives & sends messages                          │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│             CHAT SERVICE                                     │
│    Manages sessions & conversation history                  │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────┐
│              RAG ENGINE                                      │
│  1. Convert question to vector (OpenAI embeddings)         │
│  2. Search documents (Pinecone vector DB)                   │
│  3. Generate answer (OpenRouter LLM)                        │
│  4. Add citations                                           │
└─────┬──────────┬──────────────┬─────────────────┬──────────┘
      │          │              │                 │
      ▼          ▼              ▼                 ▼
┌─────────┐ ┌─────────┐  ┌──────────┐     ┌──────────┐
│ OpenAI  │ │Pinecone │  │OpenRouter│     │ Supabase │
│(Embeds) │ │(Search) │  │  (LLM)   │     │   (DB)   │
└─────────┘ └─────────┘  └──────────┘     └──────────┘
```

**The Process:**

1. User sends question via Telegram
2. Bot converts question to vector embedding (OpenAI)
3. Searches Pinecone for relevant document chunks (semantic similarity)
4. Sends chunks + question to AI (OpenRouter LLM)
5. AI generates answer based only on provided chunks
6. Bot adds source citations and sends back to user
7. Conversation saved in Supabase database

---

## 🚀 Quick Start

### Prerequisites

You need accounts for these free-tier services:

| Service        | Purpose                   | Cost       | Get It                                                      |
| -------------- | ------------------------- | ---------- | ----------------------------------------------------------- |
| **OpenAI**     | Embeddings (text→vectors) | ~$0.002/mo | [platform.openai.com](https://platform.openai.com/api-keys) |
| **OpenRouter** | LLM responses             | Free tier  | [openrouter.ai](https://openrouter.ai/keys)                 |
| **Telegram**   | Bot interface             | Free       | @BotFather on Telegram                                      |
| **Pinecone**   | Vector database           | Free tier  | [pinecone.io](https://pinecone.io)                          |
| **Supabase**   | PostgreSQL database       | Free tier  | [supabase.com](https://supabase.com)                        |

### Installation

```bash
# 1. Clone/navigate to project
cd /Users/rkr/Desktop/SUPA

# 2. Create virtual environment
cd backend
python3 -m venv venv
source venv/bin/activate  # Mac/Linux
# OR: venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file with your API keys (see SETUP_GUIDE.md)
touch .env
# Edit .env and add your keys

# 5. Set up Supabase database (see SETUP_GUIDE.md)
# Run SQL to create tables

# 6. Upload your hotel documents
python upload_docs.py

# 7. Start the bot
python -m app.adapters.telegram_bot
```

---

## 📁 Project Structure

```
SUPA/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   │   └── telegram_bot.py       # Telegram interface
│   │   ├── core/
│   │   │   ├── embeddings.py         # OpenAI embeddings
│   │   │   ├── guardrails.py         # Safety checks
│   │   │   └── rag.py                # RAG engine (OpenRouter LLM)
│   │   ├── models/
│   │   │   └── database.py           # Database schemas
│   │   ├── services/
│   │   │   ├── chat_service.py       # Conversation management
│   │   │   ├── document_processor.py # Document upload pipeline
│   │   │   ├── pinecone_service.py   # Vector operations
│   │   │   └── supabase_service.py   # Database operations
│   │   ├── utils/
│   │   │   ├── citations.py          # Source formatting
│   │   │   └── (language_detector.py not present: multi-language detection occurs via inline/integrated methods, see tech notes)*
│   │   ├── config.py                 # Configuration
│   │   └── main.py                   # [Future] FastAPI entry point (currently just launches the Telegram bot)
│   ├── .env                          # Your API keys (create this)
│   ├── requirements.txt              # Python dependencies
│   └── upload_docs.py                # Document upload script
├── data/
│   └── hotel_docs/                   # Put your PDFs here
├── README.md                         # This file
├── SETUP_GUIDE.md                    # Complete setup instructions
└── TECHNICAL_OVERVIEW.md             # Technical documentation
```

> _Roadmap features: WhatsApp Business, web chat integration, admin dashboard, analytics, and multiple hotel support are not implemented yet. See Phase 2/3 below._

---

## 🔧 Technology Stack

### AI & Embeddings

- **OpenAI** - text-embedding-3-small (384 dimensions) for semantic search
- **OpenRouter** - meta-llama/llama-3.3-8b-instruct (free tier) for text generation

### Databases

- **Pinecone** - Vector database for semantic search (384 dimensions, cosine metric)
- **Supabase** - PostgreSQL for structured data (sessions, messages, hotels)

### Bot Framework

- **python-telegram-bot** - Telegram API wrapper (polling mode)

### Document Processing

- **LangChain** - Text chunking and splitting
- **PyPDF2** - PDF text extraction
- **python-docx** - Word document extraction

---

## 📖 Documentation

- **[SETUP_GUIDE.md](SETUP_GUIDE.md)** - Complete setup instructions, API keys, database setup, troubleshooting
- **[TECHNICAL_OVERVIEW.md](TECHNICAL_OVERVIEW.md)** - Architecture details, code structure, extending the system

---

## 💡 Key Design Decisions

### Why Two AI Services?

**OpenAI (for embeddings only):**

- Has embeddings API
- Very cheap: $0.00002 per 1k tokens
- High quality semantic search

**OpenRouter (for LLM only):**

- Has free LLM models
- No embeddings API
- Saves money on text generation

**Result:** Best of both worlds = ~$0.002/month total!

### Why 384 Dimensions?

- **Smaller** than default 1536 (cheaper storage, faster search)
- **Sufficient** quality for hotel Q&A
- **text-embedding-3-small** supports configurable dimensions
- **Perfect balance** of cost vs. performance

### Why Two Databases?

**Pinecone (vectors):**

- Specialized for similarity search
- Fast cosine similarity
- Not good for structured data

**Supabase (structured data):**

- Specialized for SQL queries
- Good for relations and filtering
- Not good for vector search

**Together:** Each does what it's best at!

---

## 🧪 Testing Your Bot

```bash
# 1. Start the bot
python -m app.adapters.telegram_bot

# 2. Open Telegram and search for your bot

# 3. Send /start

# 4. Try questions:
"What time is check-in?"
"Tell me about breakfast"
"¿Qué servicios tienen?" (Spanish)
"ما هي قواعد الفندق؟" (Arabic)
```

---

## 🚨 Common Issues

### Bot doesn't start

- ✅ Check .env file exists and has all keys
- ✅ Verify virtual environment is activated
- ✅ Run `pip install -r requirements.txt`

### "Invalid token" error

- ✅ Check TELEGRAM_BOT_TOKEN in .env
- ✅ Get new token from @BotFather if needed

### "Index not found" (Pinecone)

- ✅ Create index named `hotel-rag-index`
- ✅ Set dimensions to **384** (not 1024!)
- ✅ Set metric to `cosine`

### Bot gives "no information" responses

- ✅ Upload documents: `python upload_docs.py`
- ✅ Check Pinecone dashboard for vectors
- ✅ Verify hotel ID matches in code and database

See **[SETUP_GUIDE.md](SETUP_GUIDE.md)** for detailed troubleshooting.

---

## 🎯 Next Steps

### Phase 1: Launch ✅

- [x] Core RAG system
- [x] Telegram bot
- [x] Multi-language support
- [x] Document upload

### Phase 2: Booking Integration

- [ ] Add booking links (roadmap)
- [ ] Integrate pricing API (roadmap)
- [ ] Implement upsell features (roadmap)
- [ ] Add WhatsApp Business (planned/future)

### Phase 3: Production Deployment

- [ ] Deploy to Railway/Render
- [ ] Add admin dashboard (future/roadmap)
- [ ] Analytics and monitoring (future/roadmap)
- [ ] Multiple hotel support (future/roadmap)

---

## 📝 Cost Breakdown

```
Monthly Operating Costs:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OpenAI (embeddings):     $0.002
OpenRouter (free LLM):   $0.000
Telegram:                $0.000
Pinecone (free tier):    $0.000
Supabase (free tier):    $0.000
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOTAL:                   ~$0.002/month

Essentially FREE! 🎉
```

**Free Tier Limits:**

- Pinecone: 100k vectors (enough for ~333 hotels)
- Supabase: 500MB database (500k+ conversations)
- OpenRouter: Free models with reasonable rate limits

---

## 🤝 Support

For detailed help:

1. Check [SETUP_GUIDE.md](SETUP_GUIDE.md) for setup issues
2. Check [TECHNICAL_OVERVIEW.md](TECHNICAL_OVERVIEW.md) for code questions
3. Review inline code comments (every file is heavily documented)

---

## 📄 License

This project is for educational and commercial use.

---

**Built for low-budget hotels to provide 5-star AI assistance** ❤️
