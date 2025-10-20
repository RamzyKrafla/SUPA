/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * SUPABASE-SERVER.TS - Server-Side Supabase Client
 * ═══════════════════════════════════════════════════════════════════════════════
 * 
 * PURPOSE:
 *     Supabase client configuration for use in Server Components and API routes.
 *     This file contains server-only code (uses 'next/headers').
 * 
 * WHY SEPARATE FILE:
 *     Server-only modules can't be imported in client components.
 *     This file is for server-side code only.
 * 
 * USAGE:
 *     // In API routes or Server Components (no 'use client')
 *     import { createServerClient, getCurrentUser } from '@/lib/supabase-server'
 *     
 *     const supabase = await createServerClient()
 *     const user = await getCurrentUser()
 * 
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import { createServerClient as createClient } from '@supabase/ssr'
import { cookies } from 'next/headers'
import type { Database } from '@/types/supabase'

/**
 * Create a Supabase client for server-side usage.
 * 
 * WHAT IT DOES:
 *     Creates a Supabase client configured for use in API routes and
 *     Server Components. Handles authentication via cookies.
 * 
 * WHEN TO USE:
 *     - API routes (app/api/...route.ts)
 *     - Server Components (no 'use client')
 *     - Server Actions
 *     - Any code that runs on the server
 * 
 * AUTHENTICATION:
 *     Reads session from cookies automatically.
 *     Server-side, so can access httpOnly cookies.
 * 
 * RETURNS:
 *     Supabase client instance configured for server use
 * 
 * EXAMPLE:
 *     // In API route
 *     import { createServerClient } from '@/lib/supabase-server'
 *     
 *     export async function GET() {
 *       const supabase = await createServerClient()
 *       
 *       const { data } = await supabase
 *         .from('documents')
 *         .select('*')
 *       
 *       return Response.json(data)
 *     }
 */
export async function createServerClient() {
  const cookieStore = await cookies()
  
  return createClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        get(name: string) {
          return cookieStore.get(name)?.value
        },
        set(name: string, value: string, options: any) {
          try {
            cookieStore.set({ name, value, ...options })
          } catch {
            // Ignore errors in read-only context
          }
        },
        remove(name: string, options: any) {
          try {
            cookieStore.set({ name, value: '', ...options })
          } catch {
            // Ignore errors in read-only context
          }
        },
      },
    }
  )
}

/**
 * Get the currently authenticated user.
 * 
 * RETURNS:
 *     User object if authenticated, null if not
 */
export async function getCurrentUser() {
  const supabase = await createServerClient()
  
  const {
    data: { user },
  } = await supabase.auth.getUser()
  
  return user
}

/**
 * Get the hotel ID for the currently authenticated user.
 * 
 * RETURNS:
 *     Hotel UUID if user is associated with a hotel, null otherwise
 */
export async function getUserHotelId(): Promise<string | null> {
  const user = await getCurrentUser()
  
  if (!user) {
    return null
  }
  
  const supabase = await createServerClient()
  
  const { data, error } = await supabase
    .from('hotel_users')
    .select('hotel_id')
    .eq('id', user.id)
    .single()
  
  if (error || !data) {
    return null
  }
  
  return (data as any).hotel_id
}

