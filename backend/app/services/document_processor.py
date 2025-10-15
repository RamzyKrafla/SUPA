"""
═══════════════════════════════════════════════════════════════════════════════
DOCUMENT_PROCESSOR.PY - Document Upload and Processing Pipeline
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This file handles the ENTIRE PROCESS of uploading hotel documents to the
    RAG system. It's the "upload pipeline" that converts your PDFs, Word docs,
    and text files into searchable vectors in Pinecone.

WHAT IT DOES:
    Takes a document file → Makes it searchable by the AI bot
    
    The complete process:
    1. READ: Extract text from PDF/DOCX/TXT
    2. CHUNK: Split into 500-character pieces
    3. EMBED: Convert each chunk to vector (384 numbers)
    4. STORE: Upload vectors to Pinecone
    5. RECORD: Save metadata in Supabase

WHY THIS IS NECESSARY:
    AI can't read PDFs directly. We must:
    - Extract text (AI can't parse PDF format)
    - Split into chunks (AI has limited context window)
    - Convert to vectors (enables semantic search)
    - Store separately (Pinecone for search, Supabase for tracking)

THE PIPELINE VISUALIZATION:
    hotel_faq.pdf (5 pages)
           ↓
    extract_text_from_file()
           ↓
    "Check-in is at 3pm. Breakfast served 7-10am..." (5000 chars)
           ↓
    chunk_text()
           ↓
    Chunk 1: "Check-in is at 3pm. Early check-in..."
    Chunk 2: "...Early check-in available for $50..."
    Chunk 3: "Breakfast served 7-10am in dining..."
    ... (10 chunks total)
           ↓
    embed_texts()
           ↓
    Vector 1: [0.234, -0.123, 0.456, ..., 0.789]
    Vector 2: [0.245, -0.118, 0.461, ..., 0.795]
    Vector 3: [0.256, -0.115, 0.467, ..., 0.801]
    ... (10 vectors)
           ↓
    upsert_vectors() → Pinecone
           ↓
    create_document() → Supabase
           ↓
    ✅ Done! Document is now searchable!

CHUNKING EXPLAINED:
    Why split into chunks?
    - AI has limited context window (can't read 100 pages at once)
    - Smaller chunks = more precise retrieval
    - Overlap prevents cutting sentences in half
    
    Example:
        Chunk 1: "Check-in is at 3pm. Early check-in available..."
                                          ↑ overlap starts here
        Chunk 2: "...Early check-in available for $50. Breakfast..."
                     ↑ overlap ends here
    
    Settings:
        chunk_size = 500 chars (about 1 paragraph)
        chunk_overlap = 50 chars (2-3 sentences)

SUPPORTED FILE TYPES:
    - PDF (.pdf): Multi-page documents
    - Word (.docx, .doc): Microsoft Word documents
    - Text (.txt): Plain text files

DEPENDENCIES:
    - PyPDF2: PDF text extraction
    - python-docx: Word document extraction  
    - LangChain: Intelligent text chunking
    - embedding_service: Text → vectors
    - pinecone_service: Vector storage
    - supabase_service: Metadata storage

USAGE:
    from app.services.document_processor import document_processor
    from app.models.database import DocumentType
    
    result = await document_processor.process_and_store_document(
        file_path="hotel_faq.pdf",
        hotel_id="abc-123-xyz",
        document_type=DocumentType.FAQ
    )
    
    if result["success"]:
        print(f"Uploaded: {result['chunks']} chunks")

KEY CONCEPTS:
    - Text Extraction: Getting plain text from formatted files
    - Chunking: Splitting long text into manageable pieces
    - Embeddings: Converting text to numerical vectors
    - Metadata: Information about the document (filename, type, etc.)
    - Namespace: Isolation mechanism (each hotel has own namespace)

═══════════════════════════════════════════════════════════════════════════════
"""

# Import type hints for better code documentation
from typing import List, Dict, Any

# Import logging for debugging
import logging

# Import Path for file path operations
from pathlib import Path

# Import libraries for reading different file types
import PyPDF2  # For PDF files
import docx  # For Word documents (python-docx package)

# Import LangChain's intelligent text splitter
from langchain.text_splitter import RecursiveCharacterTextSplitter

# Import our configuration settings
from app.config import settings

# Import services we depend on
from app.core.embeddings import embedding_service  # Text → vectors
from app.services.pinecone_service import pinecone_service  # Vector storage
from app.services.supabase_service import supabase_service  # Metadata storage

# Import database models
from app.models.database import DocumentCreate, DocumentType

# Set up logger for this file
logger = logging.getLogger(__name__)

class DocumentProcessor:
    """
    Service for processing hotel documents and storing them in the RAG system.
    
    This class handles the complete pipeline from file upload to searchable vectors.
    It's called by the upload script (upload_docs.py) to add documents to the system.
    
    RESPONSIBILITIES:
        1. Text Extraction: Read PDF, DOCX, TXT files
        2. Text Chunking: Split into manageable pieces
        3. Embedding Generation: Convert chunks to vectors
        4. Vector Storage: Upload to Pinecone
        5. Metadata Recording: Track in Supabase
    
    DESIGN PATTERN:
        This implements the "Pipeline" pattern:
        - Each method is one stage in the pipeline
        - Data flows from one stage to the next
        - Each stage is independent and testable
    
    WHY A CLASS:
        - Encapsulation: All document processing in one place
        - State management: Stores text_splitter configuration
        - Reusability: One instance used throughout app
    
    METHODS OVERVIEW:
        Public Methods (called by other code):
        - process_and_store_document(): Complete pipeline (main entry point)
        - extract_text_from_file(): Read file and get text
        - chunk_text(): Split text into pieces
        
        Private Methods (internal use only):
        - _extract_from_pdf(): PDF-specific extraction
        - _extract_from_docx(): Word document extraction
        - _extract_from_txt(): Plain text extraction
    """
    
    def __init__(self):
        """
        Initialize document processor with text splitter.
        
        WHAT HAPPENS HERE:
            Creates a RecursiveCharacterTextSplitter with settings from config.
            This splitter will be used to chunk all documents.
        
        WHY RecursiveCharacterTextSplitter:
            "Recursive" means it tries multiple split strategies in order:
            1. First try splitting on "\n\n" (double newline = paragraph breaks)
            2. If chunks still too big, split on "\n" (single newline = line breaks)
            3. If still too big, split on ". " (sentence ends)
            4. If still too big, split on " " (word boundaries)
            5. Last resort: split anywhere in the middle of word
            
            This preserves natural text structure better than random splitting.
        
        CONFIGURATION LOADED:
            chunk_size: 500 characters (about 1 paragraph)
            chunk_overlap: 50 characters (2-3 sentences overlap)
            
            Why overlap?
                Without overlap:
                    Chunk 1: "...available for $50."
                    Chunk 2: "Breakfast served 7-10am..."
                    ↑ Context is lost between chunks!
                
                With overlap:
                    Chunk 1: "...available for $50. Breakfast served..."
                    Chunk 2: "...for $50. Breakfast served 7-10am..."
                    ↑ Both chunks have context about the transition!
        
        CALLED WHEN:
            Once, when module is imported (see bottom of file).
        """
        # Create text splitter with settings from config
        # This object will be reused for all documents
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,  # Target chunk size in characters (default: 500)
            chunk_overlap=settings.chunk_overlap,  # Overlap between chunks (default: 50)
            separators=["\n\n", "\n", ". ", " ", ""],  # Split points in priority order
            length_function=len  # Use character count (not tokens or words)
        )
    
    async def extract_text_from_file(self, file_path: str) -> str:
        """
        Extract text content from a file based on its extension.
        
        WHAT IT DOES:
            Router method that delegates to the appropriate extractor based on
            file type. It determines the file type from the extension and calls
            the right extraction method.
        
        SUPPORTED FORMATS:
            - .pdf → _extract_from_pdf()
            - .docx, .doc → _extract_from_docx()
            - .txt → _extract_from_txt()
        
        INPUTS:
            file_path: Path to the document file
                      Example: "../data/hotel_docs/hotel_faq.pdf"
                      Can be relative or absolute path
        
        OUTPUTS:
            Extracted text as one long string:
            "Check-in is at 3pm. Early check-in available for $50.
             Breakfast served 7-10am in main dining room..."
        
        EXAMPLE USAGE:
            text = await document_processor.extract_text_from_file(
                "hotel_faq.pdf"
            )
            print(f"Extracted {len(text)} characters")
        
        ERROR HANDLING:
            - Unsupported file type → Raises ValueError
            - File not found → Raises FileNotFoundError
            - Corrupt file → Raises various exceptions
            All errors are logged before re-raising
        """
        # Get file extension to determine how to process
        # Path(file_path) converts string to Path object
        # .suffix gets the extension (e.g., ".pdf")
        # .lower() ensures case-insensitive matching (PDF, pdf, Pdf all work)
        file_path_obj = Path(file_path)
        extension = file_path_obj.suffix.lower()
        
        try:
            # Handle PDF files
            if extension == ".pdf":
                return await self._extract_from_pdf(file_path)
            
            # Handle Word documents (.docx or .doc)
            elif extension in [".docx", ".doc"]:
                return await self._extract_from_docx(file_path)
            
            # Handle plain text files
            elif extension == ".txt":
                return await self._extract_from_txt(file_path)
            
            # Unsupported file type
            else:
                # Raise error with helpful message
                raise ValueError(f"Unsupported file type: {extension}")
                
        except Exception as e:
            # Log error for debugging (includes full stack trace)
            logger.error(f"Error extracting text from {file_path}: {e}")
            # Re-raise error so calling code knows something went wrong
            raise
    
    async def _extract_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file using PyPDF2.
        
        WHAT IT DOES:
            Reads a PDF file page by page and extracts all text content.
            Adds page markers for citation purposes.
        
        HOW PDF EXTRACTION WORKS:
            1. Open PDF file in binary mode
            2. Create PdfReader object (PyPDF2)
            3. Loop through each page
            4. Extract text from each page
            5. Add page number marker
            6. Combine all pages into one string
        
        INPUTS:
            file_path: Path to PDF file
        
        OUTPUTS:
            Text with page markers:
            "[Page 1]
             Check-in is at 3pm. Early check-in available...
             [Page 2]
             Breakfast served 7-10am in main dining room..."
        
        WHY PAGE MARKERS:
            Helps with citations:
            - User asks: "What time is check-in?"
            - Bot answers: "Check-in is at 3pm (hotel_faq.pdf, Page 1)"
            - User can verify by looking at Page 1 of the PDF
        
        LIMITATIONS:
            - Scanned PDFs (images of text) won't work
              Need OCR (Optical Character Recognition) for those
            - Complex layouts might have garbled text
            - Images, tables, charts are not extracted
        """
        # Initialize empty string to accumulate text from all pages
        text = ""
        
        # Open PDF file in binary mode ("rb" = read binary)
        # Binary mode required for PDF files (not plain text)
        with open(file_path, "rb") as file:
            # Create PDF reader object from PyPDF2 library
            # This parses the PDF structure
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Iterate through all pages
            # enumerate() gives us both index (page_num) and page object
            # enumerate(list, start=0) means page_num starts at 0
            for page_num, page in enumerate(pdf_reader.pages):
                # Extract text from this page
                # extract_text() is a PyPDF2 method
                page_text = page.extract_text()
                
                # Add page number marker and text to accumulator
                # page_num + 1 because we want "Page 1" not "Page 0"
                text += f"\n[Page {page_num + 1}]\n{page_text}"
        
        # Log extraction success with character count
        logger.info(f"Extracted {len(text)} characters from PDF: {file_path}")
        
        # Return the complete extracted text
        return text
    
    async def _extract_from_docx(self, file_path: str) -> str:
        """
        Extract text from Word document using python-docx.
        
        WHAT IT DOES:
            Reads a .docx (or .doc) file and extracts all paragraph text.
        
        HOW WORD EXTRACTION WORKS:
            1. Open Word document (python-docx handles format)
            2. Get list of all paragraphs
            3. Extract text from each paragraph
            4. Join paragraphs with newlines
        
        INPUTS:
            file_path: Path to Word document
        
        OUTPUTS:
            Plain text with newlines between paragraphs:
            "Check-in Policy
             
             Check-in is at 3pm. Early check-in available for $50.
             
             Breakfast Information
             
             Breakfast served 7-10am in main dining room."
        
        LIMITATIONS:
            - Only text is extracted (no images, tables, formatting)
            - Comments and track changes not included
            - Headers and footers not included
            - .doc (old format) may not work (only .docx reliable)
        """
        # Load the Word document
        # docx.Document() is from python-docx library
        # This reads and parses the .docx file
        doc = docx.Document(file_path)
        
        # Extract text from all paragraphs
        # doc.paragraphs is a list of Paragraph objects
        # paragraph.text gets the plain text from each paragraph
        # "\n".join() puts newline between each paragraph
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        
        # Log extraction success with character count
        logger.info(f"Extracted {len(text)} characters from DOCX: {file_path}")
        
        # Return the extracted text
        return text
    
    async def _extract_from_txt(self, file_path: str) -> str:
        """
        Extract text from plain text file.
        
        WHAT IT DOES:
            Simply reads a text file. Easiest case!
        
        INPUTS:
            file_path: Path to text file
        
        OUTPUTS:
            Contents of the file as string
        
        ENCODING:
            Uses UTF-8 encoding (supports all languages including Arabic, Chinese, emojis)
            Most modern text files are UTF-8
        """
        # Read text file with UTF-8 encoding
        # "r" = read mode (text mode)
        # encoding="utf-8" supports all characters (not just English)
        with open(file_path, "r", encoding="utf-8") as file:
            # Read entire file contents as string
            text = file.read()
        
        # Log extraction success
        logger.info(f"Extracted {len(text)} characters from TXT: {file_path}")
        
        # Return the text
        return text
    
    async def chunk_text(self, text: str) -> List[str]:
        """
        Split text into smaller chunks for embedding.
        
        WHAT IT DOES:
            Takes long text and splits it into ~500 character chunks with overlap.
            Uses the text_splitter we created in __init__.
        
        WHY CHUNK:
            1. AI Context Window: LLMs have limited input size
               - Can't send entire 100-page document at once
               - Must break into smaller pieces
            
            2. Precise Retrieval: Smaller chunks = more precise matching
               - "What time is breakfast?" → finds exact breakfast paragraph
               - Not entire 10-page amenities document
            
            3. Efficient: Only retrieve relevant sections
               - Don't waste tokens on irrelevant content
        
        INPUTS:
            text: Long text string (e.g., 10,000 characters)
        
        OUTPUTS:
            List of chunk strings:
            [
                "Check-in is at 3pm. Early check-in available for $50...",  # ~500 chars
                "...Early check-in available for $50. Breakfast served...",  # ~500 chars
                "...Breakfast served 7-10am in main dining room...",  # ~500 chars
                ...
            ]
        
        CHUNKING STRATEGY:
            1. Try to split on paragraph breaks (\n\n)
            2. If too big, split on line breaks (\n)
            3. If still too big, split on sentences (. )
            4. If still too big, split on words ( )
            5. Last resort: split mid-word
            
            This preserves meaning better than arbitrary splits.
        
        OVERLAP EXPLAINED:
            chunk_overlap = 50 means:
            - Chunk 1 ends at char 500
            - Chunk 2 starts at char 450
            - 50 chars appear in both chunks
            
            Why? Prevents cutting sentences/thoughts in half.
        
        EXAMPLE:
            Input: "Check-in is at 3pm. Breakfast served 7-10am. WiFi password: hotel2024."
            
            Without chunking:
                Send entire text to AI (might be too long)
            
            With chunking:
                Chunk 1: "Check-in is at 3pm."
                Chunk 2: "Breakfast served 7-10am."
                Chunk 3: "WiFi password: hotel2024."
                
                Now if user asks "WiFi password?", we only retrieve Chunk 3!
        """
        # Use LangChain's text splitter to create intelligent chunks
        # split_text() is the main method that does the chunking
        # It applies the chunking strategy we configured in __init__
        chunks = self.text_splitter.split_text(text)
        
        # Log how many chunks were created
        logger.info(f"Split text into {len(chunks)} chunks")
        
        # Return the list of chunks
        return chunks
    
    async def process_and_store_document(
        self,
        file_path: str,
        hotel_id: str,
        document_type: DocumentType,
        filename: str = None
    ) -> Dict[str, Any]:
        """
        Complete pipeline: extract, chunk, embed, and store document.
        
        WHAT IT DOES:
            This is the MAIN METHOD that runs the entire upload pipeline.
            Called by upload_docs.py to upload documents.
        
        THE COMPLETE PIPELINE:
            1. Extract text from file (PDF → plain text)
            2. Split into chunks (~500 chars each)
            3. Generate embeddings (chunks → vectors)
            4. Prepare vectors with metadata
            5. Upload to Pinecone (vector storage)
            6. Record in Supabase (metadata storage)
            7. Return success/failure result
        
        INPUTS:
            file_path: Path to document file
                      Example: "../data/hotel_docs/hotel_faq.pdf"
            
            hotel_id: UUID of hotel
                      Example: "abc-123-xyz"
                      Used to create namespace and link document
            
            document_type: Category of document
                          Options: FAQ, HOUSE_RULES, AMENITIES, DIRECTIONS, POLICIES
                          Example: DocumentType.FAQ
            
            filename: Original filename (optional)
                     If not provided, extracted from file_path
                     Example: "hotel_faq.pdf"
        
        OUTPUTS:
            Success case:
            {
                "success": True,
                "filename": "hotel_faq.pdf",
                "chunks": 15,  # How many chunks created
                "document_id": "doc-uuid",  # Supabase record ID
                "namespace": "hotel_abc-123"  # Pinecone namespace
            }
            
            Failure case:
            {
                "success": False,
                "filename": "hotel_faq.pdf",
                "error": "Error message"
            }
        
        EXAMPLE USAGE:
            from app.models.database import DocumentType
            
            result = await document_processor.process_and_store_document(
                file_path="hotel_faq.pdf",
                hotel_id="abc-123-xyz",
                document_type=DocumentType.FAQ
            )
            
            if result["success"]:
                print(f"Success! Created {result['chunks']} chunks")
            else:
                print(f"Error: {result['error']}")
        
        TIME ESTIMATE:
            - Small file (1 page): ~2-3 seconds
            - Medium file (10 pages): ~10-15 seconds
            - Large file (50 pages): ~60-90 seconds
            
            Most time spent on:
            - Embedding generation (API calls)
            - Pinecone upload (network)
        
        ERROR HANDLING:
            Any error at any stage:
            - Logs the error for debugging
            - Returns {"success": False, "error": "..."}
            - Does not crash (graceful degradation)
        """
        try:
            # ═══════════════════════════════════════════════════════════════
            # SETUP: Determine filename
            # ═══════════════════════════════════════════════════════════════
            
            # Use provided filename or extract from path
            # Path(file_path).name gets just the filename (not full path)
            # Example: "../data/hotel_docs/hotel_faq.pdf" → "hotel_faq.pdf"
            if filename is None:
                filename = Path(file_path).name
            
            # Log what we're processing
            logger.info(f"Processing document: {filename} for hotel {hotel_id}")
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 1: EXTRACT TEXT FROM FILE
            # ═══════════════════════════════════════════════════════════════
            
            # Read the file and extract all text
            # This handles PDF, DOCX, or TXT automatically
            text = await self.extract_text_from_file(file_path)
            # Result: "Check-in is at 3pm. Breakfast served..." (full text)
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 2: SPLIT TEXT INTO CHUNKS
            # ═══════════════════════════════════════════════════════════════
            
            # Split long text into ~500 character chunks with overlap
            chunks = await self.chunk_text(text)
            # Result: ["Check-in is at 3pm...", "Breakfast served...", ...] (15 chunks)
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 3: GENERATE EMBEDDINGS FOR ALL CHUNKS
            # ═══════════════════════════════════════════════════════════════
            
            # Log what we're doing (embedding takes time)
            logger.info(f"Generating embeddings for {len(chunks)} chunks...")
            
            # Convert all chunks to embedding vectors in one batch call
            # More efficient than converting one at a time
            embeddings = await embedding_service.embed_texts(chunks)
            # Result: [[0.234, ...], [0.245, ...], ...] (15 vectors of 384 numbers each)
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 4: PREPARE VECTORS FOR PINECONE
            # ═══════════════════════════════════════════════════════════════
            
            # Create namespace for this hotel
            # Format: "hotel_{uuid}"
            # This isolates each hotel's documents
            namespace = f"hotel_{hotel_id}"
            
            # Create vector tuples (id, embedding, metadata)
            # Pinecone needs this specific format
            vectors = []
            
            # Loop through chunks and their embeddings together
            # zip(chunks, embeddings) pairs them up:
            #   ("Check-in is at 3pm...", [0.234, -0.123, ...])
            #   ("Breakfast served...", [0.245, -0.118, ...])
            # enumerate() adds index: (0, ...), (1, ...), (2, ...)
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                # Create unique ID for this chunk
                # Format: "{hotel_id}_{filename}_{chunk_index}"
                # Example: "abc-123_hotel_faq.pdf_0"
                vector_id = f"{hotel_id}_{filename}_{idx}"
                
                # Create metadata for this chunk
                # This information will be returned with search results
                metadata = {
                    "chunk_text": chunk,  # The actual text (for display)
                    "source_doc": filename,  # Which file it came from
                    "chunk_index": idx,  # Position in original document
                    "hotel_id": hotel_id,  # Which hotel it belongs to
                    "doc_type": document_type.value  # Category (faq, rules, etc.)
                }
                
                # Add vector tuple to list
                # Format: (id, embedding_vector, metadata_dict)
                vectors.append((vector_id, embedding, metadata))
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 5: UPLOAD VECTORS TO PINECONE
            # ═══════════════════════════════════════════════════════════════
            
            # Log upload start (this takes time for network transfer)
            logger.info(f"Uploading {len(vectors)} vectors to Pinecone...")
            
            # Upload all vectors to Pinecone in the hotel's namespace
            await pinecone_service.upsert_vectors(vectors, namespace)
            # Result: Vectors are now in Pinecone and searchable!
            
            # ═══════════════════════════════════════════════════════════════
            # STEP 6: CREATE DOCUMENT METADATA RECORD IN SUPABASE
            # ═══════════════════════════════════════════════════════════════
            
            # Create document record (metadata only, not the actual content)
            # This tracks what documents have been uploaded
            document = DocumentCreate(
                hotel_id=hotel_id,  # Which hotel
                filename=filename,  # File name
                document_type=document_type,  # Category
                pinecone_namespace=namespace,  # Where to find vectors
                chunk_count=len(chunks)  # How many chunks created
            )
            
            # Save to Supabase database
            doc_record = await supabase_service.create_document(document)
            # Result: Record saved, can now track this document
            
            # Log success
            logger.info(f"Successfully processed document: {filename}")
            
            # ═══════════════════════════════════════════════════════════════
            # RETURN SUCCESS RESULT
            # ═══════════════════════════════════════════════════════════════
            
            return {
                "success": True,  # Operation succeeded
                "filename": filename,  # What we processed
                "chunks": len(chunks),  # How many chunks created
                "document_id": doc_record["id"],  # Supabase record ID
                "namespace": namespace  # Where vectors are stored
            }
            
        except Exception as e:
            # If ANYTHING goes wrong at any stage
            # Log the error for debugging (includes full stack trace)
            logger.error(f"Error processing document {filename}: {e}")
            
            # Return error result (don't crash, gracefully handle)
            return {
                "success": False,  # Operation failed
                "filename": filename,  # What we were trying to process
                "error": str(e)  # Error message for user
            }

# ═══════════════════════════════════════════════════════════════════════════
# GLOBAL SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════

# Create a single global instance of DocumentProcessor
# This happens once when this module is first imported
# All other files will import and use this same instance
#
# Why singleton?
# - Reuses the same text_splitter configuration (efficient)
# - Consistent chunking across all documents
# - Simple to use: just import and call methods
#
# Usage in other files:
#   from app.services.document_processor import document_processor
#   result = await document_processor.process_and_store_document(...)
document_processor = DocumentProcessor()
