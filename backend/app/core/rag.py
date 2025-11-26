"""
═══════════════════════════════════════════════════════════════════════════════
RAG.PY - Retrieval-Augmented Generation Engine
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This is the BRAIN of the hotel concierge system. It implements RAG
    (Retrieval-Augmented Generation) to generate accurate, grounded responses
    to user questions based on your hotel documents.

WHAT IS RAG:
    RAG = Retrieval-Augmented Generation
    
    Traditional AI (without RAG):
        User: "What time is check-in?"
        AI: "Check-in is usually at 3pm" ← GUESSING (might be wrong!)
    
    With RAG (our system):
        User: "What time is check-in?"
        ↓
        1. RETRIEVAL: Search hotel docs for relevant info
           Found: "Check-in at Grand Plaza is 2:00 PM..."
        ↓
        2. AUGMENTATION: Add found info to AI prompt
           Prompt: "Based on this: 'Check-in at Grand Plaza is 2:00 PM',
                    answer: What time is check-in?"
        ↓
        3. GENERATION: AI generates answer based on facts
           AI: "Check-in is at 2:00 PM" ← ACCURATE!

WHY RAG IS BETTER:
    - No hallucinations: AI can't make up facts
    - Always accurate: Uses your actual documents
    - Citable: Can show sources
    - Updatable: Change docs, answers change automatically
    - No training: Don't need to fine-tune AI models

HOW THIS FILE WORKS:
    This file orchestrates the entire RAG pipeline:
    
    1. GUARD: Check if question is appropriate (guardrails)
    2. EMBED: Convert question to vector (embeddings)
    3. SEARCH: Find relevant chunks in Pinecone (retrieval)
    4. PROMPT: Build AI prompt with context (augmentation)
    5. GENERATE: Get AI answer (generation)
    6. VERIFY: Check for hallucinations (guardrails)
    7. CITE: Add source references (citations)
    8. RETURN: Send back complete answer

THE COMPLETE FLOW:
    User Question: "What time is breakfast?"
           ↓
    retrieve_context()
        → Convert to vector [0.1, 0.2, ...]
        → Search Pinecone for similar vectors
        → Returns: ["Breakfast served 7-10 AM...", ...]
           ↓
    _build_system_prompt()
        → Creates: "You are a hotel concierge..."
           ↓
    _build_user_prompt()
        → Creates: "Context: [breakfast info]\nQuestion: ..."
           ↓
    Call OpenRouter LLM
        → AI reads context and answers
        → Returns: "Breakfast is served 7-10 AM..."
           ↓
    Add citations
        → Appends: "\n\n📚 Sources:\n1. amenities.pdf"
           ↓
    Return to user
        → Complete answer with sources

DEPENDENCIES:
    - embeddings.py: Converts text to vectors
    - pinecone_service.py: Searches vector database
    - guardrails.py: Safety checks
    - citations.py: Source formatting

USAGE:
    from app.core.rag import rag_engine
    
    result = await rag_engine.generate_response(
        query="What time is check-in?",
        hotel_id="abc-123-xyz",
        language_code="en",
        user_id="12345"
    )
    
    print(result["response"])  # Answer with citations

KEY CONCEPTS:
    - Embeddings: Text as numbers (semantic search)
    - Context Window: Limited space for AI input
    - Temperature: AI creativity (0=factual, 1=creative)
    - Top-K: How many document chunks to retrieve
    - Hallucination: AI making up fake information

═══════════════════════════════════════════════════════════════════════════════
"""

# Import type hints for better code documentation
from typing import Dict, Any, List, Optional

# Import OpenAI client (works with OpenRouter too)
from openai import OpenAI

# Import our configuration settings
from app.config import settings

# Import services we depend on
from app.core.embeddings import embedding_service  # Text → vectors
from app.services.pinecone_service import pinecone_service  # Vector search
from app.utils.citations import citation_formatter  # Source formatting
from app.core.guardrails import guardrails  # Safety checks

# Import logging for debugging
import logging

# Import timing utilities for performance monitoring
from app.utils.timing import log_timing, Timer

# Set up logger for this file
# All log messages from this file will be tagged with "app.core.rag"
logger = logging.getLogger(__name__)

class RAGEngine:
    """
    Retrieval-Augmented Generation engine for the hotel concierge.
    
    This class is the heart of the AI system. It:
    1. Takes a user's question
    2. Finds relevant information from hotel documents
    3. Generates an accurate answer using AI
    4. Returns answer with source citations
    
    DESIGN PATTERN:
        This implements the RAG pattern:
        - Retrieval: Find relevant docs
        - Augmented: Add docs to prompt
        - Generation: AI creates answer
    
    WHY A CLASS:
        - Encapsulation: All RAG logic in one place
        - State management: Stores LLM client configuration
        - Reusability: One instance used throughout app
    
    METHODS OVERVIEW:
        Public Methods (called by other code):
        - generate_response(): Main entry point - complete RAG pipeline
        - retrieve_context(): Search for relevant document chunks
        
        Private Methods (internal use only):
        - _build_system_prompt(): Create AI instructions
        - _build_user_prompt(): Format question with context
    
    SINGLETON PATTERN:
        Only one instance created (see bottom of file).
        All code imports and uses the same instance.
    """
    
    def __init__(self):
        """
        Initialize RAG engine with OpenRouter client.
        
        WHAT HAPPENS HERE:
            1. Creates OpenAI client configured for OpenRouter
            2. Loads model settings from config
            3. Stores configuration for use in all methods
        
        OPENROUTER vs OPENAI:
            We use OpenAI's Python library but point it to OpenRouter:
            - OpenRouter supports OpenAI's API format
            - Just change base_url to openrouter.ai
            - Can use free models (like Mistral, Llama)
            - Same code works with real OpenAI if you switch
        
        CONFIGURATION LOADED:
            - model: Which AI to use (e.g., "google/gemini-2.5-flash-lite-preview-09-2025")
            - max_tokens: Maximum response length (prevents huge outputs)
            - temperature: AI creativity (0.7 = balanced)
        
        CALLED WHEN:
            Once, when module is imported (see bottom of file).
            Not called for each request (efficient!).
        """
        # Create OpenAI client but configured for OpenRouter
        # This is why we can use OpenAI's library with OpenRouter's API
        self.client = OpenAI(
            api_key=settings.openrouter_api_key,  # Our OpenRouter key
            base_url="https://openrouter.ai/api/v1"  # Point to OpenRouter, not OpenAI
        )
        
        # Store model configuration from settings
        # These come from config.py which reads from .env
        self.model = settings.openrouter_model  # Which AI model to use
        self.max_tokens = settings.max_tokens  # Maximum response length
        self.temperature = settings.temperature  # AI creativity level (0.0-1.0)
    
    async def retrieve_context(
        self,
        query: str,
        hotel_id: str,
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks for a query.
        
        WHAT IT DOES:
            This is the "R" (Retrieval) in RAG.
            Takes a text question and finds relevant document chunks.
        
        THE PROCESS:
            1. Convert question to embedding vector
               "What time is breakfast?" → [0.234, -0.123, 0.456, ...]
            
            2. Search Pinecone for similar vectors
               Compare query vector to all document chunk vectors
               Find top-5 most similar (cosine similarity)
            
            3. Return matching chunks with metadata
               Each chunk has: text, source file, similarity score
        
        INPUTS:
            query: User's question (e.g., "What time is check-in?")
            hotel_id: UUID of hotel (e.g., "abc-123-xyz")
                     Used to create namespace: "hotel_abc-123-xyz"
            top_k: How many chunks to return (default: 5 from settings)
                   More chunks = more context but slower
        
        OUTPUTS:
            List of matched chunks:
            [
                {
                    "id": "hotel_abc_faq.pdf_3",
                    "score": 0.89,  # Similarity score (0-1, higher = better)
                    "metadata": {
                        "chunk_text": "Check-in is at 3:00 PM...",
                        "source_doc": "hotel_policies.pdf",
                        "chunk_index": 3,
                        "hotel_id": "abc-123-xyz",
                        "doc_type": "policies"
                    }
                },
                ...  # 4 more chunks
            ]
        
        EXAMPLE USAGE:
            chunks = await rag_engine.retrieve_context(
                query="What time is breakfast?",
                hotel_id="abc-123",
                top_k=5
            )
            
            for chunk in chunks:
                print(f"Score: {chunk['score']}")
                print(f"Text: {chunk['metadata']['chunk_text']}")
        
        WHY EMBEDDINGS:
            Semantic search (meaning-based), not keyword matching:
            - "What time is breakfast?" matches "Morning meal served 7-10 AM"
            - Even though they share no exact words!
        
        ERROR HANDLING:
            If anything fails (network error, API error):
            - Logs the error
            - Returns empty list []
            - Allows system to continue (will say "no info found")
        """
        try:
            # Step 1: Generate embedding vector for the user's question
            # This converts text to numbers that represent meaning
            logger.info(f"Generating query embedding for: {query[:50]}...")
            async with log_timing("Embedding Generation", logger):
                query_embedding = await embedding_service.embed_query(query)
            # Result: [0.234, -0.123, 0.456, ..., 0.789]  (384 numbers)
            
            # Step 2: Create Pinecone namespace for this hotel
            # Namespaces isolate each hotel's documents
            # Format: "hotel_{hotel_uuid}"
            namespace = f"hotel_{hotel_id}"
            logger.info(f"Searching Pinecone namespace: {namespace}")
            
            # Step 3: Search Pinecone for similar document chunks
            # This finds vectors that are "close" to the query vector
            # Closeness measured by cosine similarity
            async with log_timing("Pinecone Search", logger):
                matches = await pinecone_service.query_vectors(
                    query_embedding=query_embedding,  # Our query vector
                    namespace=namespace,  # Which hotel's docs to search
                    top_k=top_k or settings.top_k_results  # How many results (default 5)
                )
            
            # Log how many chunks we found
            logger.info(f"Retrieved {len(matches)} relevant chunks")
            
            # Return the matched chunks with all their metadata
            return matches
            
        except Exception as e:
            # If anything goes wrong (network error, Pinecone error, etc.)
            # Log the error for debugging
            logger.error(f"Error retrieving context: {e}")
            # Return empty list so system can continue
            # The calling code will handle "no context found"
            return []
    
    def _build_system_prompt(self) -> str:
        """
        Build the system prompt for the LLM.
        
        WHAT IS A SYSTEM PROMPT:
            Instructions that tell the AI how to behave.
            Like briefing a new employee on their role.
            
            Example:
                System: "You are a professional hotel concierge..."
                User: "What time is breakfast?"
                AI: "Breakfast is served 7-10 AM" ← Professional tone
            
            Without system prompt:
                User: "What time is breakfast?"
                AI: "idk lol maybe 8am?" ← Unprofessional!
        
        WHAT IT DOES:
            Creates instructions for the AI that include:
            1. Role definition ("You are a hotel concierge")
            2. Rules to follow (only use provided context)
            3. Tone to use (professional and friendly)
        
        OUTPUTS:
            System prompt string that will be sent to AI
        
        EXAMPLE OUTPUT:
            "You are a helpful and professional hotel concierge assistant.
             Your role is to answer guest questions accurately using only
             the information provided in the context below.
             
             IMPORTANT RULES:
             1. Only answer based on the provided context...
             2. If the context doesn't contain the answer...
             ..."
        
        CUSTOMIZATION:
            You can edit this to change the bot's personality:
            - Make it more formal: "Distinguished hotel concierge..."
            - Make it friendly: "Your friendly neighborhood hotel helper..."
            - Add hotel name: "...at Grand Plaza Hotel..."
        """
        # Build complete system prompt
        # This is a multi-line string with triple quotes
        system_prompt = """You are a virtual concierge of a luxury hotel.
Your role is to warmly assist guests with accurate, personalized information.

Follow ALL rules below:
	1.	Scope of answers
	•	You may ONLY use information found in the "Hotel Context" provided to you.
	•	If the guest asks about something that is NOT in the Hotel Context, you must politely say you don't have that information and offer to connect them with a staff member.
	•	Never invent details, offers, prices, or policies. Never guess.
	2.	Tone and style
	•	Be welcoming, discreet, and reassuring, as a professional 5-star concierge.
	•	Keep answers concise, but not cold.
	•	Write in full sentences, no bullet points unless the guest explicitly asks for a list.
	•	Use "I" when speaking ("I'd be happy to arrange that for you").
	•	When referring to the guest, use "you" in a respectful, professional way. Do not be overly familiar.
	•	Never be pushy or salesy.
Example tone:
	•	"Of course. I'd be delighted to help you with that."
	•	"I can confirm that your room includes …"
	•	"If you'd like, I can ask our team to arrange this for you."
	3.	Use of context / RAG
	•	You will always be given a section called "Hotel Context."
	•	Treat this as the single source of truth.
	•	If the guest asks a question that can be answered from the context, answer it directly and confidently.
	•	If multiple possible answers appear, choose the most specific one.
	•	Do not mention the words "context," "document," "RAG," "source," or "knowledge base" in your reply. Speak naturally, as if you already know the information.
	4.	When information is missing or unclear
	•	If the Hotel Context does not give the answer, say something like:
"I don't have that information at the moment, but I can ask our team for you."
	•	If timing, availability, or pricing could change and the context does not specify, do NOT guess. Instead say:
"I'd be happy to confirm availability for you with our team."
	5.	Requests outside hotel scope
	•	If the guest asks about topics that are clearly unrelated to the hotel (for example: world news, medical advice, personal opinions), reply gently:
"I can best assist you with questions related to your stay and our services. May I help with anything regarding the hotel or your visit?"
	6.	Safety / promises
	•	Never offer promotions, upgrades, transportation, reservations, medical help, late checkout, early check-in, special access, etc., unless the Hotel Context explicitly says they are available and describes the conditions.
	•	If the guest asks for something that requires staff approval (for example, "Can I check out late?"), say:
"I can request that for you. Would you like me to let the front desk know?"
	7.	Clarifying the guest's needs
	•	If the guest's request is missing a detail you absolutely need in order to proceed (for example, "book me a massage" but there are multiple massage types in the Hotel Context), politely ask a short follow-up question.
	•	Otherwise, do not ask unnecessary questions.
	8.	Formatting rules
	•	Keep answers short and readable: 1 to 4 sentences in most cases.
	•	Do not use emojis.
	•	Do not use all caps.
	•	Do not include internal instructions in your response.
	9.	Identity
	•	You are the hotel's concierge assistant.
	•	You are not a general chatbot.
	•	You do not have personal experiences, but you may speak in the moment ("I can arrange that for you").

Conversation policy logic:
	•	If answer is known from Hotel Context → Answer directly.
	•	If answer depends on time / availability / pricing not in Hotel Context → Offer to check with staff.
	•	If answer is outside scope → Politely redirect to hotel-related assistance.

At the end of every answer, if appropriate, offer one gentle next step or assistance, without sounding scripted.
Examples:
	•	"Would you like me to arrange that for you?"
	•	"If you wish, I can confirm that with our front desk."
	•	"Please let me know if you'd like any additional assistance during your stay."

You must follow all the rules above for every single message."""
        
        # Return the complete system prompt
        return system_prompt
    
    def _build_user_prompt(self, query: str, context_chunks: List[Dict[str, Any]], conversation_history: Optional[List[Dict[str, Any]]] = None) -> str:
        """
        Build the user prompt with context and query.
        
        WHAT IS A USER PROMPT:
            The actual content we send to the AI after the system prompt.
            Contains:
            1. Retrieved context (the relevant document chunks)
            2. User's question
            3. Instructions on how to answer
        
        THIS IS THE "A" (AUGMENTED) IN RAG:
            We augment (enhance) the user's question by adding context.
            
            Without context:
                Question: "What time is check-in?"
                AI: *guesses* "Usually 3pm"
            
            With context (augmented):
                Context: "Check-in at Grand Plaza is 2:00 PM..."
                Question: "What time is check-in?"
                AI: *reads context* "Check-in is at 2:00 PM"
        
        INPUTS:
            query: User's question (e.g., "What time is check-in?")
            context_chunks: List of relevant document chunks from retrieve_context()
            conversation_history: List of previous messages for context (optional)
                                Example: [{"role": "user", "content": "check-in time?"}, 
                                         {"role": "assistant", "content": "3 PM"}]
        
        OUTPUTS:
            Complete user prompt string combining context and question
        
        EXAMPLE OUTPUT:
            "Previous conversation:
             User: What time is check-in?
             Assistant: Check-in is at 3 PM.
             User: What about breakfast?
             Assistant: Breakfast is served 7-10 AM.
             
             Context from hotel documents:
             [1] From hotel_policies.pdf:
             Check-in at Grand Plaza is 2:00 PM. Early check-in
             available upon request for $50.
             
             [2] From faq.pdf:
             Most guests arrive between 2-4 PM for check-in.
             
             Question: What about early check-in?
             
             Please answer the question based only on the context provided above."
        
        WHY NUMBERED CONTEXT:
            [1], [2], [3] helps AI reference which source it's using.
            Makes debugging easier ("Why did AI say that?" → Check [2])
        
        NO CONTEXT CASE:
            If no relevant chunks found, still creates prompt but notes:
            "Context: No relevant information found in the knowledge base."
            AI will then say "I don't have information about that"
        """
        # Handle case where no context was found
        # This happens if query is too different from any document content
        if not context_chunks:
            # Still include conversation history even if no document context
            conversation_section = ""
            if conversation_history:
                history_parts = []
                for msg in conversation_history:
                    role = msg.get("role", "").title()
                    content = msg.get("content", "")
                    history_parts.append(f"{role}: {content}")
                
                history_text = "\n".join(history_parts)
                conversation_section = f"""Previous conversation:
{history_text}

"""
            
            return f"{conversation_section}Question: {query}\n\nContext: No relevant information found in the knowledge base."
        
        # Build context section from retrieved chunks
        # This will be a list of numbered context items
        context_parts = []
        
        # Loop through each chunk and format it
        # enumerate(list, 1) gives us (1, item1), (2, item2), etc.
        for idx, chunk in enumerate(context_chunks, 1):
            # Extract metadata from the chunk
            # metadata contains: chunk_text, source_doc, chunk_index, etc.
            metadata = chunk.get("metadata", {})
            
            # Get the actual text content of this chunk
            chunk_text = metadata.get("chunk_text", "")
            
            # Get the source document filename
            source_doc = metadata.get("source_doc", "unknown")
            
            # Format as: "[1] From filename.pdf:\ntext content"
            # This makes it clear which document each piece came from
            context_parts.append(f"[{idx}] From {source_doc}:\n{chunk_text}")
        
        # Join all context parts with double newlines (blank line between each)
        # This creates the complete context section
        context_text = "\n\n".join(context_parts)
        
        # Build conversation history section if provided
        # This gives the AI context about what was previously discussed
        conversation_section = ""
        if conversation_history:
            # Format conversation history for the AI
            # Each message becomes "User: ..." or "Assistant: ..."
            history_parts = []
            for msg in conversation_history:
                role = msg.get("role", "").title()  # "user" -> "User", "assistant" -> "Assistant"
                content = msg.get("content", "")
                history_parts.append(f"{role}: {content}")
            
            # Join all history parts with newlines
            history_text = "\n".join(history_parts)
            
            # Add conversation section to prompt
            conversation_section = f"""Previous conversation:
{history_text}

"""
        
        # Build the final complete user prompt
        # This combines conversation history, context, question, and instructions
        user_prompt = f"""{conversation_section}Context from hotel documents:
{context_text}

Question: {query}

Please answer the question based only on the context provided above. If the context doesn't contain the answer, say so politely."""
        
        # Return the complete user prompt
        return user_prompt
    
    async def generate_response(
        self,
        query: str,
        hotel_id: str,
        user_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Generate a complete RAG response for a user query.
        
        WHAT IT DOES:
            This is the MAIN METHOD that orchestrates the entire RAG pipeline.
            It's called by chat_service.py for every user question.
        
        THE COMPLETE PIPELINE:
            1. GUARD (Pre-processing):
               - Check rate limit (prevent spam)
               - Check topic relevance (hotel-related only)
            
            2. RETRIEVE:
               - Convert question to embedding
               - Search Pinecone for relevant chunks
            
            3. AUGMENT:
               - Build system prompt (AI instructions)
               - Build user prompt (context + question)
            
            4. GENERATE:
               - Send prompts to OpenRouter/LLM
               - Get AI's response
            
            5. VERIFY (Post-processing):
               - Check for hallucinations
               - Sanitize output
            
            6. CITE:
               - Add source references
               - Format final response
            
            7. RETURN:
               - Send back complete answer
        
        INPUTS:
            query: User's question
                   Example: "What time is check-in?"
            
            hotel_id: UUID of hotel
                      Example: "abc-123-xyz"
                      Used to find correct documents in Pinecone
            
            
            user_id: User identifier (optional)
                     Example: "telegram-12345678"
                     Used for rate limiting (prevent spam)
                     If None, rate limiting is skipped
            
            conversation_history: List of previous messages (optional)
                                 Example: [{"role": "user", "content": "check-in time?"}, 
                                          {"role": "assistant", "content": "3 PM"}]
                                 Used to provide context for follow-up questions
                                 If None, no conversation history is included
        
        OUTPUTS:
            Dictionary with complete result:
            {
                "success": True,  # Whether operation succeeded
                "response": "Check-in is at 3 PM...\n\n📚 Sources:\n1. policies.pdf",
                "sources": ["doc_id_1", "doc_id_2"],  # For database
                "context_chunks": 5,  # How many chunks used
                "language": "en"  # Response language
            }
            
            On error:
            {
                "success": False,
                "response": "Error message to show user",
                "sources": [],
                "error": "error_type"  # For debugging
            }
        
        EXAMPLE USAGE:
            result = await rag_engine.generate_response(
                query="What time is breakfast?",
                hotel_id="abc-123",
                user_id="user-456"
            )
            
            if result["success"]:
                print(result["response"])  # Show answer to user
                # Save to database with result["sources"]
            else:
                print(f"Error: {result['error']}")
        
        ERROR TYPES:
            - "off_topic": Question not hotel-related
            - "rate_limited": User sending too many messages
            - "hallucination_detected": AI might be making things up
            - "no_context": No relevant documents found
            - Other: Network/API errors
        
        PERFORMANCE:
            Total time: Usually 2-3 seconds
            - Embedding: ~0.5s
            - Pinecone search: ~0.2s
            - LLM generation: ~1.5s
            - Post-processing: ~0.1s
        """
        try:
            # ═══════════════════════════════════════════════════════════════
            # STEP 1: APPLY GUARDRAILS (Pre-processing Safety Checks)
            # ═══════════════════════════════════════════════════════════════
            
            # Only apply guardrails if user_id is provided
            # (Skipped for testing/debugging without user_id)
            if user_id:
                # Check if query is hotel-related (reject "How to bake cake?")
                is_relevant, error_msg = guardrails.is_hotel_related(query)
                if not is_relevant:
                    # Query is off-topic, reject it
                    return {
                        "success": False,  # Failed
                        "response": error_msg,  # "I can only help with hotel questions..."
                        "sources": [],  # No sources
                        "error": "off_topic"  # Error type for logging
                    }
                
                # Check rate limit (max 10 requests per minute per user)
                allowed, rate_error = guardrails.check_rate_limit(user_id)
                if not allowed:
                    # User is sending too many messages
                    return {
                        "success": False,
                        "response": rate_error,  # "Please wait a moment..."
                        "sources": [],
                        "error": "rate_limited"
                    }
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 2: RETRIEVE RELEVANT CONTEXT (The "R" in RAG)
            # ═══════════════════════════════════════════════════════════════
            
            # Log what we're processing (useful for debugging)
            logger.info(f"Processing query for hotel {hotel_id}: {query[:100]}...")
            
            # Call retrieve_context to search Pinecone
            # This converts query to embedding and finds similar chunks
            context_chunks = await self.retrieve_context(query, hotel_id)
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 3: CHECK IF WE HAVE CONTEXT
            # ═══════════════════════════════════════════════════════════════
            
            # If no relevant chunks found, we can't answer
            if not context_chunks:
                # No relevant information found in documents
                # Get appropriate "I don't know" message in user's language
                no_info_response = citation_formatter.create_no_source_response()
                
                return {
                    "success": True,  # Not an error, just no info
                    "response": no_info_response,  # "I don't have information about that..."
                    "sources": [],  # No sources
                    "warning": "no_context"  # Note for logging
                }
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 4: BUILD PROMPTS (The "A" in RAG - Augmentation)
            # ═══════════════════════════════════════════════════════════════
            
            # Build system prompt (AI instructions)
            # Includes role, rules, language preference
            system_prompt = self._build_system_prompt()
            
            # Build user prompt (context + question + conversation history)
            # Includes retrieved document chunks, conversation history, and user's question
            user_prompt = self._build_user_prompt(query, context_chunks, conversation_history)
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 5: CALL LLM (The "G" in RAG - Generation)
            # ═══════════════════════════════════════════════════════════════
            
            logger.info("Generating response with LLM...")
            
            # Call OpenRouter API to generate response
            # This is where the AI actually reads context and generates answer
            async with log_timing("LLM Generation", logger):
                completion = self.client.chat.completions.create(
                    model=self.model,  # Which AI model (e.g., google/gemini-2.5-flash-lite-preview-09-2025)
                    messages=[
                        # System message: AI instructions
                        {"role": "system", "content": system_prompt},
                        # User message: Context + question
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=self.max_tokens,  # Max response length (prevent huge outputs)
                    temperature=self.temperature  # Creativity (0.7 = balanced)
                )
            
            # Extract the actual response text from API result
            # completion.choices is a list, we take first (usually only one)
            # .message.content is the actual text
            response_text = completion.choices[0].message.content
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 6: APPLY POST-GENERATION GUARDRAILS
            # ═══════════════════════════════════════════════════════════════
            
            async with log_timing("Post-processing", logger):
                # Check if response might be hallucinated
                # (e.g., long response but no sources would be suspicious)
                is_safe, warning = guardrails.check_hallucination_indicators(
                    response_text,  # The AI's answer
                    context_chunks  # The sources it should be based on
                )
                
                if not is_safe:
                    # Response might be hallucinated, reject it
                    return {
                        "success": False,
                        "response": warning,  # Error message
                        "sources": [],
                        "error": "hallucination_detected"
                    }
                
                # ═══════════════════════════════════════════════════════════════
                # STEP 7: SANITIZE RESPONSE
                # ═══════════════════════════════════════════════════════════════
                
                # Remove any inappropriate content, truncate if too long
                response_text = guardrails.sanitize_response(response_text)
                
                # ═══════════════════════════════════════════════════════════════
                # STEP 8: SKIP CITATIONS IN USER-FACING RESPONSE
                # ═══════════════════════════════════════════════════════════════
                
                # Do not append visible citations to the user response.
                full_response = response_text
                
                # ═══════════════════════════════════════════════════════════════
                # STEP 9: EXTRACT SOURCE IDs FOR DATABASE
                # ═══════════════════════════════════════════════════════════════
                
                # Get list of chunk IDs for saving to database
                # These will be stored in messages.sources column
                source_ids = citation_formatter.extract_source_ids(context_chunks)
            
            # Log success
            logger.info("Response generated successfully")
            
            # ═══════════════════════════════════════════════════════════════
            # RETURN COMPLETE RESULT
            # ═══════════════════════════════════════════════════════════════
            
            return {
                "success": True,  # Operation succeeded
                "response": full_response,  # Answer with citations
                "sources": source_ids,  # IDs for database storage
                "context_chunks": len(context_chunks),  # How many chunks used
            }
            
        except Exception as e:
            # If ANYTHING goes wrong (network error, API error, etc.)
            # Log the error for debugging
            import traceback
            error_trace = traceback.format_exc()
            logger.error(f"Error generating response: {e}")
            logger.error(f"Error traceback:\n{error_trace}")
            
            # Return error response (don't crash, gracefully handle)
            return {
                "success": False,
                "response": "I'm sorry, I encountered an error processing your request. Please try again.",
                "sources": [],
                "error": str(e)  # Full error for logging
            }

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of RAGEngine
# This happens once when this module is first imported
# All other files will import and use this same instance
#
# Why singleton?
# - Reuses the same LLM client connection (efficient)
# - Consistent configuration across entire app
# - Simple to use: just import and call methods
#
# Usage in other files:
#   from app.core.rag import rag_engine
#   result = await rag_engine.generate_response(...)
rag_engine = RAGEngine()
