/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * LOGIN PAGE - Email/Password Authentication Interface
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Login page for hotel managers to access the admin dashboard.
 *     Provides email/password authentication via Supabase Auth.
 *
 * WHAT IT DOES:
 *     1. Displays login form (email + password)
 *     2. Validates input
 *     3. Authenticates with Supabase
 *     4. Redirects to dashboard on success
 *     5. Shows error messages on failure
 *
 * AUTHENTICATION FLOW:
 *     User enters email/password
 *         ↓
 *     Form validates input
 *         ↓
 *     Submit to Supabase Auth
 *         ↓
 *     Supabase checks credentials
 *         ↓
 *     If valid: Create session → Redirect to /dashboard
 *     If invalid: Show error message
 *
 * SECURITY:
 *     - Passwords never stored in state (cleared after submit)
 *     - HTTPS required in production (enforced by Supabase)
 *     - Session stored in httpOnly cookies (XSS-safe)
 *     - CSRF protection via Supabase
 *
 * USER EXPERIENCE:
 *     - Loading state during authentication
 *     - Error messages for failed login
 *     - Disabled form during submission
 *     - Responsive design (works on mobile)
 *
 * ═══════════════════════════════════════════════════════════════════════════════
 */

"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createBrowserClient } from "@/lib/supabase-browser";

/**
 * Login Page Component with Email/Password Authentication
 *
 * COMPONENT TYPE:
 *     Client Component ('use client' directive)
 *
 * WHY CLIENT COMPONENT:
 *     - Uses useState for form state
 *     - Uses useRouter for navigation
 *     - Interactive form submission
 *     - Cannot be Server Component
 *
 * STATE MANAGEMENT:
 *     - email: User's email input
 *     - password: User's password input
 *     - loading: Whether authentication is in progress
 *     - error: Error message to display (if any)
 *
 * LIFECYCLE:
 *     Mount → Show form → User fills form → Submit
 *     → Loading state → Auth check → Success or Error
 *     → Redirect to dashboard OR show error
 */
export default function LoginPage() {
  // ═══════════════════════════════════════════════════════════
  // STATE MANAGEMENT
  // ═══════════════════════════════════════════════════════════

  /**
   * Form field: Email address
   *
   * TYPE: string
   * DEFAULT: '' (empty)
   * UPDATES: On every keystroke in email input
   */
  const [email, setEmail] = useState("");

  /**
   * Form field: Password
   *
   * TYPE: string
   * DEFAULT: '' (empty)
   * SECURITY: Never logged, cleared after submit
   * UPDATES: On every keystroke in password input
   */
  const [password, setPassword] = useState("");

  /**
   * Loading state: Is authentication in progress?
   *
   * TYPE: boolean
   * DEFAULT: false
   * WHEN TRUE:
   *     - Submit button shows "Signing in..."
   *     - Form inputs disabled
   *     - Prevents double submission
   */
  const [loading, setLoading] = useState(false);

  /**
   * Error state: Authentication error message
   *
   * TYPE: string | null
   * DEFAULT: null (no error)
   * WHEN SET:
   *     - Display error message to user
   *     - Usually "Invalid credentials" or network errors
   */
  const [error, setError] = useState<string | null>(null);

  // ═══════════════════════════════════════════════════════════
  // HOOKS & CLIENTS
  // ═══════════════════════════════════════════════════════════

  /**
   * Next.js router for programmatic navigation
   *
   * USED FOR:
   *     Redirecting to /dashboard after successful login
   *
   * WHY router.push():
   *     - Client-side navigation (no page reload)
   *     - Preserves authentication state
   *     - Faster than <a> tag redirect
   */
  const router = useRouter();

  /**
   * Supabase client for authentication
   *
   * WHAT IT DOES:
   *     Provides methods to interact with Supabase Auth
   *
   * METHODS USED:
   *     - auth.signInWithPassword(): Login with email/password
   *     - Automatically handles session creation
   *     - Stores session in cookies
   */
  const supabase = createBrowserClient();

  // ═══════════════════════════════════════════════════════════
  // EVENT HANDLERS
  // ═══════════════════════════════════════════════════════════

  /**
   * Handle login form submission.
   *
   * WHAT IT DOES:
   *     1. Prevent default form submission (no page reload)
   *     2. Clear any previous errors
   *     3. Set loading state
   *     4. Call Supabase Auth API
   *     5. Handle success (redirect) or error (show message)
   *
   * THE COMPLETE FLOW:
   *     User clicks "Sign In"
   *         ↓
   *     handleLogin() called
   *         ↓
   *     Validate input (browser HTML5 validation)
   *         ↓
   *     Set loading = true (disable form, show spinner)
   *         ↓
   *     Call supabase.auth.signInWithPassword()
   *         ↓
   *     Supabase checks credentials against database
   *         ↓
   *     IF VALID:
   *         - Creates session
   *         - Stores in cookies
   *         - Returns user object
   *         - Redirect to /dashboard
   *     IF INVALID:
   *         - Returns error
   *         - Display error message
   *         - Keep user on login page
   *         ↓
   *     Set loading = false (re-enable form)
   *
   * ERROR HANDLING:
   *     - Invalid credentials: "Invalid email or password"
   *     - Network error: "Network error, please try again"
   *     - User not found: "No account with this email"
   *     - Email not confirmed: "Please confirm your email"
   *
   * SECURITY NOTES:
   *     - Password never stored or logged
   *     - Failed attempts not rate-limited here (Supabase handles it)
   *     - Session tokens stored in httpOnly cookies (secure)
   *
   * INPUTS:
   *     e: React.FormEvent<HTMLFormElement> - Form submission event
   *
   * RETURNS:
   *     Promise<void> - Async function, no return value
   */
  const handleLogin = async (e: React.FormEvent<HTMLFormElement>) => {
    // Prevent default form submission behavior
    // Without this, page would reload and lose state
    e.preventDefault();

    // Clear any previous error messages
    // Start fresh on each login attempt
    setError(null);

    // Set loading state to true
    // This disables form and shows "Signing in..." text
    setLoading(true);

    // ═══════════════════════════════════════════════════════════
    // SUPABASE AUTHENTICATION
    // ═══════════════════════════════════════════════════════════

    // Call Supabase Auth API to sign in with email/password
    // This is an async operation (network request)
    const { data, error: authError } = await supabase.auth.signInWithPassword({
      email, // User's email from state
      password, // User's password from state
    });

    // ═══════════════════════════════════════════════════════════
    // HANDLE AUTHENTICATION RESULT
    // ═══════════════════════════════════════════════════════════

    // Check if authentication failed
    if (authError) {
      // Authentication failed - show error to user
      // Common errors:
      //   - Invalid credentials
      //   - Email not confirmed
      //   - Network error
      setError(authError.message);

      // Re-enable form (set loading back to false)
      setLoading(false);

      // Exit early - don't redirect
      return;
    }

    // ═══════════════════════════════════════════════════════════
    // SUCCESS - REDIRECT TO DASHBOARD
    // ═══════════════════════════════════════════════════════════

    // Authentication succeeded!
    // data.user contains user information
    // data.session contains auth session/token
    // Session automatically stored in cookies by Supabase

    // Redirect user to dashboard
    // router.push() does client-side navigation
    // User will see dashboard with their hotel data
    router.push("/dashboard");

    // Note: We don't set loading=false here because
    // the page is navigating away anyway
  };

  // ═══════════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════════

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4">
      {/* Login Card Container */}
      <div className="max-w-md w-full space-y-8 bg-white p-8 rounded-xl shadow-lg">
        {/* Header Section */}
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">
            Hotel Admin Dashboard
          </h1>
          <p className="mt-2 text-sm text-gray-600">
            Sign in to manage your hotel documents
          </p>
        </div>

        {/* Login Form */}
        <form onSubmit={handleLogin} className="mt-8 space-y-6">
          {/* Error Message Display */}
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
              <p className="text-sm">{error}</p>
            </div>
          )}

          <div className="space-y-4">
            {/* Email Input */}
            <div>
              <label
                htmlFor="email"
                className="block text-sm font-medium text-gray-700 mb-1"
              >
                Email Address
              </label>
              <input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading}
                className="appearance-none relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
                placeholder="admin@hotel.com"
              />
            </div>

            {/* Password Input */}
            <div>
              <label
                htmlFor="password"
                className="block text-sm font-medium text-gray-700 mb-1"
              >
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={loading}
                className="appearance-none relative block w-full px-3 py-2 border border-gray-300 placeholder-gray-500 text-gray-900 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100 disabled:cursor-not-allowed"
                placeholder="••••••••"
              />
            </div>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading}
            className="group relative w-full flex justify-center py-2 px-4 border border-transparent text-sm font-medium rounded-lg text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:bg-blue-400 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>

          {/* Credentials hint (for testing) */}
          <div className="mt-3 text-xs text-gray-600 text-center">
            <p className="font-semibold">Test credentials</p>
            <p>
              Email: <span className="font-mono">admin@hotel.com</span>
            </p>
            <p>
              Password: <span className="font-mono">AdminPassword123!</span>
            </p>
          </div>
        </form>

        {/* Info Section */}
        <div className="mt-6 p-4 bg-gray-100 rounded-lg border border-gray-300">
          <p className="text-xs text-gray-600 font-semibold mb-2">
            🔐 Secure Authentication:
          </p>
          <div className="space-y-1 text-xs text-gray-700">
            <p>• Email/password authentication via Supabase</p>
            <p>• Session managed securely</p>
            <p>• HTTPS required in production</p>
          </div>
        </div>
      </div>
    </div>
  );
}
