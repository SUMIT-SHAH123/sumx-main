import sys
import os

# Production entry (Render: gunicorn wsgi:app).
# Ensure the root directory is in the Python path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")

# Add directories to Python path
for p in [ROOT_DIR, BACKEND_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Check for marker file to see if backend is extracted
_marker = os.path.join(BACKEND_DIR, ".v2_5_installed")
_server = os.path.join(BACKEND_DIR, "server.py")

# Debug: Print environment info
print(f"[*] ROOT_DIR: {ROOT_DIR}")
print(f"[*] BACKEND_DIR: {BACKEND_DIR}")
print(f"[*] Python path: {sys.path[:3]}")
print(f"[*] Backend server exists: {os.path.exists(_server)}")
print(f"[*] Marker exists: {os.path.exists(_marker)}")

if os.path.exists(_server) or os.path.exists(_marker):
    print("[*] Using on-disk backend from the deployed git checkout (bundle extract skipped)")
else:
    try:
        from backend_bundle import extract_backend
        extract_backend()
        print("[*] Backend bundle extracted successfully")
    except ImportError as e:
        print(f"[!] Warning: backend_bundle not found: {e}")
    except Exception as e:
        print(f"[!] Warning extracting backend bundle: {e}")

# Import the Flask app
try:
    from backend.server import create_app
    print("[*] Successfully imported create_app from backend.server")
except ImportError as e:
    print(f"[!] ERROR: Failed to import create_app: {e}")
    print(f"[!] Attempting alternative import...")
    try:
        # Fallback: try importing directly
        sys.path.insert(0, os.path.join(ROOT_DIR, 'backend'))
        from server import create_app
        print("[*] Successfully imported create_app using fallback method")
    except ImportError as e2:
        print(f"[!] CRITICAL: Cannot import create_app: {e2}")
        raise

# Create the Flask application instance
app = create_app()
print("[*] Flask app created successfully")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"[*] Starting server on port {port}")
    app.run(host="0.0.0.0", port=port)
