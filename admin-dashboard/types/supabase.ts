/**
 * ═══════════════════════════════════════════════════════════════════════════════
 * SUPABASE.TS - Database Type Definitions
 * ═══════════════════════════════════════════════════════════════════════════════
 * 
 * PURPOSE:
 *     TypeScript type definitions for Supabase database schema.
 *     Provides type-safety for all database operations.
 * 
 * WHY THIS FILE:
 *     - Type-safe queries: TypeScript knows what columns exist
 *     - Autocomplete: IDE suggests available fields
 *     - Catch errors early: Type errors at compile-time, not runtime
 *     - Documentation: Types serve as schema documentation
 * 
 * HOW TO GENERATE:
 *     Ideally, these types should be auto-generated from your Supabase schema:
 *     
 *     npx supabase gen types typescript --project-id your-project-id > types/supabase.ts
 *     
 *     For now, we have manual definitions matching your backend database.
 * 
 * USAGE:
 *     import type { Database } from '@/types/supabase'
 *     import { createBrowserClient } from '@/lib/supabase'
 *     
 *     const supabase = createBrowserClient<Database>()
 *     const { data } = await supabase.from('documents').select('*')
 *     // data is now typed! TypeScript knows its structure
 * 
 * UPDATING:
 *     When you modify database schema in Supabase:
 *     1. Add/modify types here to match
 *     2. Or re-generate with supabase gen types command
 *     3. TypeScript will catch any breaking changes
 * 
 * ═══════════════════════════════════════════════════════════════════════════════
 */

/**
 * Main database type definition.
 * 
 * STRUCTURE:
 *     Database contains a 'public' schema
 *     Schema contains Tables, Views, Functions, Enums
 * 
 * WHY 'public':
 *     Postgres default schema name
 *     All your tables are in the 'public' schema
 */
export type Database = {
  public: {
    Tables: {
      /**
       * Hotels table - stores hotel information
       * 
       * RELATIONSHIPS:
       *     hotels (1) ──< documents (many)
       *     hotels (1) ──< chat_sessions (many)
       *     hotels (1) ──< hotel_users (many)
       */
      hotels: {
        Row: {
          id: string  // UUID primary key
          name: string  // Hotel name (e.g., "Lac Vert Hotel")
          location: string  // Location (e.g., "Lebanon")
          contact_info: string | null  // Contact details (optional)
          created_at: string  // ISO 8601 timestamp
        }
        Insert: {
          id?: string  // Optional on insert (auto-generated)
          name: string
          location: string
          contact_info?: string | null
          created_at?: string  // Optional (defaults to NOW())
        }
        Update: {
          id?: string
          name?: string
          location?: string
          contact_info?: string | null
          created_at?: string
        }
      }
      
      /**
       * Documents table - metadata about uploaded documents
       * 
       * NOTE:
       *     Actual document files stored in Supabase Storage
       *     Actual embeddings stored in Pinecone
       *     This table only tracks metadata
       */
      documents: {
        Row: {
          id: string  // UUID primary key
          hotel_id: string  // FK to hotels
          filename: string  // Original filename
          document_type: string  // Type (faq, policies, etc.)
          pinecone_namespace: string  // Pinecone namespace
          chunk_count: number  // How many chunks created
          uploaded_at: string  // When uploaded
        }
        Insert: {
          id?: string
          hotel_id: string
          filename: string
          document_type: string
          pinecone_namespace: string
          chunk_count?: number
          uploaded_at?: string
        }
        Update: {
          id?: string
          hotel_id?: string
          filename?: string
          document_type?: string
          pinecone_namespace?: string
          chunk_count?: number
          uploaded_at?: string
        }
      }
      
      /**
       * Chat sessions table - tracks conversations
       */
      chat_sessions: {
        Row: {
          id: string  // UUID primary key
          hotel_id: string  // FK to hotels
          user_id: string  // Telegram/WhatsApp user ID
          platform: string  // "telegram" or "whatsapp"
          language: string  // ISO 639-1 code (e.g., "en")
          created_at: string
          updated_at: string
        }
        Insert: {
          id?: string
          hotel_id: string
          user_id: string
          platform: string
          language?: string
          created_at?: string
          updated_at?: string
        }
        Update: {
          id?: string
          hotel_id?: string
          user_id?: string
          platform?: string
          language?: string
          created_at?: string
          updated_at?: string
        }
      }
      
      /**
       * Messages table - individual chat messages
       */
      messages: {
        Row: {
          id: string  // UUID primary key
          session_id: string  // FK to chat_sessions
          role: string  // "user" or "assistant"
          content: string  // Message text
          sources: any  // JSONB array of source document IDs
          timestamp: string
        }
        Insert: {
          id?: string
          session_id: string
          role: string
          content: string
          sources?: any
          timestamp?: string
        }
        Update: {
          id?: string
          session_id?: string
          role?: string
          content?: string
          sources?: any
          timestamp?: string
        }
      }
      
      /**
       * Hotel users table - links auth.users to hotels
       * 
       * PURPOSE:
       *     Connects Supabase Auth users to hotel records
       *     One user → one hotel (for now)
       *     Future: Could support multiple hotels per user
       */
      hotel_users: {
        Row: {
          id: string  // FK to auth.users (UUID)
          hotel_id: string  // FK to hotels
          email: string  // User email (for display)
          role: string  // User role ("manager", "owner", etc.)
          created_at: string
        }
        Insert: {
          id: string  // Must match auth.users.id
          hotel_id: string
          email: string
          role?: string  // Defaults to "manager"
          created_at?: string
        }
        Update: {
          id?: string
          hotel_id?: string
          email?: string
          role?: string
          created_at?: string
        }
      }
    }
    
    /**
     * Database views (none currently defined)
     */
    Views: {
      [_ in never]: never
    }
    
    /**
     * Database functions (none currently defined)
     */
    Functions: {
      [_ in never]: never
    }
    
    /**
     * Database enums (none currently defined)
     */
    Enums: {
      [_ in never]: never
    }
  }
}

/**
 * Helper type to get table row type
 * 
 * USAGE:
 *     type Hotel = Tables<'hotels'>
 *     // Hotel is now typed as hotels.Row
 */
export type Tables<T extends keyof Database['public']['Tables']> =
  Database['public']['Tables'][T]['Row']

/**
 * Helper type to get table insert type
 * 
 * USAGE:
 *     type NewHotel = InsertTables<'hotels'>
 *     // NewHotel is typed for insert operation
 */
export type InsertTables<T extends keyof Database['public']['Tables']> =
  Database['public']['Tables'][T]['Insert']

/**
 * Helper type to get table update type
 * 
 * USAGE:
 *     type HotelUpdate = UpdateTables<'hotels'>
 *     // HotelUpdate is typed for update operation
 */
export type UpdateTables<T extends keyof Database['public']['Tables']> =
  Database['public']['Tables'][T]['Update']

