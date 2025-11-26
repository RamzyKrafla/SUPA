"""
═══════════════════════════════════════════════════════════════════════════════
EMBEDDINGS.PY - OpenAI Embedding Service
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file converts text to vector embeddings using OpenAI's API.
    
    IMPORTANT ARCHITECTURAL NOTE:
    We use TWO different AI services in this project:
    
    1. OPENAI (api.openai.com) - THIS FILE
       └─ For: Embeddings (text → numbers)
       └─ Model: text-embedding-3-small
       └─ API Key: OPENAI_API_KEY
    
    2. OPENROUTER (openrouter.ai) - See rag.py
       └─ For: LLM text generation (answering questions)
       └─ Model: google/gemini-2.5-flash-lite-preview-09-2025
       └─ API Key: OPENROUTER_API_KEY
    
    Why two services?
    - OpenRouter: Has free LLM models ✅ (cheap text generation)
    - OpenRouter: NO embeddings endpoint ❌
    - OpenAI: Has embeddings ✅ (very cheap, $0.00002/1k tokens)
    - OpenAI: LLM expensive ❌ ($0.002/1k tokens)
    
    Solution: Use each for what they're good at!

WHAT ARE EMBEDDINGS:
    Embeddings convert text to numbers that represent meaning:
    
    Text: "hotel check-in"
      ↓ (OpenAI embedding model)
    Vector: [0.234, -0.123, 0.456, ..., 0.789] (384 numbers)
    
    Similar meanings have similar numbers:
    "hotel check-in" → [0.234, -0.123, ...]
    "check in time"  → [0.235, -0.120, ...]  ← Very similar vectors!
    "pizza recipe"   → [0.891, 0.456, ...]   ← Very different vectors!
    
    This enables semantic search:
    - User asks: "arrival time?"
    - System finds: "Check-in is at 3pm"
    - Even though they don't share exact words!

MODEL USED:
    text-embedding-3-small
    - Provider: OpenAI
    - Dimensions: 384 (configurable with this model)
    - Cost: $0.00002 per 1,000 tokens
    - Quality: Excellent
    - Speed: ~100ms per API call
    - Multi-language: Yes

COST ESTIMATE:
    Typical hotel with 5 documents:
    - Initial upload: ~5,000 chunks = ~1M tokens = $0.02 ONE TIME
    - User queries: ~1,000 queries/month = ~100k tokens = $0.002/month
    
    Total monthly cost: ~$0.002 (essentially free!)

HOW IT WORKS:
    1. Your code calls embed_text("Check-in is at 3pm")
    2. Sends HTTP request to api.openai.com
    3. OpenAI runs embedding model
    4. Returns vector [0.234, -0.123, ...]
    5. Your code receives and uses the vector

DEPENDENCIES:
    - openai: Official OpenAI Python library
    - settings: Configuration (API key, model name)

USAGE:
    from app.core.embeddings import embedding_service
    
    # Single text
    embedding = await embedding_service.embed_text("hello")
    # Returns: [0.1, 0.2, ..., 0.9] (384 numbers)
    
    # Batch (more efficient)
    embeddings = await embedding_service.embed_texts(["hello", "world"])
    # Returns: [[0.1, ...], [0.2, ...]]

═══════════════════════════════════════════════════════════════════════════════
"""

# Import OpenAI client library
from openai import OpenAI

# Import type hints for better code documentation
from typing import List

# Import our configuration (contains API keys)
from app.config import settings

# Import logging for debugging and monitoring
import logging

# Set up logger for this file
logger = logging.getLogger(__name__)

class EmbeddingService:
    """
    Service for generating text embeddings using OpenAI's API.
    
    This class handles all text-to-vector conversions for the RAG system.
    It uses OpenAI's embedding API (NOT OpenRouter, which doesn't have embeddings).
    
    ARCHITECTURE NOTE:
        This is separate from the LLM service in rag.py:
        - This file → OpenAI → Embeddings
        - rag.py → OpenRouter → Text generation
        
        Two services, two purposes, two API keys!
    
    RESPONSIBILITIES:
        1. Initialize OpenAI client with API key
        2. Convert single text to embedding vector
        3. Convert multiple texts to embeddings (batch - more efficient)
        4. Provide embeddings to RAG system for search
    
    DESIGN PATTERN:
        Singleton - one instance serves entire application
        All code uses same client (efficient, no repeated initialization)
    
    METHODS OVERVIEW:
        - embed_text(): Single text → vector
        - embed_texts(): Multiple texts → vectors (batch, efficient)
        - embed_query(): Alias for embed_text (semantic clarity)
    """
    
    def __init__(self):
        """
        Initialize OpenAI client for embeddings.
        
        WHAT HAPPENS HERE:
            1. Creates OpenAI client with API key from settings
            2. Uses OpenAI's official endpoint (NOT OpenRouter)
            3. Stores configuration for use in all methods
        
        CRITICAL DISTINCTION:
            This uses OpenAI API directly:
            - API Key: settings.openai_api_key (from OPENAI_API_KEY in .env)
            - Base URL: Default OpenAI endpoint (api.openai.com)
            - NOT base_url="openrouter.ai" (that's only for LLM in rag.py)
        
        WHY OPENAI NOT OPENROUTER:
            OpenRouter does NOT support embeddings endpoint.
            Only OpenAI has the /embeddings API.
        
        CONFIGURATION LOADED:
            - openai_api_key: Your OpenAI API key
            - embedding_model: "text-embedding-3-small"
            - embedding_dimensions: 384 (matches Pinecone)
        
        CALLED WHEN:
            Once, when this module is first imported.
            Client stays initialized for entire application lifetime.
        
        ERROR HANDLING:
            If API key is invalid or missing, Pydantic will raise error
            before this even runs (config.py validation).
        """
        # Create OpenAI client using OFFICIAL OpenAI endpoint
        # IMPORTANT: No base_url specified = uses OpenAI's default
        # This is DIFFERENT from rag.py which specifies base_url for OpenRouter
        self.client = OpenAI(
            api_key=settings.openai_api_key  # ← OpenAI key (NOT openrouter_api_key!)
            # No base_url = uses https://api.openai.com/v1 (OpenAI's official API)
        )
        
        # Store embedding model configuration from settings
        # Model: text-embedding-3-small (OpenAI's latest small embedding model)
        self.model = settings.embedding_model
        
        # Store dimensions for text-embedding-3-small
        # This model supports custom dimensions (256, 384, 512, 768, 1024, 1536, 3072)
        # We use 384 to match your Pinecone index
        self.dimensions = settings.embedding_dimensions
        
        # Log successful initialization
        logger.info(f"OpenAI embedding service initialized with model: {self.model}")
    
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text string.
        
        WHAT IT DOES:
            Sends text to OpenAI API and receives a 384-dimensional vector.
            This vector numerically represents the semantic meaning of the text.
        
        THE PROCESS:
            1. Your code calls this method with text
            2. Method sends HTTP POST to api.openai.com/v1/embeddings
            3. OpenAI runs text-embedding-3-small model
            4. OpenAI returns vector of 384 numbers
            5. Method returns the vector to your code
        
        WHY 384 DIMENSIONS:
            - Matches your Pinecone index (you set it to 384)
            - text-embedding-3-small supports custom dimensions
            - Smaller than default (1536) = faster, cheaper
            - Still very good quality for semantic search
        
        INPUTS:
            text: Any text string
                 Examples:
                 - "Check-in is at 3pm"
                 - "What time is breakfast?"
                 - "الفندق يقع في وسط المدينة" (Arabic)
                 
                 Can be:
                 - Single word
                 - Sentence
                 - Paragraph
                 - Entire document chunk
        
        OUTPUTS:
            List of 384 floating-point numbers:
            [0.234, -0.123, 0.456, ..., 0.789]
            
            Properties:
            - Length: exactly 384
            - Values: between -1 and 1
            - Normalized: vector magnitude = 1
            
            These numbers encode MEANING:
            - Similar texts → similar vectors
            - Different texts → different vectors
        
        EXAMPLE:
            emb1 = await embed_text("hotel reception")
            # [0.234, -0.123, 0.456, ...]
            
            emb2 = await embed_text("front desk")
            # [0.235, -0.120, 0.458, ...]  ← Very similar to emb1!
            
            emb3 = await embed_text("swimming pool")
            # [0.456, 0.789, -0.234, ...]  ← Different from emb1
        
        API CALL DETAILS:
            Endpoint: POST https://api.openai.com/v1/embeddings
            Headers: {"Authorization": "Bearer sk-proj-..."}
            Body: {
                "input": "Check-in is at 3pm",
                "model": "text-embedding-3-small",
                "dimensions": 384
            }
            Response: {
                "data": [{
                    "embedding": [0.234, -0.123, ...],
                    "index": 0
                }],
                "model": "text-embedding-3-small",
                "usage": {"total_tokens": 5}
            }
        
        PERFORMANCE:
            - API call: ~100ms (network latency)
            - Processing: ~50ms (OpenAI's side)
            - Total: ~150ms per embedding
        
        COST:
            - text-embedding-3-small: $0.00002 per 1k tokens
            - "Check-in is at 3pm" = ~5 tokens
            - Cost: ~$0.0000001 (basically free)
        
        ERROR HANDLING:
            Common errors:
            - Invalid API key → AuthenticationError
            - Network timeout → APIConnectionError
            - Rate limit → RateLimitError
            
            All errors are logged and re-raised for calling code to handle.
        
        USED BY:
            - document_processor.py: When uploading documents
            - rag.py: When processing user queries
        """
        try:
            # Call OpenAI embeddings API
            # This sends HTTP request to api.openai.com
            response = self.client.embeddings.create(
                input=text,  # The text to embed
                model=self.model,  # text-embedding-3-small
                dimensions=self.dimensions  # 384 (custom dimension for 3-small)
            )
            
            # Extract embedding vector from API response
            # response.data is a list (usually length 1 for single input)
            # .embedding is the actual vector
            embedding = response.data[0].embedding
            
            # Log success (debug level)
            logger.debug(f"Generated OpenAI embedding for text of length {len(text)} chars")
            
            # Return the embedding vector
            return embedding
            
        except Exception as e:
            # Log any errors that occur
            # Common issues: network problems, invalid API key, rate limits
            logger.error(f"Error generating OpenAI embedding: {e}")
            
            # Re-raise exception so calling code knows something failed
            # Allows proper error handling upstream
            raise
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple text strings in batch.
        
        WHAT IT DOES:
            Sends multiple texts to OpenAI in one API call.
            Much more efficient than calling embed_text() repeatedly.
        
        WHY BATCH:
            Single calls (inefficient):
                for text in texts:
                    emb = await embed_text(text)  # 10 API calls
                # Total: 10 API calls, ~1.5 seconds
            
            Batch call (efficient):
                embs = await embed_texts(texts)  # 1 API call
                # Total: 1 API call, ~200ms (7.5x faster!)
            
            Benefits:
            - Fewer API calls = faster
            - Lower latency overhead
            - Better throughput
            - OpenAI optimizes batch processing
        
        INPUTS:
            texts: List of text strings to embed
                  Example: [
                      "Check-in is at 3pm",
                      "Breakfast served 7-10am",
                      "WiFi password: hotel2024"
                  ]
                  
                  Batch size limits:
                  - Max: 2,048 texts per call (OpenAI limit)
                  - Recommended: 10-100 texts per call
        
        OUTPUTS:
            List of embedding vectors (same order as input):
            [
                [0.234, -0.123, ..., 0.789],  # Embedding for texts[0]
                [0.245, -0.118, ..., 0.795],  # Embedding for texts[1]
                [0.256, -0.115, ..., 0.801]   # Embedding for texts[2]
            ]
            
            Properties:
            - Length: same as input (len(output) == len(input))
            - Each inner list: 384 numbers
            - Order preserved: output[i] is embedding of texts[i]
        
        EXAMPLE USAGE:
            # When uploading a document with 15 chunks
            chunks = ["chunk1", "chunk2", ..., "chunk15"]
            
            embeddings = await embedding_service.embed_texts(chunks)
            # One API call, gets all 15 embeddings
            
            # Now pair them up
            for chunk, embedding in zip(chunks, embeddings):
                # Store in Pinecone
                pinecone.upsert((id, embedding, {"text": chunk}))
        
        API CALL DETAILS:
            Endpoint: POST https://api.openai.com/v1/embeddings
            Body: {
                "input": ["text1", "text2", "text3"],
                "model": "text-embedding-3-small",
                "dimensions": 384
            }
            Response: {
                "data": [
                    {"embedding": [0.234, ...], "index": 0},
                    {"embedding": [0.245, ...], "index": 1},
                    {"embedding": [0.256, ...], "index": 2}
                ]
            }
        
        PERFORMANCE:
            - 10 texts: ~200ms (1 API call)
            - 50 texts: ~500ms (1 API call)
            - 100 texts: ~800ms (1 API call)
            
            Much faster than individual calls!
        
        COST:
            - 100 chunks × ~100 tokens each = 10k tokens
            - Cost: 10k × $0.00002 / 1k = $0.0002
            - Negligible!
        
        ERROR HANDLING:
            Same as embed_text() but for batch.
            If one text in batch fails, entire batch fails.
        
        WHEN USED:
            - document_processor.py when uploading documents
            - Processing all chunks at once (most efficient)
        """
        try:
            # Batch call to OpenAI embeddings API
            # Sends all texts in one HTTP request (efficient!)
            response = self.client.embeddings.create(
                input=texts,  # List of texts to embed
                model=self.model,  # text-embedding-3-small
                dimensions=self.dimensions  # 384
            )
            
            # Extract all embeddings from API response
            # response.data is a list of embedding objects
            # We extract just the .embedding from each
            # List comprehension: [item.embedding for item in response.data]
            embeddings = [item.embedding for item in response.data]
            
            # Log success with batch size
            logger.info(f"Generated OpenAI embeddings for {len(texts)} texts in batch")
            
            # Return list of embeddings
            # embeddings[i] corresponds to texts[i]
            return embeddings
            
        except Exception as e:
            # Log any errors (network, API key, rate limit, etc.)
            logger.error(f"Error generating batch OpenAI embeddings: {e}")
            
            # Re-raise so calling code can handle
            raise
    
    async def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding specifically for a user query.
        
        WHAT IT DOES:
            This is just an alias for embed_text() but makes code more readable.
            When you see embed_query(), you know it's for a user's question.
            When you see embed_text(), you know it's for a document chunk.
        
        WHY A SEPARATE METHOD:
            Code clarity and semantic meaning:
            
            Document processing:
                embedding = await embedding_service.embed_text(chunk)
                # ↑ Clear this is embedding a document chunk
            
            Query processing:
                embedding = await embedding_service.embed_query(user_question)
                # ↑ Clear this is embedding a user's question
            
            Same functionality, different intent!
            
            Future enhancement possibilities:
            - Query expansion (rephrase question for better search)
            - Query optimization (remove filler words)
            - Different embedding model for queries vs documents
        
        INPUTS:
            query: User's search query/question
                  Example: "What time is check-in?"
        
        OUTPUTS:
            Embedding vector: [0.235, -0.120, ..., 0.791] (384 numbers)
        
        EXAMPLE USAGE:
            # In rag.py when user asks question
            query_embedding = await embedding_service.embed_query(
                "What time is breakfast?"
            )
            # Now search Pinecone with this embedding to find relevant docs
        
        WHEN CALLED:
            - rag.py retrieve_context() method
            - For every user message that needs a response
            - Happens in real-time during conversation
        """
        # Simply call embed_text (identical functionality)
        # This is just a semantic alias for code readability
        return await self.embed_text(query)

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of EmbeddingService
# This happens once when this module is first imported
# All other files will import and use this same instance
#
# Why singleton?
# - OpenAI client initialized once (efficient)
# - All code uses same configuration
# - Consistent across entire application
#
# When created:
# - First time any file imports: from app.core.embeddings import embedding_service
# - Happens during application startup
# - Before any user requests
#
# Usage in other files:
#   from app.core.embeddings import embedding_service
#   embedding = await embedding_service.embed_text("hello")
#   embeddings = await embedding_service.embed_texts(["hello", "world"])
embedding_service = EmbeddingService()
