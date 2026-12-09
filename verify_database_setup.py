#!/usr/bin/env python3
"""
Database Setup Verification Script
Run this to check if your database is configured correctly
"""

import os
import sys

def check_database_setup():
    print("\n" + "="*60)
    print("🔍 SUM X AUTH - Database Configuration Check")
    print("="*60 + "\n")
    
    # Check 1: DATABASE_URL environment variable
    database_url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    
    print("📋 Check 1: DATABASE_URL Environment Variable")
    if database_url:
        print("   ✅ FOUND: DATABASE_URL is set")
        # Hide password in output
        if "@" in database_url:
            parts = database_url.split("@")
            safe_url = parts[0].split(":")[0] + ":****@" + parts[1]
            print(f"   📍 URL: {safe_url}")
        
        # Check if it's PostgreSQL
        if database_url.startswith("postgresql://") or database_url.startswith("postgres://"):
            print("   ✅ Type: PostgreSQL (PERSISTENT STORAGE)")
            db_type = "postgresql"
        else:
            print("   ⚠️  Type: Unknown - Should start with 'postgresql://'")
            db_type = "unknown"
    else:
        print("   ❌ NOT FOUND: DATABASE_URL is NOT set")
        print("   ⚠️  WARNING: Using SQLite (ephemeral storage)")
        print("   📖 Fix: See HINDI_QUICK_FIX.md or QUICK_FIX_POSTGRESQL_SETUP.md")
        db_type = "sqlite"
    
    print()
    
    # Check 2: PostgreSQL driver
    print("📋 Check 2: PostgreSQL Driver (psycopg2)")
    try:
        import psycopg2
        print("   ✅ INSTALLED: psycopg2 is available")
    except ImportError:
        print("   ❌ NOT INSTALLED: psycopg2 missing")
        print("   📖 Fix: Add 'psycopg2-binary>=2.9.9' to requirements.txt")
    
    print()
    
    # Check 3: Try connecting to database
    print("📋 Check 3: Database Connection Test")
    
    try:
        from backend.database import get_db_connection, is_postgres
        
        conn = get_db_connection()
        using_postgres = is_postgres()
        
        if using_postgres:
            print("   ✅ SUCCESS: Connected to PostgreSQL")
            print("   ✅ Storage: PERSISTENT (data will survive restarts)")
        else:
            print("   ⚠️  Connected to SQLite (local file)")
            print("   ⚠️  Storage: EPHEMERAL (data lost on restart)")
        
        # Try a simple query
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM apps")
        app_count = cursor.fetchone()[0]
        print(f"   ℹ️  Current applications in database: {app_count}")
        
        conn.close()
        print("   ✅ Database connection test passed")
        
    except Exception as e:
        print(f"   ❌ ERROR: Could not connect to database")
        print(f"   📝 Error details: {e}")
    
    print()
    
    # Check 4: Cloud environment detection
    print("📋 Check 4: Hosting Environment")
    
    is_render = bool(os.environ.get("RENDER"))
    is_heroku = bool(os.environ.get("DYNO"))
    is_vercel = bool(os.environ.get("VERCEL"))
    is_cloud = is_render or is_heroku or is_vercel
    
    if is_render:
        print("   🌐 Platform: Render.com detected")
    elif is_heroku:
        print("   🌐 Platform: Heroku detected")
    elif is_vercel:
        print("   🌐 Platform: Vercel detected")
    else:
        print("   💻 Platform: Local development")
    
    if is_cloud and db_type == "sqlite":
        print("   ⚠️  WARNING: Cloud platform + SQLite = DATA LOSS ON RESTART!")
        print("   🔧 ACTION REQUIRED: Set up PostgreSQL database")
    elif is_cloud and db_type == "postgresql":
        print("   ✅ Configuration: Cloud + PostgreSQL = SAFE!")
    elif not is_cloud:
        print("   ℹ️  Local development: SQLite is fine")
    
    print()
    
    # Final verdict
    print("="*60)
    print("📊 FINAL VERDICT:")
    print("="*60)
    
    if database_url and db_type == "postgresql":
        print("\n✅ ✅ ✅ CONFIGURATION IS CORRECT! ✅ ✅ ✅")
        print("   Your applications will PERSIST across restarts.")
        print("   No data loss will occur!")
    elif is_cloud and not database_url:
        print("\n❌ ❌ ❌ CRITICAL ISSUE DETECTED! ❌ ❌ ❌")
        print("   Your applications WILL BE DELETED on restart!")
        print("\n🔧 IMMEDIATE FIX REQUIRED:")
        print("   1. Create PostgreSQL database (Render or Neon.tech)")
        print("   2. Set DATABASE_URL environment variable")
        print("   3. Redeploy your service")
        print("\n📖 Follow guide: HINDI_QUICK_FIX.md (Hindi)")
        print("📖 Follow guide: QUICK_FIX_POSTGRESQL_SETUP.md (English)")
    else:
        print("\n⚠️  LOCAL DEVELOPMENT MODE")
        print("   SQLite is fine for local testing.")
        print("   Set up PostgreSQL before deploying to production!")
    
    print("\n" + "="*60 + "\n")

if __name__ == "__main__":
    try:
        check_database_setup()
    except KeyboardInterrupt:
        print("\n\n⚠️  Check interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
