import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData();
    const file = formData.get('file') as File;
    const hotelId = formData.get('hotelId') as string;
    
    if (!file || !hotelId) {
      return NextResponse.json({ error: 'Missing file or hotelId' }, { status: 400 });
    }
    
    // Send to Python backend
    const backendFormData = new FormData();
    backendFormData.append('file', file);
    backendFormData.append('hotelId', hotelId);
    
    const backendResponse = await fetch(`${process.env.NEXT_PUBLIC_BACKEND_URL}/process-document`, {
      method: 'POST',
      body: backendFormData,
    });
    
    if (!backendResponse.ok) {
      throw new Error(`Backend error: ${backendResponse.status}`);
    }
    
    const result = await backendResponse.json();
    return NextResponse.json(result);
  } catch (error) {
    console.error('Upload error:', error);
    return NextResponse.json({ 
      success: false, 
      error: error instanceof Error ? error.message : 'Upload failed' 
    }, { status: 500 });
  }
}