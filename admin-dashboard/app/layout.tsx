/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * LAYOUT.TSX - Root Application Layout
 * ═══════════════════════════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Root layout component that wraps the entire application.
 *     Provides common structure, fonts, and global styles.
 *
 * WHAT IT DOES:
 *     - Sets up HTML document structure
 *     - Imports global CSS (Tailwind)
 *     - Defines fonts
 *     - Wraps all pages with common layout
 *
 * NEXT.JS APP ROUTER:
 *     In Next.js 14+ App Router, layout.tsx defines the shell of a route.
 *     All pages inside this directory inherit this layout.
 *
 *     Structure:
 *         app/
 *         ├── layout.tsx           ← This file (wraps everything)
 *         ├── page.tsx             ← Home page
 *         ├── login/
 *         │   └── page.tsx         ← Login page (uses this layout)
 *         └── dashboard/
 *             └── page.tsx         ← Dashboard (uses this layout)
 *
 * METADATA:
 *     Next.js 14 uses metadata exports for SEO.
 *     Defines page title, description, icons, etc.
 *
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

/**
 * Load Inter font from Google Fonts.
 *
 * WHAT IT DOES:
 *     Inter is a clean, modern sans-serif font.
 *     Loaded from Google Fonts CDN.
 *
 * SUBSETS:
 *     'latin' covers English and most European languages.
 *     Add 'latin-ext', 'cyrillic' for other languages if needed.
 *
 * OPTIMIZATION:
 *     Next.js automatically optimizes font loading:
 *     - Downloads and self-hosts fonts
 *     - No external requests at runtime
 *     - Improves performance and privacy
 */
const inter = Inter({ subsets: ["latin"] });

/**
 * Page metadata for SEO and browser.
 *
 * FIELDS:
 *     title: Browser tab title, search results
 *     description: Meta description for search engines
 *
 * DYNAMIC METADATA:
 *     For page-specific metadata, use generateMetadata() function
 *     in each page.tsx file.
 */
export const metadata: Metadata = {
  title: "Hotel Admin Dashboard",
  description: "Manage hotel documents and AI assistant configuration",
};

/**
 * Root layout component.
 *
 * WHAT IT DOES:
 *     Wraps entire application with HTML structure and common styles.
 *
 * PROPS:
 *     children: React node (the actual page content)
 *
 * STRUCTURE:
 *     <html>                      ← Document root
 *       <body className={...}>    ← Body with font applied
 *         {children}              ← Page content goes here
 *       </body>
 *     </html>
 *
 * STYLING:
 *     inter.className: Applies Inter font
 *     antialiased: Smoother font rendering
 *     min-h-screen: Minimum height 100vh (full screen)
 *     bg-gray-50: Light gray background
 *
 * WHY MINIMAL:
 *     Root layout stays minimal.
 *     Page-specific layouts (nav, sidebar) go in nested layouts.
 *
 * EXAMPLE:
 *     When user visits /dashboard:
 *
 *     <html>
 *       <body>
 *         <Dashboard /> ← children prop contains this
 *       </body>
 *     </html>
 */
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body
        className={`${inter.className} antialiased min-h-screen bg-gray-50`}
      >
        {children}
      </body>
    </html>
  );
}
