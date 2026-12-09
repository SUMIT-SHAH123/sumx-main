# 🚀 SUM X AUTH - Render.com Deployment Guide

## Overview
Deploy SUM X AUTH to **Render.com** for free hosting with automatic HTTPS and GitHub integration.

---

## Prerequisites
✅ GitHub account  
✅ Render.com account (free signup)  
✅ Git installed on your PC  
✅ Code pushed to GitHub  

---

## Part 1: Push to GitHub

### Step 1: Install Git (if not installed)
Download and install: https://git-scm.com/download/win

### Step 2: Push Your Code
Open PowerShell/CMD in project folder:
```bash
cd e:\SRC\WEBSITE\keyuath\keyuath
git add .
git commit -m "SUM X AUTH - Initial deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/sumx.git
git push -u origin main
```

**OR** simply double-click: `push_to_github.bat`

---

## Part 2: Deploy on Render.com

### Step 1: Create Render Account
1. Go to: https://render.com
2. Click "Get Started"
3. Sign up with GitHub (recommended)

### Step 2: Create New Web Service
1. Click "New +" button (top right)
2. Select "Web Service"
3. Connect your GitHub account (if prompted)
4. Find and select: **YOUR_USERNAME/sumx**
5. Click "Connect"

### Step 3: Configure Service
Render will **auto-detect** your `render.yaml` configuration!

If manual setup is needed:
- **Name**: `sumx`
- **Region**: Select closest to your users
- **Branch**: `main`
- **Runtime**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `gunicorn wsgi:app`
- **Instance Type**: `Free`

### Step 4: Environment Variables (Optional)
Click "Advanced" → Add Environment Variable:
```
PORT = 10000
PYTHON_VERSION = 3.12.0
```

### Step 5: Deploy
1. Click "Create Web Service"
2. Wait 2-3 minutes while Render:
   - Clones your repository
   - Installs Python dependencies
   - Starts gunicorn server
   - Generates public URL

---

## Part 3: Access Your Dashboard

### Your Live URL
After deployment: `https://YOUR-APP.onrender.com`

### Login Credentials
```
Username: (your OWNER_EMAIL from backend/config.py)
Password: (your OWNER_PASSWORD from backend/config.py)
```

### Verify Deployment
✅ Service shows "Live" status  
✅ URL opens without errors  
✅ SUM X AUTH branding visible (not ToxicAuth)  
✅ Login works  
✅ Dashboard loads properly  
✅ 3-dot menu functional  

---

## Render.com Free Tier

### Included Features:
✅ 750 hours/month runtime  
✅ Automatic HTTPS/SSL certificates  
✅ Auto-deploy on GitHub push  
✅ Custom domains support  
✅ Environment variables  
✅ Build & deploy logs  

### Limitations:
⚠️ Sleeps after 15 minutes of inactivity  
⚠️ First request after sleep: 30-60 seconds (cold start)  
⚠️ Ephemeral storage (resets on redeploy)  
⚠️ 512 MB RAM  

### For Production:
💡 Upgrade to **Starter** ($7/month):
- No sleep mode
- Always-on
- Better performance
- 24/7 availability

---

## Persistent Data (Recommended for Production)

Your SQLite database resets on every deploy. For persistent data:

### Add PostgreSQL Database:

**1. Create Database:**
- In Render dashboard: "New +" → "PostgreSQL"
- Name: `sumx-db`
- Region: Same as web service
- Plan: `Free`
- Click "Create Database"

**2. Get Connection URL:**
- Click your database
- Copy "External Database URL"
- Format: `postgresql://user:pass@host:5432/dbname`

**3. Add to Web Service:**
- Go to your web service
- Click "Environment"
- Add variable:
  - Key: `DATABASE_URL`
  - Value: Paste PostgreSQL URL
- Click "Save Changes"

Service will auto-redeploy with persistent database! 🎉

---

## Auto-Deploy on Code Changes

Once deployed, Render automatically redeploys when you push to GitHub:

```bash
# Make your changes locally
git add .
git commit -m "Updated features"
git push

# Render auto-detects and redeploys (1-2 minutes)
```

---

## Custom Domain Setup

### Step 1: Add Domain in Render
1. Go to web service → "Settings"
2. Scroll to "Custom Domain"
3. Click "Add Custom Domain"
4. Enter: `auth.yourdomain.com`

### Step 2: Update DNS Records
Add CNAME record in your domain provider:
```
Type:  CNAME
Name:  auth
Value: YOUR-APP.onrender.com
TTL:   3600
```

### Step 3: Wait for SSL
- Render automatically provisions SSL certificate
- Wait 5-10 minutes
- Your custom domain will work with HTTPS! 🔒

---

## Troubleshooting

### ❌ Build Failed
**Check build logs:**
1. Dashboard → Your service → "Logs" tab
2. Look for Python errors
3. Common fixes:
   - Verify `requirements.txt` exists
   - Check Python version compatibility
   - Ensure all dependencies are listed

### ❌ App Crashes on Start
**Check runtime logs:**
1. Click "Logs" tab
2. Look for errors after "Starting gunicorn"
3. Common fixes:
   - Verify `wsgi.py` exists
   - Check `gunicorn` is in requirements.txt
   - Ensure port binding is correct

### ❌ Still Seeing ToxicAuth
**Wrong repository deployed!**
1. Delete current service
2. Create new service
3. Ensure you select: `YOUR_USERNAME/sumx`

### ❌ Slow to Load (30-60 seconds)
**This is normal for free tier:**
- App sleeps after 15 minutes inactivity
- First request "wakes up" the app
- Subsequent requests are fast
- Upgrade to paid plan to prevent sleep

### ❌ Data Lost After Redeploy
**Expected behavior on free tier:**
- Ephemeral file system resets on deploy
- Add PostgreSQL database for persistence
- Or use external database service

---

## Monitoring & Logs

### View Real-time Logs:
1. Dashboard → Your service
2. Click "Logs" tab
3. See live server output
4. Filter by severity (Info/Warning/Error)

### Check Service Health:
- Dashboard shows status badge
- "Live" = Running properly
- "Deploy failed" = Check logs
- "Sleeping" = Inactive (free tier)

### Metrics (Paid plans):
- CPU usage
- Memory usage
- Request count
- Response times

---

## Useful Commands

### Check Git Remote:
```bash
git remote -v
```

### Change Git Remote:
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/sumx.git
```

### Force Redeploy:
- Dashboard → "Manual Deploy" → "Deploy latest commit"

### View Environment Variables:
- Dashboard → Environment tab

---

## Support & Resources

- **Render Docs**: https://render.com/docs
- **GitHub Repo**: https://github.com/YOUR_USERNAME/sumx
- **Render Status**: https://status.render.com
- **Render Community**: https://community.render.com

---

## Quick Reference

### Deployment Checklist:
- [ ] Git installed
- [ ] Code pushed to GitHub
- [ ] Render account created
- [ ] Web service created
- [ ] Service deployed successfully
- [ ] URL accessible
- [ ] Login works
- [ ] Dashboard functional

### Important Files:
- `render.yaml` - Render configuration
- `requirements.txt` - Python dependencies
- `Procfile` - Deployment command (backup)
- `wsgi.py` - WSGI application entry point
- `.gitignore` - Excludes sensitive files

### Default Credentials:
```
Username: (your OWNER_EMAIL from backend/config.py)
Password: (your OWNER_PASSWORD from backend/config.py)
```

### Your URLs:
- GitHub: https://github.com/YOUR_USERNAME/sumx
- Render: https://YOUR-APP.onrender.com

---

## Next Steps After Deployment

1. **Change Default Password**:
   - Login to dashboard
   - Go to settings
   - Update master owner password

2. **Test All Features**:
   - Create test application
   - Generate license keys
   - Test API endpoints
   - Verify 3-dot menu works

3. **Add PostgreSQL** (recommended):
   - For data persistence
   - Follow "Persistent Data" section above

4. **Custom Domain** (optional):
   - Makes URL professional
   - Follow "Custom Domain Setup" above

5. **Monitor Logs**:
   - Check for any errors
   - Verify performance
   - Watch for security issues

---

## Cost Breakdown

### Free Tier (Current):
- **Cost**: $0/month
- **Runtime**: 750 hours/month
- **RAM**: 512 MB
- **Auto-sleep**: After 15 min inactivity
- **Good for**: Testing, demos, hobby projects

### Starter Plan:
- **Cost**: $7/month
- **Runtime**: Always-on (no sleep)
- **RAM**: 512 MB
- **Good for**: Small production apps

### Standard Plan:
- **Cost**: $25/month
- **Runtime**: Always-on
- **RAM**: 2 GB
- **Good for**: Production apps with traffic

---

🎉 **Deployment Complete!**

Your SUM X AUTH is now live on Render.com!

Questions? Check logs, read docs, or review this guide again.
