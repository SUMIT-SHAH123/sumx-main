import os
import sys

# Ensure all relevant paths are in sys.path
CUR_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(CUR_DIR)
for p in [CUR_DIR, PARENT_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

from flask import Flask, render_template, send_from_directory, redirect, url_for
from flask_cors import CORS

try:
    from backend.database import init_database
    from backend.routes.api_v1 import api_v1_bp
    from backend.routes.admin_api import admin_api_bp
except ImportError:
    from database import init_database
    from routes.api_v1 import api_v1_bp
    from routes.admin_api import admin_api_bp

def create_app():
    # Detect templates and static folders dynamically
    tpl_folder = os.path.join(PARENT_DIR, "backend", "templates")
    if not os.path.exists(tpl_folder):
        tpl_folder = os.path.join(CUR_DIR, "templates")
    if not os.path.exists(tpl_folder):
        tpl_folder = os.path.join(PARENT_DIR, "templates")

    static_folder = os.path.join(PARENT_DIR, "backend", "static")
    if not os.path.exists(static_folder):
        static_folder = os.path.join(CUR_DIR, "static")
    if not os.path.exists(static_folder):
        static_folder = os.path.join(PARENT_DIR, "static")

    app = Flask(
        __name__,
        template_folder=tpl_folder,
        static_folder=static_folder
    )
    app.config["TEMPLATES_AUTO_RELOAD"] = True
    app.jinja_env.auto_reload = True
    # Flask's default static cache is 12 hours; that kept old CSS/JS/images in browsers.
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "sumx_private_key_change_me_via_FLASK_SECRET_KEY")
    app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024 # 100 MB max upload
    
    # Enable CORS for cross-origin API consumers
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    def _asset_version():
        commit = (os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("SOURCE_VERSION") or "")[:12]
        stamps = []
        for path in (
            os.path.join(static_folder, "css", "dashboard.css"),
            os.path.join(static_folder, "js", "dashboard.js"),
            os.path.join(tpl_folder, "dashboard.html"),
            os.path.join(static_folder, "SUMX.png"),
        ):
            try:
                stamps.append(int(os.path.getmtime(path)))
            except OSError:
                pass
        stamp = str(max(stamps) if stamps else 0)
        return f"{commit}-{stamp}" if commit else stamp

    asset_version = _asset_version()

    @app.context_processor
    def inject_asset_version():
        return {"asset_version": asset_version}

    # Security Headers & Anti-Cache Injection (HTML, JSON, CSS, JS, images)
    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # Initialize SQLite Database & seed defaults
    init_database()

    # Register API Blueprints
    app.register_blueprint(api_v1_bp, url_prefix="/api/v1")
    app.register_blueprint(admin_api_bp, url_prefix="/api/admin")

    @app.route("/")
    def index():
        return redirect("/admin")

    @app.route("/admin")
    def admin_dashboard():
        return render_template("dashboard.html")

    @app.route("/login")
    def login_page():
        return render_template("dashboard.html")

    @app.route("/api/health")
    def health_check():
        return {
            "status": "ok",
            "service": "SUM X Server",
            "version": "v2.5-Security-Hardened",
            "owner_role": "owner",
            "updated": "2026-10-08",
            "commit": os.environ.get("RENDER_GIT_COMMIT", "local"),
            "asset_version": asset_version,
            "source": "git-disk",
        }

    @app.errorhandler(404)
    def handle_404(e):
        return {"success": False, "message": "Endpoint not found."}, 404

    @app.errorhandler(500)
    def handle_500(e):
        return {"success": False, "message": "Internal server error."}, 500

    return app

if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("PORT", 5000))
    
    # Check for persistent database configuration
    from backend.database import get_database_url, is_postgres
    db_url = get_database_url()
    using_postgres = is_postgres()
    
    print("\n=======================================================")
    print(f"[*] SUM X SERVER RUNNING ON: http://127.0.0.1:{port}")
    print(f"[*] Master Owner Login: email + password set in backend/config.py")
    print(f"[*] Password stored as SALTED SHA-256 HASH only — no plaintext on disk.")
    print(f"[*] Client API: http://127.0.0.1:{port}/api/v1")
    
    if using_postgres:
        print(f"[✓] Database: PostgreSQL (PERSISTENT STORAGE)")
        print(f"[✓] Applications will survive server restarts & redeployments!")
    else:
        print(f"[⚠] Database: SQLite (EPHEMERAL - LOCAL ONLY)")
        if os.environ.get("RENDER") or os.environ.get("DYNO") or os.environ.get("VERCEL"):
            print(f"[!] WARNING: Running on cloud platform WITHOUT persistent database!")
            print(f"[!] All applications will be DELETED on server restart/redeploy!")
            print(f"[!] FIX: Set DATABASE_URL environment variable with PostgreSQL connection")
            print(f"[!] See EPHEMERAL_FILESYSTEM_FIX.md for complete instructions")
        else:
            print(f"[i] Local development mode - data stored in sumx_auth.db")
    
    print("=======================================================\n")
    app.run(host="0.0.0.0", port=port, debug=True)

