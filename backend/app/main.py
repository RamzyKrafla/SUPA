"""
═══════════════════════════════════════════════════════════════════════════════
MAIN.PY - Application Entry Point
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This is the main entry point for running the hotel concierge bot.
    It initializes and starts the Telegram bot in polling mode.

HOW TO RUN:
    From the backend directory, run:
        python -m app.main
    
    Or:
        python app/main.py

WHAT HAPPENS WHEN YOU RUN THIS:
    1. Imports the telegram bot instance
    2. Starts the bot in polling mode
    3. Bot continuously checks Telegram for new messages
    4. Runs forever until you press Ctrl+C

ALTERNATIVES:
    You can also run the bot directly:
        python -m app.adapters.telegram_bot

═══════════════════════════════════════════════════════════════════════════════
"""

# Import the telegram bot instance that we created in adapters/telegram_bot.py
from app.adapters.telegram_bot import telegram_bot

def main():
    """
    Main function that starts the Telegram bot.
    
    WHAT IT DOES:
        - Calls the bot's run() method
        - Starts polling mode (bot checks for messages every few seconds)
        - Runs forever until stopped with Ctrl+C
    
    INPUTS:
        None
    
    OUTPUTS:
        None (runs forever)
    
    SIDE EFFECTS:
        - Bot becomes active on Telegram
        - Starts consuming API calls to Telegram
        - Logs activities to console
    """
    
    # Print startup message to console
    print("🤖 Starting Hotel Concierge Bot...")
    print("📱 Bot is now active on Telegram")
    print("⏸️  Press Ctrl+C to stop")
    print("─" * 50)
    
    # Start the telegram bot in polling mode
    # This will run forever, continuously checking for new messages
    telegram_bot.run()

# This block runs when you execute this file directly
# It won't run if this file is imported as a module
if __name__ == "__main__":
    # Call the main function to start the bot
    main()

