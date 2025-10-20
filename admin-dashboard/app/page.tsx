/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * PAGE.TSX - Home Page (Root Route)
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Root home page that redirects users based on authentication status.
 *
 * WHAT IT DOES:
 *     - Checks if user is logged in
 *     - If logged in → Redirect to /dashboard
 *     - If not logged in → Redirect to /login
 *
 * WHY SIMPLE:
 *     This is just a router page. Real content is in /login and /dashboard.
 *     No need for fancy UI here - just redirect logic.
 *
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import { redirect } from "next/navigation";
import { getCurrentUser } from "@/lib/supabase-server";

/**
 * Home page component (Server Component)
 *
 * COMPONENT TYPE:
 *     Server Component (no 'use client')
 *
 * WHY SERVER COMPONENT:
 *     - Can call getCurrentUser() (server-side only)
 *     - Redirect happens before page loads (faster)
 *     - No client-side JavaScript needed
 *
 * THE FLOW:
 *     User visits http://localhost:3000
 *         ↓
 *     This component runs on server
 *         ↓
 *     Check authentication
 *         ↓
 *     Redirect appropriately
 *         ↓
 *     User never sees this page (instant redirect)
 */
export default async function HomePage() {
  // Check if user is authenticated
  // This runs on the server, so it's fast and secure
  const user = await getCurrentUser();

  // If user is logged in, send them to dashboard
  if (user) {
    redirect("/dashboard");
  }

  // If not logged in, send them to login page
  redirect("/login");
}
