# 🏗️ Hotel Admin Dashboard - Project Structure

## 📋 Overview

This is the web-based admin dashboard for hotel managers to upload and manage documents for the AI concierge bot.

**Purpose:** Provide a drag-and-drop interface for document uploads that automatically integrate into the RAG system.

**Tech Stack:**

- **Frontend:** Next.js 14 (App Router), React, TypeScript
- **Styling:** Tailwind CSS
- **Authentication:** Supabase Auth
- **Database:** Supabase (PostgreSQL)
- **File Storage:** Supabase Storage
- **Backend Processing:** Python (existing backend)

---

## 📁 Directory Structure

```
admin-dashboard/
├── app/                          # Next.js 14 App Router
│   ├── layout.tsx                # Root layout (wraps all pages)
│   ├── page.tsx                  # Home page (redirects to login/dashboard)
│   ├── login/
│   │   └── page.tsx              # Login page (Supabase Auth)
│   ├── dashboard/
│   │   ├── layout.tsx            # Dashboard-specific layout
│   │   └── page.tsx              # Main dashboard (file upload + list)
│   ├── api/
│   │   └── process-document/
│   │       └── route.ts          # API route to trigger Python backend
│   └── globals.css               # Global styles (Tailwind)
│
├── components/                   # React components
│   ├── ui/                       # Reusable UI components
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   └── ...
│   └── dashboard/                # Dashboard-specific components
│       ├── FileUploader.tsx      # Drag & drop upload component
│       ├── DocumentList.tsx      # List of uploaded documents
│       ├── DocumentCard.tsx      # Single document display
│       └── ProgressBar.tsx       # Upload progress indicator
│
├── lib/                          # Utility libraries
│   ├── supabase.ts               # Supabase client configuration
│   └── utils.ts                  # Helper functions (cn, formatDate, etc.)
│
├── types/                        # TypeScript type definitions
│   └── supabase.ts               # Database schema types
│
├── public/                       # Static assets
│   ├── logo.svg
│   └── ...
│
├── .env.local                    # Environment variables (gitignored)
├── next.config.js                # Next.js configuration
├── tailwind.config.ts            # Tailwind CSS configuration
├── tsconfig.json                 # TypeScript configuration
└── package.json                  # Dependencies
```

---

## 🔄 Data Flow

### **Complete Upload Flow:**

```
User drags PDF
    ↓
FileUploader component
    ↓
Validate file (type, size)
    ↓
Upload to Supabase Storage
    bucket: 'hotel-documents'
    path: '{hotelId}/{timestamp}_{filename}'
    ↓
Show progress bar
    ↓
Call /api/process-document
    ↓
Next.js API Route
    - Verify authentication
    - Validate hotel ownership
    ↓
Call Python backend
    POST http://localhost:8000/api/process-document
    ↓
Python Backend (existing):
    - Download from Supabase Storage
    - Extract text (PyPDF2)
    - Chunk text (LangChain)
    - Generate embeddings (OpenAI)
    - Upload to Pinecone
    - Save metadata to Supabase
    ↓
Return success
    ↓
Update UI (document appears in list)
    ↓
Bot can now use this document!
```

---

## 🔐 Authentication & Authorization

### **How it Works:**

1. **Login:** User enters email/password → Supabase Auth
2. **Session:** Session stored in httpOnly cookies (secure)
3. **Authorization:** Row Level Security (RLS) in Supabase
4. **Hotel Isolation:** Users only see their hotel's data

### **Database Schema:**

```sql
-- Users linked to hotels
hotel_users:
    id (UUID, FK to auth.users)
    hotel_id (UUID, FK to hotels)
    email (TEXT)
    role (TEXT)

-- RLS Policy Example:
CREATE POLICY "Users see only their hotel's documents"
ON documents FOR SELECT
USING (hotel_id IN (
    SELECT hotel_id FROM hotel_users WHERE id = auth.uid()
));
```

### **Security Layers:**

1. **Supabase Auth** - Session management
2. **RLS Policies** - Database-level access control
3. **API Route Validation** - Server-side checks
4. **Cookie-based Auth** - httpOnly, secure cookies

---

## 🎨 Styling System

### **Tailwind CSS:**

All styling uses Tailwind utility classes.

**Example:**

```tsx
<div className="bg-white p-6 rounded-lg shadow-lg">
  <h1 className="text-2xl font-bold text-gray-900">Title</h1>
</div>
```

### **Class Merging:**

Use `cn()` utility for conditional/dynamic classes:

```tsx
import { cn } from '@/lib/utils'

<div className={cn(
  'base-class',
  isActive && 'bg-blue-500',
  className  // Allow parent override
)}>
```

### **Responsive Design:**

Tailwind breakpoints:

- `sm:` - 640px+
- `md:` - 768px+
- `lg:` - 1024px+
- `xl:` - 1280px+

```tsx
<div className="w-full md:w-1/2 lg:w-1/3">
  {/* Full width on mobile, half on tablet, third on desktop */}
</div>
```

---

## 🔧 Development

### **Setup:**

```bash
# Install dependencies
npm install

# Create .env.local with your Supabase credentials
NEXT_PUBLIC_SUPABASE_URL=your-url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-key
SUPABASE_SERVICE_ROLE_KEY=your-service-key
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# Run development server
npm run dev

# App runs on http://localhost:3000
```

### **Key Commands:**

```bash
npm run dev          # Start dev server
npm run build        # Build for production
npm run start        # Start production server
npm run lint         # Run ESLint
npm run type-check   # Check TypeScript types
```

---

## 📦 Key Dependencies

### **Core:**

- `next` - React framework with SSR/SSG
- `react` - UI library
- `typescript` - Type safety

### **Supabase:**

- `@supabase/supabase-js` - Supabase client
- `@supabase/ssr` - Server-side auth helpers

### **UI:**

- `tailwindcss` - Utility-first CSS
- `react-dropzone` - Drag & drop files
- `lucide-react` - Icon library

### **Utilities:**

- `clsx` - Conditional classes
- `tailwind-merge` - Merge Tailwind classes

---

## 🚀 Deployment

### **Option 1: Vercel (Recommended)**

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Set environment variables in Vercel dashboard
```

### **Option 2: Docker**

```dockerfile
# Dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
CMD ["npm", "start"]
```

### **Environment Variables:**

Set these in your deployment platform:

- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- `NEXT_PUBLIC_BACKEND_URL` (your Python backend URL)

---

## 🧪 Testing Strategy

### **Unit Tests:**

- Component rendering
- Utility functions
- State management

### **Integration Tests:**

- Authentication flow
- File upload flow
- API route responses

### **E2E Tests:**

- Full user journey (login → upload → see document)
- Use Playwright or Cypress

---

## 📝 Code Standards

### **TypeScript:**

- All files use TypeScript
- Strict type checking enabled
- No `any` types (use `unknown` if needed)

### **Component Structure:**

```tsx
/**
 * Component documentation
 */
'use client'  // If needed

import statements

type Props = {
  // Props interface
}

export default function Component({ props }: Props) {
  // State
  // Effects
  // Handlers
  // Render
}
```

### **File Organization:**

- One component per file
- Co-locate related files
- Index files for barrel exports

---

## 🔗 Integration with Backend

### **Python Backend Connection:**

The Next.js dashboard calls your existing Python backend for document processing:

```typescript
// In Next.js API route
const response = await fetch(
  `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/process-document`,
  {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      hotel_id: hotelId,
      file_path: storagePath,
      file_name: fileName,
    }),
  }
);
```

**Python backend needs to add this endpoint:**

```python
@app.post("/api/process-document")
async def process_document(request: DocumentProcessRequest):
    # Download from Supabase Storage
    # Process document (existing logic)
    # Upload to Pinecone
    # Return success
```

---

## 🎯 Next Steps

1. ✅ Project setup
2. ✅ Authentication
3. ✅ Supabase configuration
4. 🔄 File upload component
5. 🔄 Dashboard page
6. 🔄 Document list
7. ⏳ API routes
8. ⏳ Python backend integration
9. ⏳ Testing
10. ⏳ Deployment

---

## 📚 Documentation

Every file is thoroughly documented with:

- File-level purpose and overview
- Function-level documentation
- Inline comments explaining logic
- Type definitions with descriptions
- Usage examples

**Example from codebase:**

```typescript
/**
 * ═══════════════════════════════════════════════════════════
 * FILE.TSX - Short Description
 * ═══════════════════════════════════════════════════════════
 *
 * PURPOSE:
 *     What this file does...
 *
 * USAGE:
 *     How to use it...
 *
 * ═══════════════════════════════════════════════════════════
 */
```

---

## 🆘 Troubleshooting

### **Common Issues:**

**"Module not found"**

```bash
# Clear cache and reinstall
rm -rf .next node_modules
npm install
```

**"Supabase auth error"**

- Check .env.local has correct keys
- Verify Supabase project is not paused
- Check RLS policies are set up

**"Cannot connect to Python backend"**

- Ensure backend is running on port 8000
- Check NEXT_PUBLIC_BACKEND_URL in .env.local
- Verify CORS is enabled in FastAPI

---

**This dashboard integrates seamlessly with your existing RAG system!** 🎉
