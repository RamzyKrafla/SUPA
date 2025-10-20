/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * SUPABASE-BROWSER.TS - Browser-Side Supabase Client
 * ═══════════════════════════════════════════════════════════════════════════════
 * 
 * PURPOSE:
 *     Supabase client configuration for use in React components (client-side).
 *     This file is safe to import in 'use client' components.
 * 
 * WHY SEPARATE FILE:
 *     Client components can't import server-only modules (like 'next/headers').
 *     This file contains only browser-safe code.
 * 
 * USAGE:
 *     'use client'
 *     import { createBrowserClient } from '@/lib/supabase-browser'
 *     
 *     const supabase = createBrowserClient()
 *     await supabase.auth.signInWithPassword({ email, password })
 * 
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import { createBrowserClient as createClient } from '@supabase/ssr'
import type { Database } from '@/types/supabase'

/**
 * Create a Supabase client for browser-side usage.
 * 
 * WHAT IT DOES:
 *     Creates a Supabase client configured for use in React components
 *     and client-side code. Automatically handles authentication via cookies.
 * 
 * WHEN TO USE:
 *     - React components (useState, useEffect, etc.)
 *     - Client-side event handlers
 *     - Browser-based operations
 *     - Any 'use client' component
 * 
 * AUTHENTICATION:
 *     Automatically reads session from cookies.
 *     If user is logged in, all queries are authenticated.
 *     RLS policies apply based on authenticated user.
 * 
 * RETURNS:
 *     Supabase client instance configured for browser use
 * 
 * EXAMPLE:
 *     'use client'
 *     import { createBrowserClient } from '@/lib/supabase-browser'
 *     
 *     export default function MyComponent() {
 *       const supabase = createBrowserClient()
 *       
 *       async function loadData() {
 *         const { data } = await supabase
 *           .from('documents')
 *           .select('*')
 *         
 *         console.log(data)  // Only user's hotel documents (RLS enforced)
 *       }
 *     }
 * 
 * SECURITY:
 *     - Uses anon key (safe for browser)
 *     - RLS policies always enforced
 *     - Session stored in httpOnly cookies (XSS-safe)
 */
export function createBrowserClient() {
  return createClient<Database>(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  )
}

