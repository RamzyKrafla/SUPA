"""
═══════════════════════════════════════════════════════════════════════════════
UPLOAD_DOCS.PY - Document Upload Script
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This script uploads your hotel documents (PDFs, DOCX, TXT) to the RAG system.
    It processes documents, creates embeddings, and stores them in Pinecone.

WHAT IT DOES:
    1. Reads document files from data/hotel_docs/
    2. Extracts text from each document
    3. Splits text into chunks (500 characters each)
    4. Converts chunks to vector embeddings
    5. Uploads embeddings to Pinecone with metadata
    6. Records document info in Supabase database

HOW TO USE:
    1. Put your documents in: ../data/hotel_docs/
    2. Update the HOTEL_ID below (get from Supabase after creating hotel)
    3. List your documents in the main() function
    4. Run: python upload_docs.py

EXAMPLE:
    python upload_docs.py
    
    Output:
        Processing: hotel_faq.pdf
        Uploaded: {'success': True, 'chunks': 15, ...}
        Processing: house_rules.pdf
        Uploaded: {'success': True, 'chunks': 8, ...}

═══════════════════════════════════════════════════════════════════════════════
"""

# Import asyncio for running asynchronous functions
import asyncio
# Import the document processor service
from app.services.document_processor import document_processor
# Import document type enum for categorizing documents
from app.models.database import DocumentType

async def upload_document(file_path: str, hotel_id: str, doc_type: DocumentType):
    """
    Upload a single document to the RAG system.
    
    WHAT IT DOES:
        - Processes the document (extract text, chunk, embed)
        - Uploads vectors to Pinecone
        - Creates database record in Supabase
    
    INPUTS:
        file_path: Path to the document file (e.g., "../data/hotel_docs/faq.pdf")
        hotel_id: UUID of your hotel from Supabase (e.g., "abc-123-xyz")
        doc_type: Type of document (FAQ, HOUSE_RULES, AMENITIES, etc.)
    
    OUTPUTS:
        Prints upload result to console
    
    SIDE EFFECTS:
        - Creates vectors in Pinecone
        - Creates record in Supabase documents table
    """
    
    # Print status message showing which file is being processed
    print(f"📄 Processing: {file_path}")
    
    # Call the document processor to handle the upload
    # This is an async function, so we use 'await'
    result = await document_processor.process_and_store_document(
        file_path=file_path,      # Path to the file
        hotel_id=hotel_id,        # Your hotel's UUID
        document_type=doc_type    # Category of document
    )
    
    # Print the result showing success/failure and details
    if result.get("success"):
        # Success - show chunks created
        print(f"✅ Uploaded: {result['filename']} ({result['chunks']} chunks)")
    else:
        # Failure - show error
        print(f"❌ Failed: {result.get('error')}")
    
    # Return the full result dictionary
    return result

async def main():
    """
    Main function that uploads all hotel documents.
    
    WHAT TO DO:
        1. Replace HOTEL_ID with your actual hotel UUID from Supabase
        2. Add/remove upload_document calls for your documents
        3. Make sure file paths are correct
    
    INPUTS:
        None
    
    OUTPUTS:
        Prints progress to console
    
    SIDE EFFECTS:
        Uploads all specified documents to Pinecone and Supabase
    """
    
    # ═══════════════════════════════════════════════════════════════════════
    # CONFIGURATION - UPDATE THESE VALUES!
    # ═══════════════════════════════════════════════════════════════════════
    
    # Replace this with your actual hotel ID from Supabase
    # To get this:
    #   1. Go to Supabase SQL Editor
    #   2. Run: SELECT id FROM hotels;
    #   3. Copy the UUID
    HOTEL_ID = "1d6c6692-6c13-40c8-bf78-52451d7ae867"  # ← CHANGE THIS!
    
    # ═══════════════════════════════════════════════════════════════════════
    # DOCUMENT UPLOADS - Add your documents here
    # ═══════════════════════════════════════════════════════════════════════
    
    print("🚀 Starting document upload...")
    print("─" * 50)
    
    # Upload FAQ document
    # Change the file path to match your actual file
    await upload_document(
        "../data/hotel_docs/lacvert_faq.pdf",  # Path to your FAQ file
        HOTEL_ID,                             # Your hotel ID
        DocumentType.FAQ                      # Document category
    )
    
    # Upload house rules document
    await upload_document(
        "../data/hotel_docs/lacvert_house_rules.pdf",  # Path to your rules file
        HOTEL_ID,                               # Your hotel ID
        DocumentType.HOUSE_RULES                # Document category
    )
    
    # Upload amenities document
    await upload_document(
        "../data/hotel_docs/lacvert_amenities.pdf",  # Path to your amenities file
        HOTEL_ID,                             # Your hotel ID
        DocumentType.AMENITIES                # Document category
    )

    # Upload policies document
    await upload_document(
        "../data/hotel_docs/lacvert_policies.pdf",  # Path to your policies file
        HOTEL_ID,
        DocumentType.POLICIES
    )

    # Upload directions document
    await upload_document(
        "../data/hotel_docs/lacvert_directions.txt",  # Path to your directions file
        HOTEL_ID,                              # Your hotel ID
        DocumentType.DIRECTIONS                # Document category
    )

    # Upload other document
    await upload_document(
        "../data/hotel_docs/lacvert_other.pdf",     # Path to your other file
        HOTEL_ID,                                   # Your hotel ID
        DocumentType.OTHER                          # Document category
    )
    # Add more documents as needed:
    # await upload_document(
    #     "../data/hotel_docs/policies.pdf",
    #     HOTEL_ID,
    #     DocumentType.POLICIES
    # )
    
    # Print completion message
    print("─" * 50)
    print("✨ All documents uploaded successfully!")
    print("🤖 You can now start the bot and test it")

# This block runs when you execute this file directly
if __name__ == "__main__":
    # Run the async main function
    # asyncio.run() handles all the async/await complexity
    asyncio.run(main())

