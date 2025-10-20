# 🏨 Hotel Admin Dashboard

A modern web interface for hotel managers to upload and manage documents for the AI concierge bot.

---

## 🎯 **What This Does**

Allows hotel managers to:

- **Upload documents** (PDFs/DOCX) via drag-and-drop
- **View uploaded documents** with metadata
- **Track processing status** in real-time
- **Manage bot knowledge base** without coding

**How it works:** Upload → Process → Embed → Bot uses it immediately!

---

## ✨ **Features**

- ✅ **Drag & Drop Upload** - Intuitive file upload
- ✅ **Automatic Processing** - Documents auto-process into RAG system
- ✅ **Real-time Progress** - See upload/processing status
- ✅ **Secure Authentication** - Supabase Auth with RLS
- ✅ **Hotel Isolation** - Each hotel sees only their documents
- ✅ **Responsive Design** - Works on desktop, tablet, mobile
- ✅ **TypeScript** - Full type safety
- ✅ **Thoroughly Documented** - Every file comprehensively explained

---

## 🚀 **Quick Start**

### **Prerequisites:**

- Node.js 18+
- npm or yarn
- Supabase account
- Python backend running (port 8000)

### **Installation:**

```bash
# 1. Navigate to admin-dashboard
cd admin-dashboard

# 2. Install dependencies
npm install

# 3. Create .env.local file
cp .env.example .env.local
# Edit .env.local with your credentials

# 4. Run development server
npm run dev

# 5. Open http://localhost:3000
```

---

## ⚙️ **Configuration**

### **Environment Variables:**

Create `.env.local` in the root directory:

```bash
# Supabase Configuration
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-key

# Python Backend URL
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# App Configuration
NODE_ENV=development
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

### **Database Setup:**

Run this SQL in Supabase SQL Editor:

```sql
-- Create hotel_users table
CREATE TABLE IF NOT EXISTS hotel_users (
    id UUID REFERENCES auth.users(id) PRIMARY KEY,
    hotel_id UUID REFERENCES hotels(id) NOT NULL,
    email TEXT NOT NULL,
    role TEXT DEFAULT 'manager',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row Level Security
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE hotel_users ENABLE ROW LEVEL SECURITY;

-- Create RLS policies
CREATE POLICY "Users can view their hotel's documents"
ON documents FOR SELECT
USING (hotel_id IN (
    SELECT hotel_id FROM hotel_users WHERE id = auth.uid()
));

CREATE POLICY "Users can insert documents for their hotel"
ON documents FOR INSERT
WITH CHECK (hotel_id IN (
    SELECT hotel_id FROM hotel_users WHERE id = auth.uid()
));
```

### **Create First User:**

```sql
-- After creating user via Supabase Auth dashboard
INSERT INTO hotel_users (id, hotel_id, email, role)
VALUES (
    'auth-user-uuid',  -- From auth.users
    'hotel-uuid',      -- From hotels table
    'manager@hotel.com',
    'manager'
);
```

---

## 📁 **Project Structure**

```
admin-dashboard/
├── app/                    # Next.js 14 App Router
│   ├── layout.tsx          # Root layout
│   ├── login/page.tsx      # Login page
│   ├── dashboard/page.tsx  # Main dashboard
│   └── api/                # API routes
├── components/             # React components
│   ├── ui/                 # Reusable UI
│   └── dashboard/          # Dashboard-specific
├── lib/                    # Utilities
│   ├── supabase.ts         # Supabase client
│   └── utils.ts            # Helper functions
├── types/                  # TypeScript types
└── PROJECT_STRUCTURE.md    # Detailed architecture
```

See [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) for detailed documentation.

---

## 🔄 **How It Works**

### **Upload Flow:**

```
1. User logs in → Supabase Auth
2. User drags PDF → FileUploader component
3. File uploads → Supabase Storage (hotel-documents bucket)
4. API route called → /api/process-document
5. Python backend triggered → Process document
   - Extract text
   - Chunk content
   - Generate embeddings (OpenAI)
   - Upload to Pinecone
6. Success → Document appears in list
7. Bot can now answer questions from this document!
```

### **Authentication:**

- **Supabase Auth** for user management
- **Row Level Security** for data isolation
- **httpOnly cookies** for session storage
- **Hotel-scoped access** - users see only their data

---

## 🛠️ **Development**

### **Commands:**

```bash
npm run dev          # Start dev server (localhost:3000)
npm run build        # Build for production
npm run start        # Start production server
npm run lint         # Run ESLint
npm run type-check   # Check TypeScript
```

### **Tech Stack:**

- **Framework:** Next.js 14 (App Router)
- **Language:** TypeScript
- **Styling:** Tailwind CSS
- **Auth:** Supabase Auth
- **Database:** Supabase (PostgreSQL)
- **Storage:** Supabase Storage
- **State:** React useState/useEffect
- **Forms:** React controlled components

---

## 🧪 **Testing**

### **Manual Testing:**

1. **Login Flow:**

   - Visit /login
   - Enter credentials
   - Verify redirect to /dashboard
   - Check cookies set

2. **Upload Flow:**

   - Drag PDF to dropzone
   - Verify progress bar
   - Check file appears in list
   - Verify in Supabase Storage

3. **Authorization:**
   - Login as Hotel A user
   - Verify only Hotel A documents visible
   - Cannot access Hotel B data

---

## 🚀 **Deployment**

### **Vercel (Recommended):**

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Add environment variables in Vercel dashboard
```

### **Manual Deployment:**

```bash
# Build
npm run build

# Start
npm start

# Or use Docker
docker build -t admin-dashboard .
docker run -p 3000:3000 admin-dashboard
```

### **Production Checklist:**

- [ ] Set all environment variables
- [ ] Enable HTTPS (automatic on Vercel)
- [ ] Configure CORS in Python backend
- [ ] Set up Supabase Storage bucket
- [ ] Enable RLS policies
- [ ] Test authentication flow
- [ ] Test file uploads
- [ ] Monitor logs

---

## 🔐 **Security**

### **Best Practices Implemented:**

✅ **Authentication:**

- Supabase Auth (industry-standard)
- httpOnly cookies (XSS-safe)
- CSRF protection

✅ **Authorization:**

- Row Level Security (RLS)
- Server-side validation
- Hotel-scoped queries

✅ **Data Protection:**

- Environment variables for secrets
- No hardcoded credentials
- Secure API routes

✅ **File Upload:**

- File type validation
- Size limits (10MB default)
- Unique file paths (prevent collisions)

---

## 📚 **Documentation**

Every file is comprehensively documented:

- **File-level docs** - Purpose, usage, dependencies
- **Function docs** - What, why, how, inputs, outputs
- **Inline comments** - Step-by-step explanation
- **Type definitions** - All types documented
- **Examples** - Usage examples throughout

**Example:**

```typescript
/**
 * ═══════════════════════════════════════════════════════════
 * COMPONENT.TSX - Short Description
 * ═══════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     Detailed explanation...
 *
 * USAGE:
 *     How to use it...
 *
 * ═══════════════════════════════════════════════════════════
 */
```

---

## 🐛 **Troubleshooting**

### **Common Issues:**

**Login not working:**

- Check SUPABASE_URL and keys in .env.local
- Verify user exists in auth.users
- Check hotel_users record exists

**Upload failing:**

- Verify Supabase Storage bucket exists: `hotel-documents`
- Check bucket permissions (authenticated users can insert)
- Ensure Python backend is running

**Documents not appearing:**

- Check RLS policies are set up
- Verify hotel_id matches in hotel_users table
- Check browser console for errors

**Python backend connection:**

- Ensure backend running on correct port
- Check NEXT_PUBLIC_BACKEND_URL matches
- Verify CORS enabled in FastAPI

---

## 🔗 **Integration with Existing System**

This dashboard integrates seamlessly with your existing RAG system:

### **What Stays the Same:**

- ✅ Python backend
- ✅ Pinecone embeddings
- ✅ Supabase database
- ✅ OpenAI API
- ✅ Telegram bot

### **What's New:**

- ✨ Web interface for uploads
- ✨ User authentication
- ✨ Visual document management
- ✨ No more Python scripts for uploads

### **Connection Point:**

Dashboard calls your Python backend via API:

```
Next.js → POST /api/process-document → Python Backend
                                          ↓
                                    Existing logic:
                                    - Extract text
                                    - Chunk
                                    - Embed
                                    - Upload to Pinecone
```

---

## 📞 **Support**

For issues or questions:

1. Check [PROJECT_STRUCTURE.md](./PROJECT_STRUCTURE.md) for detailed architecture
2. Review inline documentation in code files
3. Check Supabase dashboard for database/auth issues
4. Verify Python backend logs

---

## 📝 **License**

Same as parent project (AI Hotel Concierge system).

---

## 🎉 **Next Steps**

After setup:

1. **Create First User:**

   - Supabase Auth → Add user
   - Link to hotel in hotel_users table

2. **Upload Test Document:**

   - Login to dashboard
   - Drag PDF to upload
   - Verify processing

3. **Test Bot:**

   - Ask bot question from uploaded document
   - Verify bot cites the new document

4. **Scale:**
   - Add more users
   - Upload more documents
   - Deploy to production

---

**Built to integrate perfectly with your existing RAG system!** 🚀
