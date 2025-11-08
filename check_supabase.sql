-- ═══════════════════════════════════════════════════════════════════════════════
-- CHECK SUPABASE DATABASE CONTENTS
-- ═══════════════════════════════════════════════════════════════════════════════
-- 
-- Run these queries in Supabase SQL Editor to see what's in your database
-- Copy and paste each section to check different tables
--

-- ═══════════════════════════════════════════════════════════════════════════════
-- 1. CHECK ALL TABLES EXIST
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    table_name,
    table_type
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 2. COUNT RECORDS IN EACH TABLE
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    'hotels' as table_name, COUNT(*) as record_count FROM hotels
UNION ALL
SELECT 
    'documents' as table_name, COUNT(*) as record_count FROM documents
UNION ALL
SELECT 
    'chat_sessions' as table_name, COUNT(*) as record_count FROM chat_sessions
UNION ALL
SELECT 
    'messages' as table_name, COUNT(*) as record_count FROM messages
UNION ALL
SELECT 
    'hotel_users' as table_name, COUNT(*) as record_count FROM hotel_users;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 3. VIEW ALL HOTELS
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT * FROM hotels
ORDER BY created_at DESC;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 4. VIEW ALL DOCUMENTS (with hotel info)
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    d.id,
    d.filename,
    d.document_type,
    d.chunk_count,
    d.uploaded_at,
    h.name as hotel_name
FROM documents d
LEFT JOIN hotels h ON d.hotel_id = h.id
ORDER BY d.uploaded_at DESC;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 5. VIEW ALL HOTEL USERS (with hotel info)
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    hu.id as user_id,
    hu.email,
    hu.role,
    hu.created_at,
    h.name as hotel_name,
    h.id as hotel_id
FROM hotel_users hu
LEFT JOIN hotels h ON hu.hotel_id = h.id
ORDER BY hu.created_at DESC;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 6. VIEW RECENT CHAT SESSIONS
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    cs.id,
    cs.user_id,
    cs.platform,
    cs.language,
    cs.created_at,
    cs.updated_at,
    h.name as hotel_name
FROM chat_sessions cs
LEFT JOIN hotels h ON cs.hotel_id = h.id
ORDER BY cs.updated_at DESC
LIMIT 20;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 7. VIEW RECENT MESSAGES (with session info)
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    m.id,
    m.role,
    LEFT(m.content, 50) as content_preview,
    m.timestamp,
    cs.user_id,
    cs.platform,
    h.name as hotel_name
FROM messages m
LEFT JOIN chat_sessions cs ON m.session_id = cs.id
LEFT JOIN hotels h ON cs.hotel_id = h.id
ORDER BY m.timestamp DESC
LIMIT 20;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 8. AUTH USERS (if you want to see who's registered)
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    id,
    email,
    created_at,
    email_confirmed_at,
    last_sign_in_at
FROM auth.users
ORDER BY created_at DESC;

-- ═══════════════════════════════════════════════════════════════════════════════
-- 9. CHECK ROW LEVEL SECURITY POLICIES
-- ═══════════════════════════════════════════════════════════════════════════════
SELECT 
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual
FROM pg_policies
WHERE schemaname = 'public'
ORDER BY tablename, policyname;


