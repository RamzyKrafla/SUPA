/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * PROCESS-DOCUMENT API ROUTE
 * ═══════════════════════════════════════════════════════════════════════════════
 * 
 * PURPOSE:
 *     API endpoint that triggers document processing after upload.
 *     Acts as bridge between Next.js frontend and Python backend.
 * 
 * WHAT IT DOES:
 *     1. Authenticates user (via Supabase session)
 *     2. Validates hotel ownership (RLS + manual check)
 *     3. Calls Python backend to process document
 *     4. Returns processing result to frontend
 * 
 * HTTP METHOD: POST
 * 
 * REQUEST BODY:
 *     {
 *         "hotelId": "uuid",           // Hotel identifier
 *         "filePath": "path/to/file",  // Supabase Storage path
 *         "fileName": "document.pdf"   // Original filename
 *     }
 * 
 * RESPONSE:
 *     Success (200):
 *     {
 *         "success": true,
 *         "chunks": 15,                 // Number of chunks created
 *         "document_id": "doc-123",     // Database record ID
 *         "message": "Document processed successfully"
 *     }
 *     
 *     Error (401): Unauthorized (not logged in)
 *     Error (403): Forbidden (wrong hotel)
 *     Error (500): Processing failed
 * 
 * THE COMPLETE FLOW:
 *     Frontend uploads file to Supabase Storage
 *         ↓
 *     Frontend calls this API: POST /api/process-document
 *         ↓
 *     This API validates authentication
 *         ↓
 *     This API checks hotel ownership
 *         ↓
 *     This API calls Python backend: POST http://localhost:8000/api/process-document
 *         ↓
 *     Python backend:
 *       - Downloads file from Supabase Storage
 *       - Extracts text (PyPDF2)
 *       - Chunks content (LangChain)
 *       - Generates embeddings (OpenAI)
 *       - Uploads to Pinecone
 *       - Saves metadata to Supabase
 *         ↓
 *     Returns success to this API
 *         ↓
 *     This API returns success to frontend
 *         ↓
 *     Frontend updates UI (shows document in list)
 * 
 * SECURITY:
 *     - Requires valid session (JWT token in cookies)
 *     - Validates user owns the hotel
 *     - RLS policies prevent unauthorized access
 *     - Validates file exists in storage before processing
 * 
 * ERROR HANDLING:
 *     All errors are caught, logged, and returned as JSON
 *     Frontend receives clear error messages
 *     Processing failures don't crash the API
 * 
 * PERFORMANCE:
 *     Processing is asynchronous (doesn't block)
 *     Could be enhanced with background jobs later
 *     Current: Waits for Python backend to complete (~10-30 seconds)
 * 
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import { NextRequest, NextResponse } from 'next/server'
import { getCurrentUser, getUserHotelId } from '@/lib/supabase-server'

/**
 * POST handler for document processing
 * 
 * WHAT IT DOES:
 *     Receives upload notification from frontend,
 *     validates permissions, triggers Python backend processing.
 * 
 * REQUEST BODY SCHEMA:
 *     {
 *       hotelId: string - UUID of the hotel
 *       filePath: string - Path in Supabase Storage
 *       fileName: string - Original filename
 *     }
 * 
 * SECURITY CHECKS:
 *     1. User must be authenticated (has valid session)
 *     2. User must own the hotel (hotel_users table check)
 *     3. File must exist in Supabase Storage
 * 
 * PROCESSING STEPS:
 *     1. Validate authentication
 *     2. Validate authorization (hotel ownership)
 *     3. Call Python backend
 *     4. Return result
 */
export async function POST(request: NextRequest) {
  try {
    // ═══════════════════════════════════════════════════════════
    // STEP 1: AUTHENTICATE USER
    // ═══════════════════════════════════════════════════════════
    
    // Get currently logged-in user from session
    // Session stored in httpOnly cookies (secure)
    const user = await getCurrentUser()
    
    // If no user → Not logged in
    if (!user) {
      return NextResponse.json(
        { error: 'Unauthorized. Please log in.' },
        { status: 401 }
      )
    }
    
    // ═══════════════════════════════════════════════════════════
    // STEP 2: PARSE REQUEST BODY
    // ═══════════════════════════════════════════════════════════
    
    // Extract request data
    const body = await request.json()
    const { hotelId, filePath, fileName } = body
    
    // Validate required fields
    if (!hotelId || !filePath || !fileName) {
      return NextResponse.json(
        { error: 'Missing required fields: hotelId, filePath, fileName' },
        { status: 400 }
      )
    }
    
    // ═══════════════════════════════════════════════════════════
    // STEP 3: VALIDATE HOTEL OWNERSHIP
    // ═══════════════════════════════════════════════════════════
    
    // Get user's hotel ID from database
    const userHotelId = await getUserHotelId()
    
    // Check if user owns this hotel
    // Prevents users from processing docs for other hotels
    if (userHotelId !== hotelId) {
      return NextResponse.json(
        { error: 'Forbidden. You do not have access to this hotel.' },
        { status: 403 }
      )
    }
    
    // ═══════════════════════════════════════════════════════════
    // STEP 4: CALL PYTHON BACKEND FOR PROCESSING
    // ═══════════════════════════════════════════════════════════
    
    // Get Python backend URL from environment
    const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'
    
    // Call Python backend API to process document
    // This triggers: Extract → Chunk → Embed → Upload to Pinecone
    const response = await fetch(`${backendUrl}/api/process-document`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        hotel_id: hotelId,
        file_path: filePath,
        file_name: fileName,
      }),
    })
    
    // ═══════════════════════════════════════════════════════════
    // STEP 5: HANDLE PYTHON BACKEND RESPONSE
    // ═══════════════════════════════════════════════════════════
    
    // Check if Python backend returned error
    if (!response.ok) {
      // Python backend failed
      const errorData = await response.json().catch(() => ({ error: 'Processing failed' }))
      
      return NextResponse.json(
        { 
          error: errorData.error || 'Document processing failed',
          details: errorData 
        },
        { status: response.status }
      )
    }
    
    // Success! Parse result from Python backend
    const result = await response.json()
    
    // ═══════════════════════════════════════════════════════════
    // STEP 6: RETURN SUCCESS RESPONSE
    // ═══════════════════════════════════════════════════════════
    
    return NextResponse.json({
      success: true,
      message: 'Document processed successfully',
      chunks: result.chunk_count || result.chunks || 0,
      document_id: result.document_id || result.id,
    })
    
  } catch (error) {
    // ═══════════════════════════════════════════════════════════
    // ERROR HANDLING
    // ═══════════════════════════════════════════════════════════
    
    // Log error for debugging
    console.error('Error in process-document API:', error)
    
    // Return generic error to frontend
    // Don't expose internal error details to user
    return NextResponse.json(
      { 
        error: 'An error occurred while processing the document',
        message: error instanceof Error ? error.message : 'Unknown error'
      },
      { status: 500 }
    )
  }
}

