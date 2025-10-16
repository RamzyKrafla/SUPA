"""
═══════════════════════════════════════════════════════════════════════════════
TELEGRAM_BOT.PY - Telegram Interface Adapter
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file is the FRONT-END of your hotel concierge system - the user interface
    that guests interact with via Telegram. It receives messages from Telegram users
    and sends back AI-generated responses.

WHAT IS AN ADAPTER:
    An "adapter" translates between two different systems:
    - Telegram's API ← (this file) → Our RAG system
    
    Telegram speaks "Telegram API"
    Our RAG system speaks "Python/async functions"
    This adapter translates between them
    
    Why this pattern?
        - Can add WhatsApp adapter later without changing RAG code
        - Can add web chat adapter without changing RAG code
        - Core AI logic is platform-independent

HOW IT WORKS:
    User (Telegram) → Telegram Servers → This Bot → Chat Service → RAG Engine
                                           ↑
                                    You are here!
    
    This file:
    1. Connects to Telegram using bot token
    2. Receives messages from users
    3. Calls chat_service to process messages
    4. Sends responses back to users

POLLING MODE vs WEBHOOK MODE:
    We use POLLING mode (simpler for Phase 1):
    
    Polling Mode (what we use):
        Bot → "Any messages?" → Telegram (every 2 seconds)
        Telegram → "Yes, user said X" → Bot
        ↑ Bot actively checks for messages
        
        Pros:
        - No public URL needed
        - Works on localhost
        - Easier to set up
        - Good for development
        
        Cons:
        - Slight delay (2 seconds)
        - More API calls
    
    Webhook Mode (for production later):
        User → Telegram → POST /webhook → Bot
        ↑ Telegram pushes messages to bot
        
        Pros:
        - Instant delivery
        - Fewer API calls
        
        Cons:
        - Need public HTTPS URL
        - More complex setup

THE MESSAGE FLOW:
    1. User opens bot on Telegram
    2. User sends /start
           ↓
    3. Bot receives Update object
    4. start_command() is called
    5. Creates greeting via chat_service
    6. Sends greeting back to user
           ↓
    7. User sends "What time is check-in?"
    8. handle_message() is called
    9. Calls chat_service.handle_user_message()
    10. Gets AI response from RAG engine
    11. Sends response back to user

COMMANDS IMPLEMENTED:
    /start - Welcome message and introduction
    /help - Show what the bot can do
    /language - Show supported languages
    
    Regular messages (not commands):
    - Processed by handle_message()
    - Sent through RAG pipeline
    - Returns AI answer with citations

DEPENDENCIES:
    - python-telegram-bot: Telegram API wrapper
    - chat_service: Processes messages through RAG
    - config: Bot token and settings

USAGE:
    # Start the bot
    python -m app.adapters.telegram_bot
    
    # Or import and use
    from app.adapters.telegram_bot import telegram_bot
    telegram_bot.run()

KEY CONCEPTS:
    - Update: Telegram's message object
    - Handler: Function that processes specific message types
    - Context: Bot state and data
    - Polling: Actively checking for messages
    - Async: Non-blocking message handling

═══════════════════════════════════════════════════════════════════════════════
"""

# Import Telegram bot library components
from telegram import Update  # Represents incoming message/update
from telegram.ext import (
    Application,  # Main bot application
    CommandHandler,  # Handles /commands
    MessageHandler,  # Handles regular messages
    filters,  # Filter message types
    ContextTypes  # Type hints for context
)

# Import our configuration settings
from app.config import settings

# Import chat service (the brain that processes messages)
from app.services.chat_service import chat_service

# Import database models
from app.models.database import PlatformType

# Import logging
import logging

# Set up logger for this file
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════
# CONFIGURATION: Default Hotel ID
# ═══════════════════════════════════════════════════════════════════════════

# Default hotel ID for single-hotel setup (Phase 1)
# This links all conversations to one hotel
#
# HOW TO SET:
#   1. Create hotel in Supabase (see README.md)
#   2. Copy the returned UUID
#   3. Replace "default_hotel_id" with actual UUID
#
# Example: DEFAULT_HOTEL_ID = "a1b2c3d4-5678-90ab-cdef-1234567890ab"
#
# In Phase 3 (multi-hotel), this would come from:
#   - Bot username → hotel mapping in database
#   - Different bot token per hotel
#   - User selection dialog
DEFAULT_HOTEL_ID = "1d6c6692-6c13-40c8-bf78-52451d7ae867"  # ⚠️ CHANGE THIS!

class TelegramBot:
    """
    Telegram bot adapter using polling mode.
    
    This class manages the connection to Telegram and routes messages
    to the appropriate handlers (commands or regular messages).
    
    RESPONSIBILITIES:
        1. Connect to Telegram API using bot token
        2. Register handlers for different message types
        3. Receive messages from users
        4. Route messages to appropriate functions
        5. Send responses back to users
        6. Handle errors gracefully
    
    DESIGN PATTERN:
        This implements the "Adapter" pattern:
        - Translates between Telegram API and our system
        - Keeps platform-specific code isolated
        - Makes it easy to add other platforms (WhatsApp, web chat)
    
    WHY A CLASS:
        - Encapsulation: All Telegram logic in one place
        - State management: Stores application instance
        - Organization: Groups related handlers together
    
    METHODS OVERVIEW:
        Setup Methods:
        - __init__(): Initialize bot and register handlers
        - _register_handlers(): Set up command and message handlers
        
        Command Handlers:
        - start_command(): Handle /start
        - help_command(): Handle /help
        - language_command(): Handle /language
        
        Message Handler:
        - handle_message(): Handle regular text messages
        
        Run Method:
        - run(): Start the bot in polling mode
    
    SINGLETON PATTERN:
        Only one instance created (see bottom of file).
        This instance runs the bot.
    """
    
    def __init__(self):
        """
        Initialize Telegram bot application.
        
        WHAT HAPPENS HERE:
            1. Creates bot application with token from settings
            2. Registers all command and message handlers
            3. Prepares bot to start receiving messages
        
        HOW IT WORKS:
            Application.builder() creates a builder
            .token() sets the bot token (from .env)
            .build() finalizes the application
        
        BOT TOKEN:
            Loaded from settings.telegram_bot_token
            This came from .env file
            Format: "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz"
            
            How to get:
            1. Open Telegram
            2. Search for @BotFather
            3. Send /newbot
            4. Follow instructions
            5. Copy token
            6. Add to .env
        
        HANDLER REGISTRATION:
            _register_handlers() is called to set up:
            - /start → start_command()
            - /help → help_command()
            - /language → language_command()
            - Regular text → handle_message()
        
        CALLED WHEN:
            Once, when module is imported (see bottom of file).
        """
        # Create bot application with token from settings
        # This establishes connection to Telegram API
        # builder() pattern allows flexible configuration
        self.application = Application.builder().token(settings.telegram_bot_token).build()
        
        # Register command and message handlers
        # This tells bot what function to call for each message type
        self._register_handlers()
        
        # Log initialization success
        logger.info("Telegram bot initialized")
    
    def _register_handlers(self):
        """
        Register all command and message handlers.
        
        WHAT IT DOES:
            Sets up the routing for different message types.
            Tells the bot which function to call for each type of message.
        
        HANDLER TYPES:
            CommandHandler: For /commands (like /start, /help)
            MessageHandler: For regular text messages
        
        HOW IT WORKS:
            self.application.add_handler() registers a handler
            When bot receives matching message, it calls specified function
        
        EXAMPLE FLOW:
            User sends: "/start"
            → Bot sees it starts with "/"
            → Finds CommandHandler for "start"
            → Calls self.start_command()
        
        FILTER EXPLANATION:
            filters.TEXT = text messages only (not photos, videos, etc.)
            ~filters.COMMAND = NOT a command (no /)
            & = AND (both conditions must be true)
            
            So: filters.TEXT & ~filters.COMMAND means:
            "Text messages that are NOT commands"
            This catches regular questions like "What time is check-in?"
        """
        # ═══════════════════════════════════════════════════════════════
        # COMMAND HANDLERS - For /command messages
        # ═══════════════════════════════════════════════════════════════
        
        # Register /start command
        # When user sends "/start", call self.start_command()
        self.application.add_handler(CommandHandler("start", self.start_command))
        
        # Register /help command
        # When user sends "/help", call self.help_command()
        self.application.add_handler(CommandHandler("help", self.help_command))
        
        # Register /language command
        # When user sends "/language", call self.language_command()
        self.application.add_handler(CommandHandler("language", self.language_command))
        
        # ═══════════════════════════════════════════════════════════════
        # MESSAGE HANDLER - For regular text messages
        # ═══════════════════════════════════════════════════════════════
        
        # Register handler for all text messages that are NOT commands
        # When user sends "What time is check-in?", call self.handle_message()
        self.application.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,  # Filter: text but not /commands
                self.handle_message  # Function to call
            )
        )
        
        # Log handler registration success
        logger.info("Telegram handlers registered")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /start command - send greeting to user.
        
        WHAT IT DOES:
            When user sends /start (usually when first opening bot):
            1. Get user's Telegram ID
            2. Create chat session in database
            3. Send welcome greeting
            4. Send help text showing what bot can do
        
        WHEN CALLED:
            - User opens bot for first time
            - User manually sends /start
            - User clicks "Start" button in bot interface
        
        INPUTS:
            update: Telegram Update object containing:
                - Message content
                - User information (ID, username, name)
                - Chat information
                - Timestamp
            
            context: Bot context containing:
                - Bot data
                - User data
                - Chat data
                (Not used in this function, but required by signature)
        
        OUTPUTS:
            None (sends messages to user via Telegram)
        
        SIDE EFFECTS:
            - Creates chat session in database (via chat_service)
            - Sends 2 messages to user (greeting + help)
        
        ERROR HANDLING:
            Any errors are caught, logged, and user gets error message
        
        EXAMPLE INTERACTION:
            User: /start
            Bot: "Hello! I'm your hotel concierge assistant..."
            Bot: "You can ask me about:\n• Hotel amenities..."
        """
        try:
            # ═══════════════════════════════════════════════════════════
            # GET USER INFORMATION
            # ═══════════════════════════════════════════════════════════
            
            # Get user object from update
            # effective_user works for all chat types (private, group, etc.)
            user = update.effective_user
            
            # Extract user ID as string
            # user.id is an integer (e.g., 12345678)
            # Convert to string for consistency with database
            user_id = str(user.id)
            
            # Log new user starting conversation (useful for analytics)
            logger.info(f"New user started conversation: {user_id}")
            
            # ═══════════════════════════════════════════════════════════
            # SEND GREETING
            # ═══════════════════════════════════════════════════════════
            
            # Call chat_service to create session and get greeting
            # This also creates/finds chat session in database
            result = await chat_service.send_greeting(
                hotel_id=DEFAULT_HOTEL_ID,  # Which hotel (set at top of file)
                user_id=user_id,  # Telegram user ID
                platform=PlatformType.TELEGRAM,  # Platform type (for database)
                language_code="en"  # Default to English (will auto-detect later)
            )
            
            # Extract greeting text from result
            # Result format: {"success": True, "response": "Hello! I'm...", ...}
            greeting_text = result.get("response")
            
            # Send greeting message to user
            # reply_text() sends a message that replies to user's /start
            await update.message.reply_text(greeting_text)
            
            # ═══════════════════════════════════════════════════════════
            # SEND HELP TEXT
            # ═══════════════════════════════════════════════════════════
            
            # Compose additional help text showing what bot can do
            # This gives user immediate examples of what to ask
            help_text = (
                "\n\nYou can ask me about:\n"
                "• Hotel amenities and facilities\n"
                "• Check-in and check-out times\n"
                "• House rules and policies\n"
                "• Directions and location\n"
                "• Nearby attractions\n"
                "\nJust send me a message in any language!"
            )
            
            # Send help text as separate message
            await update.message.reply_text(help_text)
            
        except Exception as e:
            # If anything goes wrong (network error, database error, etc.)
            # Log the error for debugging
            logger.error(f"Error in start command: {e}")
            
            # Send friendly error message to user
            # Don't expose technical details to user
            await update.message.reply_text(
                "Sorry, I encountered an error. Please try again."
            )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /help command - show available features.
        
        WHAT IT DOES:
            Sends a formatted message explaining:
            - What the bot can do
            - Available commands
            - What questions can be answered
        
        WHEN CALLED:
            - User sends /help
            - User wants to know bot capabilities
        
        INPUTS:
            update: Telegram Update object
            context: Bot context (not used)
        
        OUTPUTS:
            None (sends help message to user)
        
        MARKDOWN FORMATTING:
            parse_mode="Markdown" allows formatting:
            - *text* = bold
            - _text_ = italic
            - `text` = code
            - [link](url) = hyperlink
        
        EXAMPLE INTERACTION:
            User: /help
            Bot: "🏨 Hotel Concierge Assistant\n\nI can help you..."
        """
        # Compose help message with all bot information
        # Using multi-line string with formatting
        help_text = (
            "🏨 *Hotel Concierge Assistant*\n\n"  # Title (bold)
            "I can help you with hotel-related questions.\n\n"
            "*Available Commands:*\n"  # Section header (bold)
            "/start - Start a new conversation\n"
            "/help - Show this help message\n"
            "/language - Choose your preferred language\n\n"
            "*What can I answer?*\n"  # Section header (bold)
            "• Hotel amenities and services\n"
            "• Check-in/check-out procedures\n"
            "• House rules and policies\n"
            "• Directions and location\n"
            "• FAQs about your stay\n\n"
            "Just type your question naturally, and I'll do my best to help!"
        )
        
        # Send help message with Markdown formatting
        # parse_mode="Markdown" enables formatting (* for bold, etc.)
        await update.message.reply_text(help_text, parse_mode="Markdown")
    
    async def language_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle /language command - let user choose language.
        
        WHAT IT DOES:
            Shows user which languages are supported.
            In Phase 1, language is auto-detected (no manual selection).
        
        WHY AUTO-DETECTION:
            Simpler UX:
            - User just types in their language
            - Bot detects and responds in same language
            - No need to select from menu
        
        FUTURE ENHANCEMENT (Phase 2+):
            Could add language selection buttons:
            - InlineKeyboard with language options
            - User clicks preferred language
            - System remembers preference
        
        INPUTS:
            update: Telegram Update object
            context: Bot context (not used)
        
        OUTPUTS:
            None (sends language info to user)
        
        SUPPORTED LANGUAGES:
            Currently supports:
            - English, Arabic, Spanish, French, German
            - Italian, Portuguese, Russian
            - Any language detected by langdetect library
        
        EXAMPLE INTERACTION:
            User: /language
            Bot: "🌍 Language Settings\n\nI automatically detect..."
        """
        # Compose language information message
        # Shows supported languages with flag emojis
        language_text = (
            "🌍 *Language Settings*\n\n"
            "I automatically detect your language and respond accordingly!\n\n"
            "Supported languages:\n"
            "• English 🇬🇧\n"
            "• Arabic 🇸🇦\n"
            "• Spanish 🇪🇸\n"
            "• French 🇫🇷\n"
            "• German 🇩🇪\n"
            "• Italian 🇮🇹\n"
            "• Portuguese 🇵🇹\n"
            "• Russian 🇷🇺\n\n"
            "Just write to me in your preferred language!"
        )
        
        # Send language info with Markdown formatting
        await update.message.reply_text(language_text, parse_mode="Markdown")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle regular text messages from users.
        
        WHAT IT DOES:
            This is the MAIN MESSAGE HANDLER that processes user questions.
            It's called for any text message that's not a command.
        
        THE COMPLETE FLOW:
            1. Extract user info and message text
            2. Log the message
            3. Show "typing..." indicator
            4. Process message through chat_service (RAG pipeline)
            5. Get AI response
            6. Send response back to user
            7. Log completion
        
        WHEN CALLED:
            - User sends any text message (not starting with /)
            - Examples: "What time is check-in?", "WiFi password?"
        
        INPUTS:
            update: Telegram Update object containing:
                - message.text: User's question
                - effective_user.id: User's Telegram ID
            
            context: Bot context (not used in this function)
        
        OUTPUTS:
            None (sends AI response to user)
        
        THE JOURNEY OF A MESSAGE:
            User: "What time is check-in?"
            ↓
            handle_message() ← You are here
            ↓
            chat_service.handle_user_message()
            ↓
            rag_engine.generate_response()
            ↓
            Returns: "Check-in is at 3 PM...\n\n📚 Sources: policies.pdf"
            ↓
            Send back to user
            ↓
            User sees response
        
        TYPING INDICATOR:
            send_action("typing") shows "Bot is typing..." in Telegram
            Gives user feedback that their message is being processed
            Makes bot feel more responsive and human-like
        
        ERROR HANDLING:
            Any errors are caught, logged, and user gets error message.
            Bot never crashes - always responds (even if just an error msg).
        
        EXAMPLE INTERACTION:
            User: "What time is breakfast?"
            Bot: *typing...*
            Bot: "Breakfast is served 7-10 AM in the main dining room.
            
                  📚 Sources:
                  1. amenities.pdf (amenities)"
        """
        try:
            # ═══════════════════════════════════════════════════════════
            # EXTRACT USER AND MESSAGE INFORMATION
            # ═══════════════════════════════════════════════════════════
            
            # Get user object from update
            user = update.effective_user
            
            # Extract user ID as string
            # Used for session management and rate limiting
            user_id = str(user.id)
            
            # Get the message text (user's question)
            message_text = update.message.text
            
            # Log incoming message (useful for debugging and analytics)
            # Only log first 50 chars (don't spam logs with long messages)
            logger.info(f"Received message from {user_id}: {message_text[:50]}...")
            
            # ═══════════════════════════════════════════════════════════
            # SHOW TYPING INDICATOR
            # ═══════════════════════════════════════════════════════════
            
            # Show "typing..." indicator in Telegram
            # This gives user immediate feedback that we received their message
            # Makes bot feel more responsive (like a human typing)
            await update.message.chat.send_action(action="typing")
            
            # ═══════════════════════════════════════════════════════════
            # PROCESS MESSAGE THROUGH CHAT SERVICE (RAG PIPELINE)
            # ═══════════════════════════════════════════════════════════
            
            # Call chat_service to process the message
            # This orchestrates the entire RAG pipeline:
            #   1. Find/create chat session
            #   2. Detect language
            #   3. Save user message to database
            #   4. Call RAG engine to generate response
            #   5. Save AI response to database
            #   6. Return result
            result = await chat_service.handle_user_message(
                hotel_id=DEFAULT_HOTEL_ID,  # Which hotel
                user_id=user_id,  # Telegram user ID
                message_text=message_text,  # User's question
                platform=PlatformType.TELEGRAM  # Platform type
            )
            
            # ═══════════════════════════════════════════════════════════
            # EXTRACT RESPONSE
            # ═══════════════════════════════════════════════════════════
            
            # Extract response text from result
            # Result format: {"success": True, "response": "Answer...", ...}
            # If key doesn't exist, use default error message
            response_text = result.get("response", "Sorry, I couldn't process that.")
            
            # ═══════════════════════════════════════════════════════════
            # SEND RESPONSE TO USER
            # ═══════════════════════════════════════════════════════════
            
            # Send AI's response back to user
            # reply_text() sends a message that replies to user's question
            await update.message.reply_text(response_text)
            
            # Log successful response (useful for monitoring)
            logger.info(f"Response sent to {user_id}")
            
        except Exception as e:
            # If ANYTHING goes wrong (network error, API error, etc.)
            # Log the error for debugging (includes full stack trace)
            logger.error(f"Error handling message: {e}")
            
            # Send friendly error message to user
            # Never expose technical details or crash
            await update.message.reply_text(
                "I'm sorry, I encountered an error processing your message. Please try again."
            )
    
    def run(self):
        """
        Start the bot in polling mode.
        
        WHAT IT DOES:
            Starts the bot and keeps it running forever (until Ctrl+C).
            In polling mode, bot continuously checks Telegram for new messages.
        
        HOW POLLING WORKS:
            Loop forever:
                1. Ask Telegram: "Any new messages?"
                2. Wait for response (usually ~2 seconds)
                3. If messages found, process them
                4. Repeat from step 1
        
        WHAT "INDEFINITELY" MEANS:
            The bot runs forever until:
            - You press Ctrl+C
            - Terminal is closed
            - Server shuts down
            - Network disconnects
        
        CONFIGURATION:
            allowed_updates=Update.ALL_TYPES
                Process all types of updates (messages, edits, etc.)
            
            drop_pending_updates=True
                Ignore messages sent while bot was offline
                Why? Old messages might be irrelevant now
                User can resend if needed
        
        BLOCKING:
            This method blocks (doesn't return)
            If you call telegram_bot.run(), your program stops here
            Until the bot is stopped (Ctrl+C)
        
        EXAMPLE USAGE:
            from app.adapters.telegram_bot import telegram_bot
            
            print("Starting bot...")
            telegram_bot.run()  # ← Program stays here
            print("Bot stopped")  # ← Only prints after Ctrl+C
        
        PRODUCTION DEPLOYMENT:
            On a server:
            1. SSH into server
            2. Activate venv
            3. Run: python -m app.adapters.telegram_bot
            4. Bot runs 24/7
            
            Or use a process manager:
            - systemd (Linux)
            - PM2 (Node.js-style)
            - Docker container
        """
        # Log that bot is starting (appears in terminal)
        logger.info("Starting Telegram bot in polling mode...")
        
        # Start polling for messages
        # This is a BLOCKING call - won't return until bot stops
        # Bot will run forever until Ctrl+C or error
        self.application.run_polling(
            allowed_updates=Update.ALL_TYPES,  # Process all update types
            drop_pending_updates=True  # Ignore old messages from when bot was offline
        )

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL BOT INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of TelegramBot
# This happens once when this module is first imported
#
# WHY:
#   - Only need one bot instance (not multiple)
#   - Simplifies usage (just import and call .run())
#   - Handlers are registered once
#
# HOW TO RUN:
#   From terminal:
#       python -m app.adapters.telegram_bot
#   
#   From code:
#       from app.adapters.telegram_bot import telegram_bot
#       telegram_bot.run()
#
# HOW TO RUN AS MAIN MODULE:
#   Add to bottom of file:
#       if __name__ == "__main__":
#           telegram_bot.run()
telegram_bot = TelegramBot()

# ═══════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════

# If this file is run directly (not imported)
# Start the bot automatically
if __name__ == "__main__":
    # Configure logging to show INFO level and above
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Print startup message
    print("🤖 Starting Hotel Concierge Bot...")
    print("📱 Bot will be active on Telegram")
    print("⏸️  Press Ctrl+C to stop")
    print("─" * 50)
    
    # Start the bot (blocks forever)
    telegram_bot.run()
