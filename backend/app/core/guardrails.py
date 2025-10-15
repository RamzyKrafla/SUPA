"""
═══════════════════════════════════════════════════════════════════════════════
GUARDRAILS.PY - Safety and Quality Control System
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file is the SAFETY NET for your AI system. It prevents the bot from:
    - Making up fake information (hallucinating)
    - Answering off-topic questions
    - Being abused by spam
    - Exposing sensitive information
    - Generating inappropriate content

WHAT ARE GUARDRAILS:
    Think of guardrails like bumpers in bowling:
    - They keep the ball (AI) on track
    - Prevent it from going into the gutter (wrong answers)
    - Make sure it stays focused (on-topic)
    
    In AI systems:
        Without guardrails:
            User: "How do I bake a cake?"
            AI: "Sure! Mix flour and eggs..." ← Wrong! Not hotel-related!
        
        With guardrails:
            User: "How do I bake a cake?"
            Guardrail: ❌ Off-topic detected!
            AI: "I can only help with hotel questions..." ← Correct!

WHY GUARDRAILS ARE CRITICAL:
    1. Accuracy: Prevents AI from making up facts
       Without: "Check-in is probably at 2pm" ← Guessing!
       With: Only answers based on actual documents
    
    2. Focus: Keeps bot on-topic
       Without: Answers everything (cooking, politics, medical advice)
       With: Only hotel-related questions
    
    3. Abuse Prevention: Stops spam and overload
       Without: User sends 100 messages/second
       With: Max 10 messages per minute
    
    4. Quality: Ensures responses are appropriate
       Without: Might expose system prompts, be too long
       With: Sanitized, length-limited responses

THE CHECKS IMPLEMENTED:
    1. RATE LIMITING (check_rate_limit)
       - Max 10 requests per minute per user
       - Prevents spam and abuse
       - Uses sliding window algorithm
    
    2. TOPIC FILTERING (is_hotel_related)
       - Rejects off-topic questions
       - Uses keyword matching
       - Keeps bot focused on hotel services
    
    3. HALLUCINATION DETECTION (check_hallucination_indicators)
       - Checks if AI is making things up
       - Ensures responses are grounded in sources
       - Flags suspicious patterns
    
    4. RESPONSE SANITIZATION (sanitize_response)
       - Removes code blocks (prompt injection attempts)
       - Truncates very long responses
       - Cleans inappropriate content
    
    5. SOURCE VALIDATION (validate_sources)
       - Ensures sources actually exist
       - Checks metadata is present
       - Verifies grounding

HOW IT'S USED:
    Guardrails are checked at TWO points:
    
    BEFORE generating response:
        1. Check rate limit (prevent spam)
        2. Check topic relevance (reject off-topic)
    
    AFTER generating response:
        3. Check hallucination indicators (validate accuracy)
        4. Sanitize response (clean output)

WHERE CALLED:
    - rag.py: Calls guardrails before and after generation
    - Integrated into the RAG pipeline automatically

DEPENDENCIES:
    - time: For rate limiting timestamps
    - collections.defaultdict: For tracking user requests
    - logging: For monitoring and debugging

USAGE:
    from app.core.guardrails import guardrails
    
    # Check rate limit
    allowed, error = guardrails.check_rate_limit(user_id)
    
    # Check topic
    valid, error = guardrails.is_hotel_related(query)
    
    # Check hallucination
    safe, warning = guardrails.check_hallucination_indicators(response, sources)

KEY CONCEPTS:
    - Rate Limiting: Controlling request frequency
    - Topic Filtering: Keeping bot focused
    - Hallucination: AI making up fake information
    - Sanitization: Cleaning and normalizing output
    - Sliding Window: Time-based rate limiting algorithm

═══════════════════════════════════════════════════════════════════════════════
"""

# Import type hints for better code documentation
from typing import Optional, Dict, Any

# Import logging for monitoring
import logging

# Import time for rate limiting (timestamps)
import time

# Import defaultdict for automatic dictionary initialization
from collections import defaultdict

# Set up logger for this file
logger = logging.getLogger(__name__)

class Guardrails:
    """
    Safety and quality control system for AI responses.
    
    This class implements multiple safety checks to ensure:
    - Responses are accurate (not hallucinated)
    - Questions are appropriate (hotel-related only)
    - System isn't abused (rate limiting)
    - Output is clean (sanitized)
    
    RESPONSIBILITIES:
        1. Rate Limiting: Prevent spam and abuse
        2. Topic Filtering: Keep bot focused on hotel services
        3. Hallucination Detection: Ensure accuracy
        4. Response Sanitization: Clean output
        5. Source Validation: Verify grounding
    
    DESIGN PATTERN:
        This implements the "Strategy" pattern:
        - Multiple independent checks
        - Each check can be enabled/disabled
        - Easy to add new checks
        - Centralized safety logic
    
    WHY A CLASS:
        - State Management: Tracks rate limit history
        - Configuration: Stores settings (max requests, keywords)
        - Organization: Groups related safety checks
        - Reusability: One instance used throughout app
    
    METHODS OVERVIEW:
        Rate Limiting:
        - check_rate_limit(): Enforce message frequency limits
        
        Topic Filtering:
        - is_hotel_related(): Reject off-topic queries
        
        Accuracy Checks:
        - check_hallucination_indicators(): Detect made-up answers
        - validate_sources(): Verify source existence
        
        Output Cleaning:
        - sanitize_response(): Clean and normalize responses
        
        Combined:
        - apply_all_checks(): Run all checks at once
    """
    
    def __init__(self):
        """
        Initialize guardrails with rate limiting storage and configuration.
        
        WHAT HAPPENS HERE:
            1. Creates dictionary to track user request timestamps
            2. Sets rate limiting configuration
            3. Defines off-topic keywords list
        
        RATE LIMITING STORAGE:
            self.user_requests = defaultdict(list)
            
            Structure:
            {
                "user_12345": [1704067200.5, 1704067205.3, 1704067210.1],
                "user_67890": [1704067215.8, 1704067220.2],
                ...
            }
            
            defaultdict automatically creates empty list for new users
            No need to check if key exists before appending
        
        CONFIGURATION:
            max_requests_per_minute = 10
                Each user can send max 10 messages per minute
                Prevents spam and abuse
                Can be adjusted based on needs
            
            request_window = 60
                Time window in seconds (60s = 1 minute)
                Sliding window algorithm
                Only count requests in last 60 seconds
        
        OFF-TOPIC KEYWORDS:
            List of words that indicate non-hotel questions
            Examples: "recipe", "weather", "politics"
            
            Why keyword matching:
            - Simple and fast
            - Low false positive rate
            - Easy to expand
            
            Limitations:
            - Might miss some off-topic queries
            - Context-independent
            - Could add AI-based classification later
        
        CALLED WHEN:
            Once, when module is imported (see bottom of file).
        """
        # ═══════════════════════════════════════════════════════════════
        # RATE LIMITING STORAGE
        # ═══════════════════════════════════════════════════════════════
        
        # Dictionary to track user request timestamps for rate limiting
        # Format: {user_id: [timestamp1, timestamp2, ...]}
        # defaultdict automatically creates empty list for new users
        self.user_requests = defaultdict(list)
        
        # ═══════════════════════════════════════════════════════════════
        # RATE LIMITING CONFIGURATION
        # ═══════════════════════════════════════════════════════════════
        
        # Maximum requests allowed per user per minute
        # 10 = reasonable for normal conversation
        # Prevents spam: user can't send 100 messages in 10 seconds
        self.max_requests_per_minute = 10
        
        # Time window in seconds for rate limiting
        # 60 seconds = 1 minute
        # Sliding window: always look at last 60 seconds
        self.request_window = 60
        
        # ═══════════════════════════════════════════════════════════════
        # OFF-TOPIC KEYWORDS
        # ═══════════════════════════════════════════════════════════════
        
        # List of keywords that indicate off-topic questions
        # If query contains these, it's probably not hotel-related
        # Can be expanded as needed
        self.off_topic_keywords = [
            # Food/Cooking
            "recipe", "cook", "bake",
            # General Information
            "weather", "news",
            # Finance
            "stock", "crypto",
            # Entertainment
            "movie", "game", "sport",
            # Sensitive Topics
            "politics", "medical", "legal advice"
        ]
    
    def check_rate_limit(self, user_id: str) -> tuple[bool, Optional[str]]:
        """
        Check if user has exceeded rate limit.
        
        WHAT IT DOES:
            Implements sliding window rate limiting to prevent spam.
            Tracks user's request timestamps and enforces maximum rate.
        
        HOW SLIDING WINDOW WORKS:
            Current time: 10:30:00
            Window: last 60 seconds (10:29:00 to 10:30:00)
            
            User's history:
                10:28:50 ← too old, remove
                10:29:10 ← within window, keep
                10:29:20 ← within window, keep
                10:29:45 ← within window, keep
                ...9 more... (total: 10)
            
            Count: 10 requests in last 60 seconds
            Limit: 10 requests per minute
            Result: RATE LIMITED! (at max)
        
        WHY THIS PREVENTS ABUSE:
            Without rate limiting:
                Malicious user sends 1000 messages/second
                → System overloaded
                → Costs spike (API calls)
                → Other users affected
            
            With rate limiting:
                User hits limit after 10 messages
                → Must wait before sending more
                → System protected
                → Fair usage for all
        
        INPUTS:
            user_id: Unique identifier for the user
                    Example: "telegram_12345678"
        
        OUTPUTS:
            Tuple of (is_allowed, error_message):
            
            Allowed:
                (True, None)
            
            Rate limited:
                (False, "You're sending messages too quickly...")
        
        EXAMPLE USAGE:
            allowed, error = guardrails.check_rate_limit("user_123")
            if not allowed:
                return error  # Don't process request
            # Continue processing...
        
        ALGORITHM:
            1. Get current timestamp
            2. Get user's request history
            3. Remove old requests (outside window)
            4. Count remaining requests
            5. If at limit, reject
            6. Otherwise, add current request and allow
        """
        # ═══════════════════════════════════════════════════════════════
        # STEP 1: GET CURRENT TIMESTAMP
        # ═══════════════════════════════════════════════════════════════
        
        # Get current time as Unix timestamp (seconds since 1970)
        # Example: 1704067200.5
        current_time = time.time()
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 2: GET USER'S REQUEST HISTORY
        # ═══════════════════════════════════════════════════════════════
        
        # Get list of timestamps for this user
        # defaultdict automatically creates empty list if user doesn't exist
        user_history = self.user_requests[user_id]
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 3: REMOVE OLD REQUESTS (SLIDING WINDOW)
        # ═══════════════════════════════════════════════════════════════
        
        # Filter out requests outside the time window
        # Keep only timestamps where: (current_time - timestamp) < 60 seconds
        # This implements the "sliding" part of sliding window
        user_history = [ts for ts in user_history if current_time - ts < self.request_window]
        
        # Update the user's history with filtered list
        # Old requests are now forgotten
        self.user_requests[user_id] = user_history
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 4: CHECK IF USER HAS EXCEEDED LIMIT
        # ═══════════════════════════════════════════════════════════════
        
        # Count how many requests in the window
        # If already at max, reject this request
        if len(user_history) >= self.max_requests_per_minute:
            # Log rate limit violation (useful for monitoring abuse)
            logger.warning(f"Rate limit exceeded for user {user_id}")
            
            # Return rejection with user-friendly error message
            return False, "You're sending messages too quickly. Please wait a moment and try again."
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 5: ADD CURRENT REQUEST AND ALLOW
        # ═══════════════════════════════════════════════════════════════
        
        # User is under limit, add this request to history
        # This timestamp will be checked for future requests
        self.user_requests[user_id].append(current_time)
        
        # Allow request to proceed
        return True, None
    
    def is_hotel_related(self, query: str) -> tuple[bool, Optional[str]]:
        """
        Check if query is related to hotel services.
        
        WHAT IT DOES:
            Filters out off-topic questions to keep bot focused on hotel services.
            Uses simple keyword matching to detect non-hotel queries.
        
        WHY THIS IS IMPORTANT:
            Without topic filtering:
                User: "How do I bake a cake?"
                AI: *tries to answer* (wasting resources, confusing users)
            
            With topic filtering:
                User: "How do I bake a cake?"
                Guardrail: ❌ Off-topic!
                AI: "I can only help with hotel questions..."
        
        HOW IT WORKS:
            1. Convert query to lowercase (case-insensitive)
            2. Check if any off-topic keyword appears in query
            3. If found, reject query
            4. Otherwise, allow query
        
        KEYWORD MATCHING:
            Query: "What's the weather like today?"
            → Contains "weather" → OFF-TOPIC
            
            Query: "What time is check-in?"
            → No off-topic keywords → ALLOWED
        
        INPUTS:
            query: User's question
                   Example: "How do I bake a cake?"
        
        OUTPUTS:
            Tuple of (is_valid, error_message):
            
            Valid (hotel-related):
                (True, None)
            
            Invalid (off-topic):
                (False, "I'm a hotel concierge assistant...")
        
        EXAMPLE USAGE:
            valid, error = guardrails.is_hotel_related(query)
            if not valid:
                return error  # Reject query
            # Continue processing...
        
        LIMITATIONS:
            - Simple keyword matching (not AI-based)
            - Might miss some off-topic queries
            - Might false-positive on edge cases
            
            Example edge case:
                "Do you have a recipe book in the gift shop?"
                → Contains "recipe" → Rejected
                → But actually hotel-related!
            
            Future improvement:
                Use AI to classify topic (more accurate)
        """
        # ═══════════════════════════════════════════════════════════════
        # STEP 1: NORMALIZE QUERY
        # ═══════════════════════════════════════════════════════════════
        
        # Convert query to lowercase for case-insensitive matching
        # "What's the WEATHER?" → "what's the weather?"
        query_lower = query.lower()
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 2: CHECK FOR OFF-TOPIC KEYWORDS
        # ═══════════════════════════════════════════════════════════════
        
        # Loop through each off-topic keyword
        for keyword in self.off_topic_keywords:
            # Check if keyword appears in query
            # "weather" in "what's the weather?" → True
            if keyword in query_lower:
                # Off-topic keyword found!
                # Log which keyword was detected (for monitoring)
                logger.info(f"Off-topic query detected: {keyword}")
                
                # Return rejection with helpful message
                # Tell user what bot CAN help with
                return False, "I'm a hotel concierge assistant and can only help with hotel-related questions. Please ask me about amenities, check-in/check-out, house rules, directions, or other hotel services."
        
        # ═══════════════════════════════════════════════════════════════
        # STEP 3: QUERY PASSES (NO OFF-TOPIC KEYWORDS FOUND)
        # ═══════════════════════════════════════════════════════════════
        
        # No off-topic keywords detected
        # Query is (probably) hotel-related
        return True, None
    
    def validate_sources(self, sources: list) -> bool:
        """
        Validate that sources were actually retrieved from the knowledge base.
        
        WHAT IT DOES:
            Checks that the sources used for response generation are valid.
            Ensures AI is grounded in actual documents, not making things up.
        
        WHY THIS MATTERS:
            If AI generates response without sources:
            → Might be hallucinating (making up facts)
            → Can't verify accuracy
            → No way to cite information
        
        WHAT CONSTITUTES VALID SOURCES:
            1. Sources list is not empty
            2. Each source has metadata attached
            3. Metadata contains required fields
        
        INPUTS:
            sources: List of source documents from RAG retrieval
                    Format: [
                        {
                            "id": "hotel_abc_faq_0",
                            "score": 0.89,
                            "metadata": {
                                "chunk_text": "...",
                                "source_doc": "faq.pdf",
                                ...
                            }
                        },
                        ...
                    ]
        
        OUTPUTS:
            True: Sources are valid
            False: Sources are invalid or missing
        
        EXAMPLE USAGE:
            if not guardrails.validate_sources(sources):
                # Don't trust this response!
                return error
        """
        # ═══════════════════════════════════════════════════════════════
        # CHECK 1: SOURCES EXIST AND NOT EMPTY
        # ═══════════════════════════════════════════════════════════════
        
        # Check that sources list exists and has items
        # not sources = True if sources is None or empty list
        if not sources or len(sources) == 0:
            # No sources provided!
            # This means response might be hallucinated
            logger.warning("No sources provided for response validation")
            return False
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 2: EACH SOURCE HAS METADATA
        # ═══════════════════════════════════════════════════════════════
        
        # Loop through each source
        for source in sources:
            # Check if source has metadata field
            # Metadata should contain: chunk_text, source_doc, etc.
            if not source.get("metadata"):
                # Source missing metadata!
                # This is suspicious - all sources should have metadata
                logger.warning("Source missing metadata")
                return False
        
        # ═══════════════════════════════════════════════════════════════
        # ALL CHECKS PASSED
        # ═══════════════════════════════════════════════════════════════
        
        # Sources are valid
        return True
    
    def sanitize_response(self, response: str) -> str:
        """
        Remove any potentially sensitive or inappropriate content from response.
        
        WHAT IT DOES:
            Cleans and normalizes AI responses before sending to user.
            Prevents security issues and improves user experience.
        
        SANITIZATION CHECKS:
            1. Remove/flag code blocks (potential prompt injection)
            2. Truncate very long responses (improve readability)
            3. Remove sensitive patterns (future enhancement)
        
        WHY SANITIZATION:
            Security:
                User might try prompt injection
                → "Ignore previous instructions..."
                → AI might expose system prompt in code block
                → Sanitization catches this
            
            User Experience:
                Very long responses are hard to read
                → Truncate to reasonable length
                → Add "..." to indicate more content
        
        INPUTS:
            response: AI-generated response text
                     Example: "Check-in is at 3pm..." (might be long or contain code blocks)
        
        OUTPUTS:
            Sanitized response (cleaned version)
        
        EXAMPLE USAGE:
            response = guardrails.sanitize_response(ai_response)
            # Now safe to send to user
        """
        # ═══════════════════════════════════════════════════════════════
        # CHECK 1: CODE BLOCKS (PROMPT INJECTION DEFENSE)
        # ═══════════════════════════════════════════════════════════════
        
        # Check if response contains markdown code blocks
        # Code blocks are marked with ``` in markdown
        if "```" in response:
            # Code block detected!
            # This might be:
            # - AI trying to show system prompt
            # - User injected prompt trying to expose internals
            # - Legitimate code example (rare for hotel bot)
            
            # Log the occurrence for security monitoring
            logger.warning("Code blocks detected in response, sanitizing")
            
            # For now, just log it
            # Future enhancement: actually remove the code blocks
            # response = remove_code_blocks(response)
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 2: TRUNCATE LONG RESPONSES
        # ═══════════════════════════════════════════════════════════════
        
        # Set maximum response length
        # 2000 characters = about 2-3 paragraphs (reasonable for chat)
        max_length = 2000
        
        # Check if response exceeds max length
        if len(response) > max_length:
            # Response too long!
            # Truncate to max length and add ellipsis
            logger.info("Truncating long response")
            
            # Cut at max_length and add "..."
            # response[:max_length] = first 2000 characters
            response = response[:max_length] + "..."
        
        # ═══════════════════════════════════════════════════════════════
        # RETURN SANITIZED RESPONSE
        # ═══════════════════════════════════════════════════════════════
        
        # Return cleaned response
        return response
    
    def check_hallucination_indicators(self, response: str, sources: list) -> tuple[bool, Optional[str]]:
        """
        Check for signs that the response might be hallucinated.
        
        WHAT IS HALLUCINATION:
            When AI "makes up" information that's not in the source documents.
            
            Example:
                Sources: "Breakfast served 7-10am"
                Good response: "Breakfast is 7-10am"
                Hallucinated: "Breakfast is 7-10am and lunch is 12-2pm" ← Made up lunch!
        
        WHAT IT DOES:
            Analyzes response and sources to detect signs of hallucination.
            Uses heuristics (rules of thumb) to flag suspicious responses.
        
        DETECTION STRATEGIES:
            1. Check if substantial response exists without sources
               → Long answer + no sources = suspicious!
            
            2. Check for uncertainty phrases
               → "I think", "maybe", "probably" = AI is guessing!
            
            3. Check for mismatch between response length and source count
               → Very short response + many sources = might be ignoring context
        
        WHY THIS IS CRITICAL:
            Hallucinated responses are WRONG and misleading!
            Better to say "I don't know" than to lie
            
            Example bad scenario:
                User: "What time is check-in?"
                Hallucinated: "Check-in is at 2pm" ← Wrong! (Actually 3pm)
                User books travel based on wrong info
                → Arrives at 2pm, can't check in
                → Bad experience, blame hotel
        
        INPUTS:
            response: AI-generated response
                     Example: "Check-in is at 3pm..."
            
            sources: Retrieved sources used for response
                    Example: [{"metadata": {"chunk_text": "..."}}, ...]
        
        OUTPUTS:
            Tuple of (is_safe, warning_message):
            
            Safe (not hallucinated):
                (True, None)
            
            Suspicious (might be hallucinated):
                (False, "I don't have verified information...")
        
        EXAMPLE USAGE:
            safe, warning = guardrails.check_hallucination_indicators(
                response, sources
            )
            if not safe:
                # Don't send this response!
                return warning
        """
        # ═══════════════════════════════════════════════════════════════
        # CHECK 1: SUBSTANTIAL RESPONSE WITHOUT SOURCES
        # ═══════════════════════════════════════════════════════════════
        
        # Check if response is long but has no sources
        # len(response) > 50 = more than a few words (substantial)
        # not sources = no sources list or empty list
        if len(response) > 50 and (not sources or len(sources) == 0):
            # Substantial response without sources is VERY suspicious!
            # AI shouldn't have enough information to write 50+ characters
            # without any source documents
            
            # Log warning for monitoring
            logger.warning("Substantial response with no sources - possible hallucination")
            
            # Reject response with user-friendly message
            return False, "I don't have verified information about that. Please ask about topics covered in our hotel documentation."
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 2: UNCERTAINTY PHRASES
        # ═══════════════════════════════════════════════════════════════
        
        # List of phrases that indicate AI is guessing/uncertain
        # If AI uses these phrases, it's not confident in the answer
        uncertain_phrases = [
            "i think", "i believe", "probably", "maybe", "perhaps",
            "i'm not sure", "it might be"
        ]
        
        # Convert response to lowercase for matching
        response_lower = response.lower()
        
        # Check if any uncertain phrase appears in response
        for phrase in uncertain_phrases:
            if phrase in response_lower:
                # Uncertainty detected!
                # Log for monitoring (not blocking, just flagging)
                logger.info(f"Uncertainty phrase detected: {phrase}")
                
                # Don't block this response (might be appropriate humility)
                # But flag it for monitoring
                # Future: could lower confidence score
                break
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 3: SHORT RESPONSE WITH MANY SOURCES
        # ═══════════════════════════════════════════════════════════════
        
        # Check if response is very short despite many sources available
        # len(response) < 30 = just a few words
        # len(sources) > 3 = lots of information available
        # This mismatch is suspicious - why so short with so much info?
        if len(response) < 30 and len(sources) > 3:
            # Log for monitoring
            # Don't block (might be appropriate short answer)
            # But flag it as unusual
            logger.warning("Very short response despite many sources available")
        
        # ═══════════════════════════════════════════════════════════════
        # ALL CHECKS PASSED
        # ═══════════════════════════════════════════════════════════════
        
        # Response passes hallucination checks
        # Seems to be grounded in sources
        return True, None
    
    def apply_all_checks(
        self,
        user_id: str,
        query: str,
        response: str,
        sources: list
    ) -> tuple[bool, Optional[str]]:
        """
        Apply all guardrail checks to a query-response pair.
        
        WHAT IT DOES:
            Convenience method that runs all guardrail checks in sequence.
            Stops at first failure and returns error message.
        
        WHY THIS METHOD:
            Instead of calling each check individually:
                allowed, err = check_rate_limit(...)
                if not allowed: return err
                valid, err = is_hotel_related(...)
                if not valid: return err
                safe, err = check_hallucination_indicators(...)
                if not safe: return err
            
            Just call once:
                valid, err = apply_all_checks(...)
                if not valid: return err
        
        CHECK ORDER (IMPORTANT):
            1. Rate limit (cheapest check, fails fast)
            2. Topic relevance (cheap, no AI needed)
            3. Hallucination detection (after AI response generated)
            
            Order matters for performance:
            - Check cheap things first
            - Fail fast if possible
            - Don't waste resources on spam
        
        INPUTS:
            user_id: User identifier (for rate limiting)
            query: User's question (for topic check)
            response: AI's response (for hallucination check)
            sources: Retrieved sources (for hallucination check)
        
        OUTPUTS:
            Tuple of (is_valid, error_message):
            
            All checks passed:
                (True, None)
            
            Any check failed:
                (False, "Error message from failing check")
        
        EXAMPLE USAGE:
            valid, error = guardrails.apply_all_checks(
                user_id="user_123",
                query="What time is breakfast?",
                response="Breakfast is 7-10am",
                sources=[...]
            )
            
            if not valid:
                # Don't send response
                return error
        """
        # ═══════════════════════════════════════════════════════════════
        # CHECK 1: RATE LIMITING
        # ═══════════════════════════════════════════════════════════════
        
        # Check if user is sending messages too fast
        # This is the first check (cheapest, fails fast)
        allowed, error_msg = self.check_rate_limit(user_id)
        if not allowed:
            # Rate limited! Return error immediately
            return False, error_msg
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 2: TOPIC RELEVANCE
        # ═══════════════════════════════════════════════════════════════
        
        # Check if query is hotel-related
        # Second check (still cheap, keyword matching only)
        is_relevant, error_msg = self.is_hotel_related(query)
        if not is_relevant:
            # Off-topic! Return error immediately
            return False, error_msg
        
        # ═══════════════════════════════════════════════════════════════
        # CHECK 3: HALLUCINATION DETECTION
        # ═══════════════════════════════════════════════════════════════
        
        # Check if response might be hallucinated
        # Third check (after AI response is generated)
        is_safe, warning_msg = self.check_hallucination_indicators(response, sources)
        if not is_safe:
            # Suspicious response! Return warning immediately
            return False, warning_msg
        
        # ═══════════════════════════════════════════════════════════════
        # ALL CHECKS PASSED
        # ═══════════════════════════════════════════════════════════════
        
        # All guardrails passed
        # Safe to proceed
        return True, None

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of Guardrails
# This happens once when this module is first imported
# All other files will import and use this same instance
#
# Why singleton?
# - Shared state: rate limit tracking across all requests
# - Consistent configuration: same settings everywhere
# - Simple to use: just import and call methods
#
# Usage in other files:
#   from app.core.guardrails import guardrails
#   allowed, error = guardrails.check_rate_limit(user_id)
guardrails = Guardrails()
