# 🚀 Render.com Deployment Guide - SUM X AUTH

## Prerequisites
✅ GitHub account
✅ Render.com account (free signup)
✅ Git installed on your PC
✅ Code pushed to GitHub

---

## Step 1: Push Code to GitHub

### Install Git First (if not installed):
Download: https://git-scm.com/download/win

### Then Push Code:
```bash
cd e:\SRC\WEBSITE\keyuath\keyuath
git add .
git commit -m "SUM X AUTH - Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/sumx.git
git push -u origin main
```

**Or run the batch file:**
```
Double-click: push_to_github.bat
```

---

## Step 2: Deploy on Render.com

### 1. Create Render Account
- Go to: https://render.com
- Click "Get Started" (free)
- Sign up with GitHub

### 2. Create New Web Service
- Click "New +" → "Web Service"
- Connect your GitHub account (if asked)
- Select repository: **YOUR_USERNAME/sumx**
- Click "Connect"

### 3. Configure Service
Render will **auto-detect** your `render.yaml` file!

If not, manually set:
- **Name**: `sumx`
- **Environment**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `gunicorn wsgi:app`
- **Plan**: `Free` (select this)

### 4. Add Environment Variables (Optional)
Click "Advanced" → "Add Environment Variable":
```
PORT = 10000
PYTHON_VERSION = 3.12.0
```

### 5. Deploy!
- Click "Create Web Service"
- Wait 2-3 minutes for deployment
- Render will:
  ✅ Clone your repo
  ✅ Install dependencies
  ✅ Start gunicorn server
  ✅ Generate public URL

---

## Step 3: Get Your Live URL

After deployment completes:
- Your URL will be: `https://YOUR-APP.onrender.com`
- Copy and save this URL

---

## Step 4: Access Dashboard

1. Open your Render URL
2. Login with default credentials:
   ```
   Username: (your OWNER_EMAIL from backend/config.py)
   Password: (your OWNER_PASSWORD from backend/config.py)
   ```
3. You should see **SUM X AUTH** dashboard (not ToxicAuth!)

---

## Important Notes

### Free Tier Limits:
- ✅ 750 hours/month (enough for hobby projects)
- ✅ Auto-sleep after 15 mins inactivity
- ⚠️ First request after sleep takes 30-60 seconds (cold start)
- ✅ Automatic HTTPS/SSL
- ✅ Auto-deploy on GitHub push

### Storage Warning:
- ⚠️ Render uses **ephemeral storage** (resets on redeploy)
- Your SQLite database will reset on each deploy
- For production: Add PostgreSQL database

---

## Add PostgreSQL Database (Recommended)

### 1. Create Database:
- In Render dashboard: "New +" → "PostgreSQL"
- Name: `sumx-db`
- Select "Free" tier
- Click "Create Database"

### 2. Get Connection String:
- Click your database
- Copy "External Database URL"
- Example: `postgresql://user:pass@host/dbname`

### 3. Add to Web Service:
- Go to your web service
- Environment → "Add Environment Variable"
- Key: `DATABASE_URL`
- Value: Paste the PostgreSQL URL
- Click "Save Changes"

Your app will auto-redeploy with persistent database!

---

## Troubleshooting

### ❌ Build Failed
**Check logs:**
- Go to web service → "Logs"
- Look for errors in build process
- Common fix: Verify `requirements.txt` has all dependencies

### ❌ App Crashes on Start
**Check runtime logs:**
- Click "Logs" tab
- Look for Python errors
- Verify `wsgi.py` exists and is correct

### ❌ Still Seeing ToxicAuth
**You deployed wrong repo!**
- Delete the service
- Create new service with correct GitHub repo
- Make sure you select: `YOUR_USERNAME/sumx`

### ❌ Slow First Load
**This is normal!**
- Free tier apps sleep after 15 min inactivity
- First request takes 30-60 seconds to "wake up"
- Upgrade to paid plan ($7/month) to prevent sleep

---

## Redeploy After Code Changes

### Automatic (Recommended):
1. Make changes locally
2. Commit and push to GitHub:
   ```bash
   git add .
   git commit -m "Updated features"
   git push
   ```
3. Render auto-detects and redeploys! (1-2 minutes)

### Manual:
- Go to Render dashboard
- Click "Manual Deploy" → "Deploy latest commit"

---

## Custom Domain (Optional)

1. Go to web service → "Settings"
2. Scroll to "Custom Domain"
3. Click "Add Custom Domain"
4. Enter: `auth.yourdomain.com`
5. Update DNS records as shown:
   ```
   Type: CNAME
   Name: auth
   Value: YOUR-APP.onrender.com
   ```
6. Wait 5-10 minutes for SSL certificate

---

## Monitoring & Logs

### View Logs:
- Dashboard → Your service → "Logs" tab
- Shows real-time server logs
- Filter by severity (Info/Error)

### Check Health:
- Dashboard shows status: "Live" or "Deploy failed"
- Click service name to see details

---

## Upgrade Options

**Free Tier:**
- Good for: Testing, demos, hobby projects
- Limitations: Sleeps after 15 min, 750 hours/month

**Starter ($7/month):**
- No sleep
- Always-on
- Better performance
- 24/7 availability

---

## Support & Resources

- Render Docs: https://render.com/docs
- GitHub Repo: https://github.com/YOUR_USERNAME/sumx
- Render Status: https://status.render.com

---

## Quick Commands Summary

```bash
# Push to GitHub
git add .
git commit -m "message"
git push

# Check remote URL
git remote -v

# Change remote URL
git remote set-url origin https://github.com/YOUR_USERNAME/sumx.git
```

---

## Success Checklist

After deployment, verify:
- [ ] Service shows "Live" status in Render
- [ ] URL opens without errors
- [ ] See SUM X AUTH branding (not ToxicAuth)
- [ ] Can login with default credentials
- [ ] Dashboard loads properly
- [ ] 3-dot menu works (recent fix!)

🎉 **Deployment Complete!**
