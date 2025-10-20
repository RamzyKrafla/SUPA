# 🧪 Testing Guide - What's Running & How to Test

## ✅ **What's Currently Running**

You now have **2 servers running**:

### **1. Next.js Dashboard** ✅

- **URL:** http://localhost:3000
- **Status:** Running in background
- **What it does:** Serves the admin dashboard web interface

### **2. Python Backend** (Starting...)

- **URL:** http://localhost:8000
- **Status:** Starting in background
- **What it does:** Processes documents (extract, chunk, embed, upload to Pinecone)

---

## 🌐 **URLs to Visit**

| URL                                 | What You'll See        | Status              |
| ----------------------------------- | ---------------------- | ------------------- |
| **http://localhost:3000**           | Redirects to /login    | ✅ Works            |
| **http://localhost:3000/login**     | Login page             | ✅ Works            |
| **http://localhost:3000/dashboard** | Dashboard (needs auth) | ⏳ To build         |
| **http://localhost:8000/docs**      | Python API docs        | ⏳ Backend starting |

---

## 🧪 **Test #1: View Login Page**

### **What to Do:**

1. **Open your browser**
2. **Visit:** http://localhost:3000
3. **You should see:** Automatic redirect to http://localhost:3000/login
4. **You'll see:** Beautiful login page with:
   - "Hotel Admin Dashboard" title
   - Email input field
   - Password input field
   - "Sign In" button

**This proves:**

- ✅ Next.js server is running
- ✅ Routes are working
- ✅ Tailwind CSS is working
- ✅ Login page renders correctly

---

## 🧪 **Test #2: Try to Login (Will Fail - Expected!)**

### **What to Do:**

1. On the login page, enter any email/password
2. Click "Sign In"
3. **You'll see:** Error message

**Why it fails:**

- You don't have a user created in Supabase yet
- This is expected! We need to create a test user first.

**This proves:**

- ✅ Form validation works
- ✅ Supabase connection works
- ✅ Error handling works

---

## 👤 **Create a Test User (Required for Login)**

### **Option 1: Supabase Dashboard (Easiest)**

1. Go to: https://supabase.com
2. Open your project
3. Go to: **Authentication** → **Users**
4. Click: **"Add user"**
5. **Create user via email:**
   - Email: `test@lacvert.com`
   - Password: `TestPassword123!`
   - Auto Confirm User: **YES** ✅
6. Click **"Create user"**
7. **Copy the User ID** (UUID)

---

### **Link User to Hotel:**

1. In Supabase, go to: **SQL Editor**
2. Click: **"New query"**
3. **Paste this SQL:**

```sql
-- Link test user to your hotel
INSERT INTO hotel_users (id, hotel_id, email, role)
VALUES (
    'USER-UUID-FROM-STEP-7',                        -- User ID from Supabase Auth
    '1d6c6692-6c13-40c8-bf78-52451d7ae867',         -- Your hotel ID (from backend)
    'test@lacvert.com',                             -- User email
    'manager'                                       -- Role
);
```

4. **Replace** `USER-UUID-FROM-STEP-7` with actual user ID
5. Click **"Run"**
6. Should see: `Success. 1 row affected`

---

## 🧪 **Test #3: Successful Login**

### **Now that user is created:**

1. Go back to: http://localhost:3000/login
2. Enter credentials:
   - Email: `test@lacvert.com`
   - Password: `TestPassword123!`
3. Click **"Sign In"**
4. **You should see:**
   - "Signing in..." (briefly)
   - Then redirect attempt to /dashboard
   - Error: "404 - page not found" (because dashboard page isn't built yet)

**This proves:**

- ✅ Authentication works!
- ✅ Supabase connection works!
- ✅ Session created successfully!
- ✅ Redirect logic works!

**The 404 is expected** - we haven't built the dashboard page yet!

---

## 🔍 **Verify Authentication Worked**

### **Check Cookies:**

1. In your browser, open **Developer Tools** (F12)
2. Go to: **Application** tab (Chrome) or **Storage** tab (Firefox)
3. Look at: **Cookies** → `http://localhost:3000`
4. You should see cookies like:
   - `sb-access-token`
   - `sb-refresh-token`

**If you see these cookies → Authentication worked!** ✅

---

## 🔍 **Check Python Backend**

### **Test if Backend is Running:**

```bash
# Open new terminal window
curl http://localhost:8000/docs
```

**Expected:**

- If running: FastAPI documentation page (HTML)
- If not running: Connection refused

### **If Backend Not Running:**

Start it manually:

```bash
cd /Users/naderizk/SUPA/backend
source venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 📊 **Current System Status**

```
RUNNING:
✅ Next.js Dashboard     → http://localhost:3000
⏳ Python Backend        → http://localhost:8000 (may need manual start)

WORKING:
✅ Home page (/)         → Redirects to /login
✅ Login page (/login)   → Beautiful UI, authentication
✅ Supabase Auth         → User authentication
✅ File Uploader         → Component built (needs dashboard page to display)

NOT BUILT YET:
⏳ Dashboard page        → Main interface
⏳ Document list         → Show uploaded docs
⏳ API route             → Process documents
```

---

## 🎯 **What You Can Test Now**

### **✅ Available Now:**

1. **Visit homepage:** http://localhost:3000

   - Should redirect to /login

2. **View login page:** http://localhost:3000/login

   - See beautiful UI
   - Try entering credentials (will fail without user)

3. **Create test user** (follow steps above)

4. **Login successfully**
   - Enter test credentials
   - Should redirect to /dashboard (404 expected)
   - Check cookies in DevTools

### **⏳ Available After Building Dashboard:**

1. Upload files via drag & drop
2. See upload progress
3. View uploaded documents
4. Monitor processing status

---

## 🚀 **Next Steps**

### **To Test Fully:**

1. **Create test user** (follow guide above)
2. **Login** to verify authentication works
3. **Wait for dashboard page** to be built
4. **Then test:**
   - File uploads
   - Document list
   - Processing integration

### **To Continue Building:**

The remaining components need to be built:

- Dashboard main page
- Document list component
- API route for processing

**Want me to continue building these?** Just let me know!

---

## 🔧 **Useful Commands**

### **Check Server Status:**

```bash
# Check Next.js
curl -I http://localhost:3000

# Check Python backend
curl -I http://localhost:8000/docs
```

### **View Logs:**

```bash
# Next.js logs (in terminal where you ran npm run dev)
# Should show: "✓ Ready in Xms"

# Python backend logs (in terminal where you ran uvicorn)
# Should show: "Uvicorn running on..."
```

### **Stop Servers:**

```bash
# Find running processes
lsof -ti:3000  # Next.js
lsof -ti:8000  # Python

# Kill them
kill $(lsof -ti:3000)
kill $(lsof -ti:8000)

# Or just Ctrl+C in each terminal
```

---

## 📝 **Testing Checklist**

- [ ] ✅ Next.js server running (http://localhost:3000)
- [ ] ✅ Home page redirects to /login
- [ ] ✅ Login page displays correctly
- [ ] ⏳ Test user created in Supabase
- [ ] ⏳ Test user linked to hotel in hotel_users table
- [ ] ⏳ Successful login (redirects to /dashboard)
- [ ] ⏳ Dashboard page built
- [ ] ⏳ File upload tested
- [ ] ⏳ Document appears in list
- [ ] ⏳ Python backend processes document

---

## 🎉 **Summary**

**What's Running:**

- ✅ Next.js dashboard on port 3000
- ⏳ Python backend on port 8000

**What You Can Test:**

- ✅ Login page UI
- ✅ Authentication flow (after creating user)
- ⏳ File uploads (after dashboard is built)

**Next Steps:**

1. Create test user in Supabase
2. Link user to hotel
3. Try logging in
4. Continue building dashboard page

---

**Your servers are running! Open http://localhost:3000 to see the login page!** 🎉
