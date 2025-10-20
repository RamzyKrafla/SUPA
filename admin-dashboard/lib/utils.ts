/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * UTILS.TS - Utility Functions
 * ═══════════════════════════════════════════════════════════════════════════════
 * 
 * PURPOSE:
 *     Common utility functions used throughout the application.
 *     Keeps code DRY (Don't Repeat Yourself).
 * 
 * CONTENTS:
 *     - cn(): Class name merging utility (for Tailwind)
 *     - formatDate(): Date formatting
 *     - formatFileSize(): File size formatting (bytes → KB/MB)
 * 
 * ═══════════════════════════════════════════════════════════════════════════════
 */

import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

/**
 * Merge Tailwind CSS classes intelligently.
 * 
 * WHAT IT DOES:
 *     Combines multiple class names and resolves conflicts.
 *     If you have conflicting classes, the last one wins.
 * 
 * WHY NEEDED:
 *     Tailwind classes can conflict (e.g., "p-2" and "p-4")
 *     twMerge() intelligently resolves these conflicts
 *     clsx() handles conditional classes and arrays
 * 
 * EXAMPLE:
 *     cn('p-2 bg-blue-500', 'p-4')
 *     // Result: 'bg-blue-500 p-4' (p-4 overrides p-2)
 *     
 *     cn('text-red-500', someCondition && 'font-bold')
 *     // Result: 'text-red-500 font-bold' (if someCondition is true)
 * 
 * USAGE IN COMPONENTS:
 *     <div className={cn(
 *       'base-classes',
 *       isPrimary && 'bg-blue-500',
 *       className  // Allow parent to override
 *     )}>
 * 
 * INPUTS:
 *     inputs: ClassValue[] - Array of class names, conditionals, objects
 * 
 * RETURNS:
 *     Merged class string with conflicts resolved
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Format a date string for display.
 * 
 * WHAT IT DOES:
 *     Converts ISO 8601 timestamp to human-readable format.
 * 
 * EXAMPLE:
 *     formatDate('2024-10-20T14:30:00Z')
 *     // Result: 'Oct 20, 2024, 2:30 PM'
 * 
 * INPUTS:
 *     dateString: ISO 8601 timestamp from database
 *     options: Intl.DateTimeFormatOptions (optional)
 * 
 * RETURNS:
 *     Formatted date string in user's locale
 */
export function formatDate(
  dateString: string,
  options: Intl.DateTimeFormatOptions = {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: 'numeric',
  }
): string {
  return new Date(dateString).toLocaleString(undefined, options)
}

/**
 * Format file size from bytes to human-readable format.
 * 
 * WHAT IT DOES:
 *     Converts bytes to KB, MB, GB with appropriate suffix.
 * 
 * EXAMPLE:
 *     formatFileSize(1024)      // '1 KB'
 *     formatFileSize(1536)      // '1.5 KB'
 *     formatFileSize(1048576)   // '1 MB'
 *     formatFileSize(5242880)   // '5 MB'
 * 
 * INPUTS:
 *     bytes: File size in bytes
 * 
 * RETURNS:
 *     Human-readable size string (e.g., '2.5 MB')
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes'
  
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

/**
 * Truncate text to specified length with ellipsis.
 * 
 * WHAT IT DOES:
 *     Shortens long text for display in UI.
 * 
 * EXAMPLE:
 *     truncate('This is a very long filename.pdf', 20)
 *     // Result: 'This is a very lo...'
 * 
 * INPUTS:
 *     text: String to truncate
 *     maxLength: Maximum length before truncation
 * 
 * RETURNS:
 *     Truncated string with '...' if needed
 */
export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength - 3) + '...'
}

/**
 * Sleep/delay function for async operations.
 * 
 * WHAT IT DOES:
 *     Pauses execution for specified milliseconds.
 *     Useful for testing loading states, rate limiting, etc.
 * 
 * EXAMPLE:
 *     console.log('Start')
 *     await sleep(2000)  // Wait 2 seconds
 *     console.log('2 seconds later')
 * 
 * INPUTS:
 *     ms: Milliseconds to sleep
 * 
 * RETURNS:
 *     Promise that resolves after delay
 */
export function sleep(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

/**
 * Get file extension from filename.
 * 
 * EXAMPLE:
 *     getFileExtension('document.pdf')    // 'pdf'
 *     getFileExtension('image.jpeg')      // 'jpeg'
 *     getFileExtension('no-extension')    // ''
 */
export function getFileExtension(filename: string): string {
  const lastDot = filename.lastIndexOf('.')
  return lastDot === -1 ? '' : filename.slice(lastDot + 1).toLowerCase()
}

/**
 * Check if file is a PDF.
 * 
 * USAGE:
 *     if (isPDF(file.name)) {
 *       // Handle PDF
 *     }
 */
export function isPDF(filename: string): boolean {
  return getFileExtension(filename) === 'pdf'
}

/**
 * Check if file is a DOCX.
 */
export function isDOCX(filename: string): boolean {
  const ext = getFileExtension(filename)
  return ext === 'docx' || ext === 'doc'
}

/**
 * Generate a unique ID (simple UUID v4).
 * 
 * WHAT IT DOES:
 *     Creates a random unique identifier.
 *     Useful for React keys, temporary IDs, etc.
 * 
 * NOTE:
 *     This is a simple implementation. For production UUIDs,
 *     use crypto.randomUUID() or a proper UUID library.
 * 
 * RETURNS:
 *     Random UUID-like string
 */
export function generateId(): string {
  return Math.random().toString(36).substring(2) + Date.now().toString(36)
}

