# 🚨 APPLICATION AUTO-DELETE FIX - EPHEMERAL FILESYSTEM ISSUE

## **ROOT CAUSE IDENTIFIED:**

Your applications are being automatically deleted because **Render.com uses an EPHEMERAL FILESYSTEM** on the free tier. This means:

- ✅ Applications ARE being created and saved correctly in the database
- ❌ The database file (`sumx_auth.db`) gets **DELETED** when the server restarts, sleeps, or redeploys
- ❌ The `storage/` folder gets **WIPED** on every deployment
- ❌ All data is lost after 15 minutes of inactivity (free tier sleep)

This is **NOT a bug in your code** - it's a Render.com free tier limitation!

---

## **IMMEDIATE SOLUTION: Add Persistent PostgreSQL Database**

### **Step 1: Create PostgreSQL Database on Render**

1. Go to your Render Dashboard: https://dashboard.render.com
2. Click **"New +"** → **"PostgreSQL"**
3. Configure:
   - **Name**: `sumx-database`
   - **Database**: `sumx_auth_db`
   - **User**: (auto-generated)
   - **Region**: Same as your web service
   - **Plan**: **Free** (1GB storage, enough for auth system)
4. Click **"Create Database"**
5. Wait 2-3 minutes for database creation

### **Step 2: Get Database Connection URL**

1. Click on your new PostgreSQL database
2. Find **"External Database URL"** section
3. Copy the full connection string (looks like):
   ```
   postgresql://username:password@host.region.render.com/dbname
   ```

### **Step 3: Add DATABASE_URL to Your Web Service**

1. Go back to your **Web Service** (sumx)
2. Click **"Environment"** tab (left sidebar)
3. Click **"Add Environment Variable"**
4. Add:
   - **Key**: `DATABASE_URL`
   - **Value**: Paste the PostgreSQL URL you copied
5. Click **"Save Changes"**

Your service will **automatically redeploy** and use the persistent database!

---

## **Step 4: Install PostgreSQL Driver**

Add `psycopg2-binary` to your `requirements.txt`:

```txt
Flask==3.0.0
Flask-CORS==4.0.0
gunicorn==21.2.0
psycopg2-binary==2.9.9
```

Then push to GitHub:

```bash
git add requirements.txt
git commit -m "Add PostgreSQL support for persistent storage"
git push
```

Render will auto-redeploy with PostgreSQL support!

---

## **HOW IT WORKS:**

Your code already has **built-in PostgreSQL support**:

```python
# backend/database.py
def get_database_url():
    """Return normalized PostgreSQL connection URL if set in environment, else None."""
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or os.environ.get("sumx_auth_PG")
    if not url:
        return None
    # Normalize postgres:// to postgresql:// for compatibility with psycopg2
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url

def get_db_connection():
    """
    Get active database connection:
    - If DATABASE_URL is configured, connects to persistent PostgreSQL (Neon, Render Postgres, Supabase).
    - Otherwise, falls back to local SQLite (sumx_auth.db).
    """
    pg_url = get_database_url()
    if pg_url and psycopg2:
        try:
            raw_conn = psycopg2.connect(pg_url)
            return PGConnectionWrapper(raw_conn)
        except Exception as e:
            print(f"[Database Error] Failed to connect to PostgreSQL: {e}")
            print("[Database Warning] Falling back to local SQLite database.")
    
    # SQLite fallback
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn
```

Once you set `DATABASE_URL`:
- ✅ All applications will be stored in **persistent PostgreSQL**
- ✅ Data survives server restarts, redeployments, and sleep cycles
- ✅ No more auto-deletion!

---

## **VERIFY THE FIX:**

After redeployment with PostgreSQL:

1. **Create a test application** in the dashboard
2. **Wait 20 minutes** (past the free tier sleep time)
3. **Refresh the page** and visit the site again
4. **Check if the application still exists** ✅

If it does, your persistence is working!

---

## **ALTERNATIVE: Use Neon.tech (Recommended)**

Neon.tech offers **5GB free PostgreSQL** with better performance:

1. Go to https://neon.tech (sign up free)
2. Create a new project: "sumx-db"
3. Copy the connection string
4. Add to Render environment variables as `DATABASE_URL`

**Benefits:**
- 5GB storage (vs 1GB on Render)
- Better performance
- Automatic backups
- No cold starts

---

## **LOCAL DEVELOPMENT:**

For local testing, your code automatically uses SQLite (`sumx_auth.db`).

To test with PostgreSQL locally:
1. Install PostgreSQL on your PC
2. Create a database
3. Set environment variable:
   ```bash
   set DATABASE_URL=postgresql://localhost/sumx_auth_db
   python app.py
   ```

---

## **STORAGE FOLDER BACKUP (Optional)**

Even with PostgreSQL, you can enable automatic JSON backups:

The system already syncs to `storage/` folder:
- `storage/apps.json` - All applications
- `storage/accounts.json` - All admin accounts
- `storage/licenses.json` - All license keys
- `storage/users.json` - All registered users

These files are automatically updated after every database change.

---

## **TROUBLESHOOTING:**

### ❌ "psycopg2 not found" Error

**Fix**: Add to `requirements.txt`:
```
psycopg2-binary==2.9.9
```

### ❌ "Connection refused" Error

**Fix**: Verify your `DATABASE_URL` is correct:
- Should start with `postgresql://` (not `postgres://`)
- Check username, password, host, and database name
- Verify database is in the same region as web service

### ❌ Still losing data

**Check**:
1. Environment variable is set correctly
2. Service redeployed after adding `DATABASE_URL`
3. `psycopg2-binary` is in requirements.txt
4. Check logs for PostgreSQL connection success

---

## **COST COMPARISON:**

| Platform | Storage | Price | Uptime | Backups |
|----------|---------|-------|--------|---------|
| **Render Free PostgreSQL** | 1GB | Free | Always-on | Manual |
| **Neon.tech Free** | 5GB | Free | Always-on | Automatic |
| **Render Paid PostgreSQL** | 10GB+ | $7/month | Always-on | Automatic |
| **Supabase Free** | 500MB | Free | Always-on | Automatic |

**Recommendation**: Start with Render Free PostgreSQL or Neon.tech, upgrade later if needed.

---

## **SUMMARY:**

1. ✅ Create PostgreSQL database on Render (or Neon.tech)
2. ✅ Copy connection URL
3. ✅ Add `DATABASE_URL` environment variable to web service
4. ✅ Add `psycopg2-binary==2.9.9` to requirements.txt
5. ✅ Push to GitHub (triggers auto-redeploy)
6. ✅ Test: Create app → Wait 20 min → Verify it still exists

Your applications will now persist permanently! 🎉

---

## **NEED HELP?**

- Render PostgreSQL Docs: https://render.com/docs/databases
- Neon.tech Docs: https://neon.tech/docs/introduction
- Check Render logs: Dashboard → Your Service → "Logs" tab

