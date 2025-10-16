"""
═══════════════════════════════════════════════════════════════════════════════
TIMING.PY - Performance Monitoring Utilities
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    Provides simple tools to measure and log how long operations take.
    Helps identify performance bottlenecks in the RAG pipeline.

WHAT THIS PROVIDES:
    1. Timer class: Basic stopwatch for manual timing
    2. log_timing context manager: Automatic timing with logging

USAGE EXAMPLES:
    
    # Example 1: Manual timing with Timer class
    timer = Timer()
    timer.start()
    await some_operation()
    elapsed = timer.stop()
    print(f"Took {elapsed}ms")
    
    # Example 2: Automatic timing with context manager
    async with log_timing("Database Query", logger):
        result = await db.query(...)
    # Automatically logs: "⏱️  Database Query: 123.45ms"

HOW IT WORKS:
    The log_timing context manager uses Python's contextlib to:
    1. Record start time when entering the 'with' block
    2. Let your code run
    3. Record end time and log the difference when exiting
    4. Works even if your code raises an exception (finally block)

WHY THIS APPROACH:
    - Non-invasive: Just wraps existing code, no logic changes
    - Automatic: Handles timing and logging for you
    - Consistent: All timing logs have the same format
    - Error-safe: Always logs timing, even on exceptions
    - High precision: Uses time.perf_counter() (nanosecond accuracy)

TYPICAL OUTPUT:
    When operations are wrapped with log_timing, you'll see:
    
    INFO - ⏱️  Embedding Generation: 487.23ms
    INFO - ⏱️  Pinecone Search: 178.45ms
    INFO - ⏱️  LLM Generation: 1523.67ms
    INFO - ⏱️  TOTAL REQUEST TIME: 2189.45ms (2.19s)

═══════════════════════════════════════════════════════════════════════════════
"""

import time
import logging
from contextlib import asynccontextmanager
from typing import Optional


class Timer:
    """
    Simple stopwatch timer for manual timing of operations.
    
    This class provides basic start/stop functionality to measure
    elapsed time in milliseconds.
    
    USAGE:
        timer = Timer()
        timer.start()
        # ... do some work ...
        elapsed_ms = timer.stop()
        print(f"Operation took {elapsed_ms:.2f}ms")
    
    ATTRIBUTES:
        start_time: Timestamp when timer was started (None if not started)
        elapsed_ms: Elapsed time in milliseconds (set after stop() is called)
    
    METHODS:
        start(): Begin timing
        stop(): End timing and return elapsed milliseconds
    """
    
    def __init__(self):
        """Initialize a new timer (not started)"""
        self.start_time: Optional[float] = None
        self.elapsed_ms: float = 0.0
    
    def start(self):
        """
        Start the timer.
        
        Records the current high-precision timestamp using time.perf_counter().
        This is the most accurate timer available in Python.
        """
        self.start_time = time.perf_counter()
    
    def stop(self) -> float:
        """
        Stop the timer and return elapsed time in milliseconds.
        
        RETURNS:
            float: Elapsed time in milliseconds since start() was called
        
        EXAMPLE:
            timer = Timer()
            timer.start()
            time.sleep(0.5)
            elapsed = timer.stop()  # Returns ~500.0 (ms)
        """
        if self.start_time is not None:
            # Calculate elapsed time in milliseconds
            # perf_counter() returns seconds, so multiply by 1000
            self.elapsed_ms = (time.perf_counter() - self.start_time) * 1000
        return self.elapsed_ms


@asynccontextmanager
async def log_timing(operation_name: str, logger: logging.Logger):
    """
    # A context manager is a Python construct that sets up and tears down resources
    # automatically when entering and exiting a code block (the 'with' or 'async with' statement).
    # It ensures setup/cleanup logic always runs, even if errors occur inside the block.
    # This async context manager is used to time and log the duration of async operations.
    This is an async context manager that automatically:
    1. Records start time when entering the block
    2. Lets your code execute
    3. Records end time and logs the duration when exiting
    4. Works even if an exception occurs (uses finally)
    
    PARAMETERS:
        operation_name: Descriptive name for the operation being timed
                       This will appear in the log output
        logger: Python logger instance to use for output
    
    USAGE:
        async with log_timing("Generate Embedding", logger):
            embedding = await embedding_service.embed_text(query)
        
        # Terminal output:
        # INFO - ⏱️  Generate Embedding: 487.23ms
    
    EXAMPLE IN REAL CODE:
        # Before (no timing):
        result = await database.query("SELECT * FROM users")
        
        # After (with timing):
        async with log_timing("Database Query", logger):
            result = await database.query("SELECT * FROM users")
        
        # Logs: ⏱️  Database Query: 142.56ms
    
    WHY ASYNC:
        This is an async context manager because it's used with async
        operations (await). The 'async with' syntax requires an async
        context manager.
    
    ERROR HANDLING:
        If the code inside the 'with' block raises an exception:
        - Timing is still calculated and logged
        - Exception is re-raised after logging
        - You get timing data even for failed operations
    
    LOG FORMAT:
        All timing logs use this format:
        "⏱️  {operation_name}: {elapsed_ms:.2f}ms"
        
        The ⏱️ emoji makes timing logs easy to spot in terminal output.
    """
    # Record start time (high precision)
    start = time.perf_counter()
    
    try:
        # Let the wrapped code execute
        yield
    finally:
        # Calculate elapsed time in milliseconds
        # This runs even if the code raised an exception
        elapsed = (time.perf_counter() - start) * 1000
        
        # Log the timing with a consistent format
        # .2f formats to 2 decimal places (e.g., 123.45ms)
        logger.info(f"⏱️  {operation_name}: {elapsed:.2f}ms")

