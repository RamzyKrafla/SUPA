"""
═══════════════════════════════════════════════════════════════════════════════
UPLOAD_DOCS.PY - Document Upload Script (WITH DUPLICATE PREVENTION)
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    This script uploads your hotel documents (PDFs, DOCX, TXT) to the RAG system.
    Prevents duplicate uploads automatically.

WHAT IT DOES:
    1. Checks if document already exists in Supabase
    2. Skips if already uploaded (unless --force flag used)
    3. Extracts text, chunks, embeds, and stores in Pinecone
    4. Records document info in Supabase database

HOW TO USE:
    Normal upload (skips existing):
        python upload_docs.py
    
    Force re-upload all:
        python upload_docs.py --force

═══════════════════════════════════════════════════════════════════════════════
"""

import asyncio
import sys
from pathlib import Path
from app.services.document_processor import document_processor
from app.services.supabase_service import supabase_service
from app.models.database import DocumentType

async def upload_document(file_path: str, hotel_id: str, doc_type: DocumentType):
    """
    Upload a single document to the RAG system.
    Checks if document already exists and skips it.
    Use --force flag to re-upload existing documents.
    """
    # Get filename from path
    filename = Path(file_path).name
    
    # Check for --force flag
    force_reupload = "--force" in sys.argv
    
    # Check if document already exists (unless --force)
    if not force_reupload:
        existing_docs = await supabase_service.get_documents_by_hotel(hotel_id)
        for doc in existing_docs:
            if doc['filename'] == filename:
                print(f"⏭️  Skipping: {filename} (already uploaded, use --force to re-upload)")
                return {"success": True, "skipped": True, "filename": filename}
    
    # Print status
    print(f"📄 Processing: {file_path}")
    
    # Upload the document
    result = await document_processor.process_and_store_document(
        file_path=file_path,
        hotel_id=hotel_id,
        document_type=doc_type
    )
    
    # Print result
    if result.get("success"):
        print(f"✅ Uploaded: {result['filename']} ({result['chunks']} chunks)")
    else:
        print(f"❌ Failed: {result.get('error')}")
    
    return result

async def main():
    """
    Main function that uploads all hotel documents.
    """
    
    HOTEL_ID = "1d6c6692-6c13-40c8-bf78-52451d7ae867"
    
    print("🚀 Starting document upload...")
    if "--force" in sys.argv:
        print("⚠️  FORCE MODE: Will re-upload existing documents")
    print("─" * 50)
    
    # Upload FAQ document
    await upload_document(
        "../data/hotel_docs/lacvert_faq.pdf",
        HOTEL_ID,
        DocumentType.FAQ
    )
    
    # Upload house rules document
    await upload_document(
        "../data/hotel_docs/lacvert_house_rules.pdf",
        HOTEL_ID,
        DocumentType.HOUSE_RULES
    )
    
    # Upload amenities document
    await upload_document(
        "../data/hotel_docs/lacvert_amenities.pdf",
        HOTEL_ID,
        DocumentType.AMENITIES
    )

    # Upload policies document
    await upload_document(
        "../data/hotel_docs/lacvert_policies.pdf",
        HOTEL_ID,
        DocumentType.POLICIES
    )

    # Upload directions document
    await upload_document(
        "../data/hotel_docs/lacvert_directions.pdf",
        HOTEL_ID,
        DocumentType.DIRECTIONS
    )

    # Upload other document
    await upload_document(
        "../data/hotel_docs/lacvert_other.pdf",
        HOTEL_ID,
        DocumentType.OTHER
    )
    
    print("─" * 50)
    print("✨ All documents processed!")
    print("🤖 You can now start the bot and test it")

if __name__ == "__main__":
    asyncio.run(main())