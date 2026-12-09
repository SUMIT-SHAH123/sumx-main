# SUM X Auth - Server Startup Guide

## ✅ Issue Fixed! (مسئلہ حل ہو گیا)

The **IndentationError** in `admin_api.py` has been fixed. The server should now start properly.

---

## 🚀 Quick Start (فوری شروعات)

### Method 1: Using Batch File (سب سے آسان)

Simply double-click:
```
start_server.bat
```

The server will start at: **http://127.0.0.1:5000**

### Method 2: Manual Start

1. Open Command Prompt / PowerShell
2. Navigate to project folder:
   ```bash
   cd E:\SRC\WEBSITE\keyuath\keyuath
   ```

3. Start server:
   ```bash
   python backend/server.py
   ```

---

## 🔧 First Time Setup (پہلی بار)

If you get "No module named 'flask'" error, install dependencies:

### Option A: Automatic (Recommended)
```bash
python install_deps.py
```

### Option B: Manual
```bash
pip install Flask flask-cors requests
```

### Option C: From requirements.txt
```bash
pip install -r requirements.txt
```

---

## 🌐 Accessing the Dashboard

Once server starts, open your browser and go to:

**Local Access:**
- http://127.0.0.1:5000
- http://localhost:5000

**Network Access (from other devices):**
- http://192.168.100.5:5000 (or your local IP)

---

## 🔑 Default Login Credentials

### Master Owner Account:
- **Username**: `(your OWNER_EMAIL from backend/config.py)`
- **Password**: Check `storage/owner_credentials.txt` file

**Security Note**: Password is stored as salted SHA-256 hash in database. Plain text is only shown in owner_credentials.txt file.

---

## 🎯 Testing the New Features

After server starts, test the application assignment feature:

1. **Login as Owner**
   - Go to http://127.0.0.1:5000
   - Click "Sign In"
   - Select "Owner" portal
   - Use credentials from owner_credentials.txt

2. **Create Manager Account**
   - Go to "Manage Accounts" tab
   - Click "Create Account"
   - Select "Manager Plan"
   - **Notice**: Application dropdown appears (Required)
   - Select an application
   - Enter username, password
   - Click "Create Account"

3. **Test Manager Login**
   - Logout
   - Login with new Manager credentials
   - **Verify**: Only assigned application is visible

4. **Create Developer Account**
   - Login as Owner again
   - Create new account
   - Select "Developer Plan"
   - **Notice**: Application dropdown is hidden (not required)
   - Enter username, password
   - Click "Create Account"

---

## 🐛 Troubleshooting (مسائل کا حل)

### Issue: "No module named 'flask'"
**Solution**:
```bash
pip install Flask flask-cors requests
```

### Issue: Port 5000 already in use
**Solution 1**: Kill existing process
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <PID_NUMBER> /F
```

**Solution 2**: Change port in `backend/server.py`
```python
# Line ~17
app.run(host="0.0.0.0", port=8080, debug=True)  # Changed from 5000 to 8080
```

### Issue: IndentationError
**Solution**: Already fixed! If you see this again:
```bash
# Re-download the fixed admin_api.py or check line 509
```

### Issue: Database locked
**Solution**: Delete the lock file
```bash
del sumx_auth.db-wal
del sumx_auth.db-shm
```

### Issue: Cannot access from other devices
**Solution**: Check Windows Firewall
```bash
# Allow port 5000 in Windows Firewall
# Or temporarily disable firewall for testing
```

---

## 📊 Server Status Indicators

When server starts successfully, you'll see:

```
=======================================================
[*] SUM X SERVER RUNNING ON: http://127.0.0.1:5000
[*] Master Owner Login: (your OWNER_EMAIL from backend/config.py) / (see owner_credentials.txt)
[*] Password stored as SALTED SHA-256 HASH only
[*] Client API: http://127.0.0.1:5000/api/v1
=======================================================
 * Serving Flask app 'server'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
 * Running on http://192.168.100.5:5000
Press CTRL+C to quit
```

✅ If you see this, server is running successfully!

---

## 🔥 Recent Changes (تازہ تبدیلیاں)

### Fixed in this version:
1. ✅ **IndentationError in admin_api.py** - Line 509 (Fixed)
2. ✅ **Application Assignment Feature** - Complete
3. ✅ **Manager/Reseller app requirement** - Implemented
4. ✅ **Permission checks** - Added
5. ✅ **UI conditional display** - Working

### What's Working Now:
- ✅ Server starts without errors
- ✅ Database initializes properly
- ✅ Owner account created automatically
- ✅ Dashboard accessible
- ✅ Application assignment for Manager/Reseller
- ✅ Developer account without app assignment
- ✅ Permission validation

---

## 📝 Next Steps

1. ✅ Start server (Done if you see Flask running)
2. ✅ Open browser → http://127.0.0.1:5000
3. ✅ Login as Owner
4. ✅ Test create Manager account with app assignment
5. ✅ Test create Developer account without app assignment
6. ✅ Verify Manager can only see assigned app

---

## 🆘 Need Help?

If server still doesn't start:

1. **Check Python version**:
   ```bash
   python --version
   # Should be 3.8 or higher
   ```

2. **Check if Flask is installed**:
   ```bash
   python -c "import flask; print(flask.__version__)"
   ```

3. **View full error**:
   - Run server from command prompt (not batch file)
   - Copy full error message
   - Check line number mentioned in error

4. **Reset database** (if corrupted):
   ```bash
   del sumx_auth.db
   python backend/server.py
   # Will create fresh database
   ```

---

**Status**: ✅ **Fixed and Ready to Run!** 🚀

**Last Updated**: 17 October 2026
