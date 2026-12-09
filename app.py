#!/usr/bin/env python3
"""
Alternative entry point for Render deployment
This file can be used with: gunicorn app:app
"""
import os
import sys

# Add current directory and backend to Python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")

sys.path.insert(0, ROOT_DIR)
sys.path.insert(0, BACKEND_DIR)

print(f"[app.py] ROOT_DIR: {ROOT_DIR}")
print(f"[app.py] BACKEND_DIR: {BACKEND_DIR}")
print(f"[app.py] Python version: {sys.version}")

# Import and create the Flask app
try:
    from backend.server import create_app
    print("[app.py] Successfully imported create_app")
    app = create_app()
    print("[app.py] Flask app created successfully")
except ImportError as e:
    print(f"[app.py] ERROR importing: {e}")
    print(f"[app.py] sys.path: {sys.path}")
    print(f"[app.py] Trying alternative import...")
    
    # Try direct import
    try:
        import server
        app = server.create_app()
        print("[app.py] App created with alternative method")
    except Exception as e2:
        print(f"[app.py] CRITICAL ERROR: {e2}")
        raise

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[app.py] Running on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
