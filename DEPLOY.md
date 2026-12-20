# Deployment Guide — Free Live Link (Vercel + Render)

Your project is already configured for free cloud hosting:
- **Backend (FastAPI + Neural TTS + SQLite)** → **Render**
- **Frontend (React + Vite + Tailwind CSS)** → **Vercel**

## Step 1: Push Project to GitHub
1. Create a new empty repository on https://github.com/new (e.g., `ai-mock-interview`).
2. Run inside `Desktop\AI MOCK INTERVIEW`:
```powershell
git remote add origin https://github.com/YOUR_USERNAME/ai-mock-interview.git
git branch -M main
git push -u origin main
```

## Step 2: Deploy Backend on Render (Free)
1. Go to https://render.com → sign in with GitHub.
2. Click **New + → Web Service** → select your `ai-mock-interview` repo.
3. Settings (auto-filled if using Blueprint / `render.yaml`):
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Environment Variables:**
     - `JWT_SECRET_KEY` = any long random text
     - *(Optional)* `GEMINI_API_KEY` or `OPENAI_API_KEY`
4. Click **Deploy Web Service** and copy the live backend URL (example: `https://preppulse-ai-backend.onrender.com`).
   - Test `https://YOUR-BACKEND-URL/health` → should show `{"status":"ok"}`.

## Step 3: Deploy Frontend on Vercel (Free)
1. Go to https://vercel.com → sign in with GitHub.
2. Click **Add New → Project** → import `ai-mock-interview`.
3. Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Environment Variable:**
     - `VITE_API_URL` = `https://YOUR-BACKEND-URL` *(no trailing slash!)*
4. Click **Deploy** → you get your live HTTPS link (`https://something.vercel.app`)!

## Demo Logins on Live Site
- **Student:** `arjun@college.edu` / `student123`
- **Officer:** `officer@college.edu` / `officer123`

*(Tip: On Render's free tier, the backend sleeps after 15 mins of inactivity — first request takes ~25–40 seconds to wake up.)*
