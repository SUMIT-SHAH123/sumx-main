import time
import os
import requests
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, send_file
try:
    from backend.database import get_db_connection, log_event
    from backend.crypto_utils import (
        hash_password,
        verify_password,
        hash_hwid,
        generate_token,
        calculate_expiry,
        is_expired,
        format_expiry,
        encrypt_payload,
        decrypt_payload
    )
except ImportError:
    from database import get_db_connection, log_event
    from crypto_utils import (
        hash_password,
        verify_password,
        hash_hwid,
        generate_token,
        calculate_expiry,
        is_expired,
        format_expiry,
        encrypt_payload,
        decrypt_payload
    )

api_v1_bp = Blueprint("api_v1", __name__)

def get_client_ip():
    """Extract client IP handling proxies/forwarded headers."""
    if request.headers.getlist("X-Forwarded-For"):
        return request.headers.getlist("X-Forwarded-For")[0].split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"


def validate_session(session_id: str, require_user: bool = False):
    """Validate active session and return session row + user row (if any)."""
    if not session_id:
        return None, None, "Session ID is required."
    
    conn = get_db_connection()
    session = conn.execute("SELECT * FROM sessions WHERE session_id = ? AND valid = 1", (session_id,)).fetchone()
    if not session:
        conn.close()
        return None, None, "Session is invalid or expired. Please re-initialize."
    
    user = None
    if session["username"]:
        user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", 
                            (session["app_id"], session["username"])).fetchone()
    
    if require_user and not user:
        conn.close()
        return None, None, "You must be logged in to perform this action."
    
    # Update session last_active
    now_ts = int(datetime.now(timezone.utc).timestamp())
    conn.execute("UPDATE sessions SET last_active = ? WHERE session_id = ?", (now_ts, session_id))
    conn.commit()
    conn.close()
    return session, user, None


def send_discord_webhook(webhook_url: str, title: str, description: str, color: int = 0xFF5722):
    """Optionally send embed message to Discord webhook."""
    if not webhook_url or not webhook_url.startswith("http"):
        return
    try:
        payload = {
            "embeds": [{
                "title": f"☣️ SUM X Alert: {title}",
                "description": description,
                "color": color,
                "footer": {"text": "SUM X Protection Engine"},
                "timestamp": datetime.now(timezone.utc).isoformat()
            }]
        }
        requests.post(webhook_url, json=payload, timeout=3)
    except Exception:
        pass


# -------------------------------------------------------------
# 1. INITIALIZE CLIENT SESSION
# -------------------------------------------------------------
@api_v1_bp.route("/init", methods=["POST"])
def init_app():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    secret = data.get("secret", "").strip()
    version = data.get("version", "1.0").strip()
    raw_hwid = data.get("hwid", "").strip()

    ip = get_client_ip()

    if not app_id:
        return jsonify({"success": False, "message": "App ID is required."}), 400

    conn = get_db_connection()
    app = conn.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,)).fetchone()

    if not app:
        conn.close()
        log_event(app_id, "INIT_FAILED", "anonymous", ip, "Invalid App ID provided")
        return jsonify({"success": False, "message": "Application does not exist."}), 404

    # Verify secret if provided
    if secret and app["secret"] != secret:
        conn.close()
        log_event(app_id, "INIT_FAILED", "anonymous", ip, "Secret key mismatch")
        return jsonify({"success": False, "message": "Invalid application credentials."}), 401

    # Check App Status
    if app["status"] == "MAINTENANCE":
        conn.close()
        return jsonify({
            "success": False, 
            "message": "Application is currently under maintenance. Please try again later.",
            "status": "MAINTENANCE"
        }), 503
    elif app["status"] == "PAUSED":
        conn.close()
        return jsonify({
            "success": False, 
            "message": "Application access is currently paused.",
            "status": "PAUSED"
        }), 403

    # Version check
    if app["version"] and version and app["version"] != version:
        conn.close()
        return jsonify({
            "success": False,
            "message": f"Outdated client version ({version}). Latest version is {app['version']}.",
            "download_url": app["download_url"],
            "latest_version": app["version"]
        }), 426

    now_ts = int(datetime.now(timezone.utc).timestamp())
    session_id = "txc_sess_" + generate_token(24)
    enc_key = generate_token(16)
    hashed_client_hwid = hash_hwid(raw_hwid)

    conn.execute("""
    INSERT INTO sessions (session_id, app_id, user_id, username, hwid, ip_address, encryption_key, created_at, last_active, valid)
    VALUES (?, ?, NULL, NULL, ?, ?, ?, ?, ?, 1)
    """, (session_id, app_id, hashed_client_hwid, ip, enc_key, now_ts, now_ts))
    conn.commit()
    conn.close()

    log_event(app_id, "INIT_SUCCESS", "anonymous", ip, f"Initialized session: {session_id}")

    return jsonify({
        "success": True,
        "message": "Initialized successfully",
        "session_id": session_id,
        "app_name": app["name"],
        "app_version": app["version"],
        "download_url": app["download_url"],
        "hwid_locked": bool(app["hwid_lock"])
    })


# -------------------------------------------------------------
# 2. USER REGISTRATION (Username + Password + Key)
# -------------------------------------------------------------
@api_v1_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    key_code = data.get("key", "").strip()
    raw_hwid = data.get("hwid", "").strip()

    ip = get_client_ip()
    session, _, err = validate_session(session_id)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not username or not password or not key_code:
        return jsonify({"success": False, "message": "Username, password, and license key are required."}), 400

    app_id = session["app_id"]
    conn = get_db_connection()

    # Check if username exists
    existing = conn.execute("SELECT id FROM users WHERE app_id = ? AND username = ?", (app_id, username)).fetchone()
    if existing:
        conn.close()
        return jsonify({"success": False, "message": "Username already exists."}), 409

    # Check key validity
    key_record = conn.execute("SELECT * FROM license_keys WHERE app_id = ? AND key_code = ?", (app_id, key_code)).fetchone()
    if not key_record:
        conn.close()
        log_event(app_id, "REGISTER_FAILED", username, ip, f"Invalid license key: {key_code}")
        return jsonify({"success": False, "message": "License key not found or invalid."}), 404

    if key_record["status"] != "UNUSED":
        conn.close()
        log_event(app_id, "REGISTER_FAILED", username, ip, f"Key already used/banned: {key_code}")
        return jsonify({"success": False, "message": f"License key is {key_record['status'].lower()}."}), 400

    now_ts = int(datetime.now(timezone.utc).timestamp())
    expiry_ts = calculate_expiry(key_record["duration_days"])
    pwd_hash, salt = hash_password(password)
    client_hwid = hash_hwid(raw_hwid or session["hwid"])

    # Create user
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
    """, (app_id, username, pwd_hash, salt, client_hwid, key_record["level"], expiry_ts, ip, now_ts, now_ts))
    user_id = cursor.lastrowid

    # Update key
    cursor.execute("""
    UPDATE license_keys 
    SET status = 'USED', used_by = ?, used_at = ?
    WHERE id = ?
    """, (username, now_ts, key_record["id"]))

    # Update session
    cursor.execute("""
    UPDATE sessions SET user_id = ?, username = ?, hwid = ? WHERE session_id = ?
    """, (user_id, username, client_hwid, session_id))

    conn.commit()

    try:
        from backend.storage_manager import sync_users, sync_keys
    except ImportError:
        from storage_manager import sync_users, sync_keys
    try:
        sync_users(conn)
        sync_keys(conn)
    except Exception:
        pass

    # Trigger Discord webhook if app has one
    app = conn.execute("SELECT webhook_url FROM apps WHERE app_id = ?", (app_id,)).fetchone()
    if app and app["webhook_url"]:
        send_discord_webhook(app["webhook_url"], "New User Registered", 
                             f"**User**: `{username}`\n**Level**: `{key_record['level']}`\n**Key**: `{key_code}`\n**IP**: `{ip}`")

    conn.close()
    log_event(app_id, "REGISTER_SUCCESS", username, ip, f"Registered with key {key_code}")

    return jsonify({
        "success": True,
        "message": "User registered and activated successfully.",
        "info": {
            "username": username,
            "level": key_record["level"],
            "expiry": format_expiry(expiry_ts),
            "expiry_timestamp": expiry_ts,
            "hwid": client_hwid
        }
    })


# -------------------------------------------------------------
# 3. USER LOGIN (Username + Password)
# -------------------------------------------------------------
@api_v1_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    raw_hwid = data.get("hwid", "").strip()

    ip = get_client_ip()
    session, _, err = validate_session(session_id)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    app_id = session["app_id"]
    conn = get_db_connection()
    app = conn.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,)).fetchone()
    user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app_id, username)).fetchone()

    if not user:
        conn.close()
        log_event(app_id, "LOGIN_FAILED", username, ip, "Username not found")
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    if not verify_password(password, user["password_hash"], user["salt"]):
        conn.close()
        log_event(app_id, "LOGIN_FAILED", username, ip, "Password incorrect")
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    if user["status"] == "BANNED":
        conn.close()
        log_event(app_id, "LOGIN_BLOCKED", username, ip, "Banned account tried to login")
        return jsonify({"success": False, "message": "Your account has been banned."}), 403

    if user["status"] == "PAUSED":
        conn.close()
        return jsonify({"success": False, "message": "Your account subscription is currently paused."}), 403

    if is_expired(user["expiry_timestamp"]):
        conn.close()
        log_event(app_id, "LOGIN_EXPIRED", username, ip, "Expired account tried to login")
        return jsonify({"success": False, "message": "Your subscription has expired. Please upgrade or renew your key."}), 403

    client_hwid = hash_hwid(raw_hwid or session["hwid"])

    # HWID lock check
    if app["hwid_lock"]:
        if not user["hwid"]:
            # Auto-bind first HWID
            conn.execute("UPDATE users SET hwid = ? WHERE id = ?", (client_hwid, user["id"]))
        elif user["hwid"] != client_hwid:
            conn.close()
            log_event(app_id, "HWID_MISMATCH", username, ip, f"Mismatch: expected {user['hwid'][:10]}... got {client_hwid[:10]}...")
            return jsonify({
                "success": False, 
                "message": "HWID mismatch. Your account is bound to another machine. Contact admin to reset."
            }), 403

    now_ts = int(datetime.now(timezone.utc).timestamp())
    conn.execute("""
    UPDATE users SET last_login = ?, ip_address = ? WHERE id = ?
    """, (now_ts, ip, user["id"]))

    conn.execute("""
    UPDATE sessions SET user_id = ?, username = ?, hwid = ? WHERE session_id = ?
    """, (user["id"], username, client_hwid, session_id))

    conn.commit()

    if app["webhook_url"]:
        send_discord_webhook(app["webhook_url"], "User Logged In", 
                             f"**User**: `{username}`\n**Level**: `{user['level']}`\n**IP**: `{ip}`")

    conn.close()
    log_event(app_id, "LOGIN_SUCCESS", username, ip, "Login successful")

    return jsonify({
        "success": True,
        "message": "Logged in successfully.",
        "info": {
            "username": user["username"],
            "level": user["level"],
            "expiry": format_expiry(user["expiry_timestamp"]),
            "expiry_timestamp": user["expiry_timestamp"],
            "hwid": user["hwid"] or client_hwid,
            "ip": ip,
            "created_at": datetime.fromtimestamp(user["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        }
    })


# -------------------------------------------------------------
# 4. DIRECT LICENSE KEY LOGIN (Key-Only Auth)
# -------------------------------------------------------------
@api_v1_bp.route("/license", methods=["POST"])
def license_login():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    key_code = data.get("key", "").strip()
    raw_hwid = data.get("hwid", "").strip()

    ip = get_client_ip()
    session, _, err = validate_session(session_id)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not key_code:
        return jsonify({"success": False, "message": "License key is required."}), 400

    app_id = session["app_id"]
    conn = get_db_connection()
    app = conn.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,)).fetchone()
    key_record = conn.execute("SELECT * FROM license_keys WHERE app_id = ? AND key_code = ?", (app_id, key_code)).fetchone()

    if not key_record:
        conn.close()
        log_event(app_id, "KEY_LOGIN_FAILED", key_code, ip, "Key not found")
        return jsonify({"success": False, "message": "License key is invalid."}), 404

    if key_record["status"] == "BANNED":
        conn.close()
        log_event(app_id, "KEY_LOGIN_BLOCKED", key_code, ip, "Banned key attempted login")
        return jsonify({"success": False, "message": "This license key is banned."}), 403

    client_hwid = hash_hwid(raw_hwid or session["hwid"])
    now_ts = int(datetime.now(timezone.utc).timestamp())

    cursor = conn.cursor()
    # Check if a user already exists for this key
    user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app_id, key_code)).fetchone()

    if not user:
        # First time usage of key: create user with username = key_code
        expiry_ts = calculate_expiry(key_record["duration_days"])
        pwd_hash, salt = hash_password(key_code)
        
        cursor.execute("""
        INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
        """, (app_id, key_code, pwd_hash, salt, client_hwid, key_record["level"], expiry_ts, ip, now_ts, now_ts))
        user_id = cursor.lastrowid

        cursor.execute("""
        UPDATE license_keys SET status = 'USED', used_by = ?, used_at = ? WHERE id = ?
        """, (key_code, now_ts, key_record["id"]))

        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    else:
        # User already exists
        if user["status"] == "BANNED":
            conn.close()
            return jsonify({"success": False, "message": "Your license has been banned."}), 403

        if is_expired(user["expiry_timestamp"]):
            conn.close()
            return jsonify({"success": False, "message": "Your license key has expired."}), 403

        if app["hwid_lock"]:
            if not user["hwid"]:
                cursor.execute("UPDATE users SET hwid = ? WHERE id = ?", (client_hwid, user["id"]))
            elif user["hwid"] != client_hwid:
                conn.close()
                log_event(app_id, "KEY_HWID_MISMATCH", key_code, ip, "Key HWID mismatch")
                return jsonify({"success": False, "message": "HWID mismatch for this license key."}), 403

        cursor.execute("UPDATE users SET last_login = ?, ip_address = ? WHERE id = ?", (now_ts, ip, user["id"]))

    # Update session
    cursor.execute("""
    UPDATE sessions SET user_id = ?, username = ?, hwid = ? WHERE session_id = ?
    """, (user["id"], key_code, client_hwid, session_id))

    conn.commit()

    try:
        from backend.storage_manager import sync_users, sync_keys
    except ImportError:
        from storage_manager import sync_users, sync_keys
    try:
        sync_users(conn)
        sync_keys(conn)
    except Exception:
        pass

    if app["webhook_url"]:
        send_discord_webhook(app["webhook_url"], "License Key Login", 
                             f"**Key**: `{key_code}`\n**Level**: `{user['level']}`\n**IP**: `{ip}`")

    conn.close()
    log_event(app_id, "KEY_LOGIN_SUCCESS", key_code, ip, "Key login successful")

    return jsonify({
        "success": True,
        "message": "License verified and logged in successfully.",
        "info": {
            "username": user["username"],
            "level": user["level"],
            "expiry": format_expiry(user["expiry_timestamp"]),
            "expiry_timestamp": user["expiry_timestamp"],
            "hwid": user["hwid"] or client_hwid,
            "ip": ip
        }
    })


# -------------------------------------------------------------
# 5. UPGRADE SUBSCRIPTION (Apply new key to existing user)
# -------------------------------------------------------------
@api_v1_bp.route("/upgrade", methods=["POST"])
def upgrade_subscription():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    username = data.get("username", "").strip()
    key_code = data.get("key", "").strip()

    ip = get_client_ip()
    session, user, err = validate_session(session_id, require_user=True)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not key_code:
        return jsonify({"success": False, "message": "License key is required for upgrade."}), 400

    target_username = username or session["username"]
    app_id = session["app_id"]
    conn = get_db_connection()

    key_record = conn.execute("SELECT * FROM license_keys WHERE app_id = ? AND key_code = ?", (app_id, key_code)).fetchone()
    if not key_record or key_record["status"] != "UNUSED":
        conn.close()
        return jsonify({"success": False, "message": "Invalid or already used license key."}), 400

    user_record = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app_id, target_username)).fetchone()
    if not user_record:
        conn.close()
        return jsonify({"success": False, "message": "User account not found."}), 404

    now_ts = int(datetime.now(timezone.utc).timestamp())
    current_expiry = user_record["expiry_timestamp"]

    # Calculate extended expiry
    if key_record["duration_days"] == -1 or current_expiry == -1:
        new_expiry = -1
    else:
        base_time = max(current_expiry, now_ts)
        new_expiry = int(base_time + (key_record["duration_days"] * 86400))

    new_level = max(user_record["level"], key_record["level"])

    cursor = conn.cursor()
    cursor.execute("""
    UPDATE users SET expiry_timestamp = ?, level = ? WHERE id = ?
    """, (new_expiry, new_level, user_record["id"]))

    cursor.execute("""
    UPDATE license_keys SET status = 'USED', used_by = ?, used_at = ? WHERE id = ?
    """, (target_username, now_ts, key_record["id"]))

    conn.commit()

    try:
        from backend.storage_manager import sync_users, sync_keys
    except ImportError:
        from storage_manager import sync_users, sync_keys
    try:
        sync_users(conn)
        sync_keys(conn)
    except Exception:
        pass

    conn.close()

    log_event(app_id, "UPGRADE_SUCCESS", target_username, ip, f"Upgraded with key {key_code}")

    return jsonify({
        "success": True,
        "message": "Subscription upgraded successfully.",
        "info": {
            "username": target_username,
            "level": new_level,
            "expiry": format_expiry(new_expiry),
            "expiry_timestamp": new_expiry
        }
    })


# -------------------------------------------------------------
# 6. GET PROTECTED VARIABLE / CONFIG
# -------------------------------------------------------------
@api_v1_bp.route("/var", methods=["POST"])
def get_variable():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    var_name = data.get("name", "").strip()

    session, user, err = validate_session(session_id, require_user=True)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not var_name:
        return jsonify({"success": False, "message": "Variable name is required."}), 400

    app_id = session["app_id"]
    conn = get_db_connection()
    var_record = conn.execute("SELECT * FROM variables WHERE app_id = ? AND name = ?", (app_id, var_name)).fetchone()
    conn.close()

    if not var_record:
        return jsonify({"success": False, "message": f"Variable '{var_name}' not found."}), 404

    if user["level"] < var_record["protected_level"]:
        return jsonify({"success": False, "message": "Your subscription level cannot access this variable."}), 403

    return jsonify({
        "success": True,
        "name": var_name,
        "value": var_record["value"]
    })


# -------------------------------------------------------------
# 7. DOWNLOAD PROTECTED FILE
# -------------------------------------------------------------
@api_v1_bp.route("/file", methods=["POST"])
def download_file():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    file_id = data.get("file_id", "").strip()

    session, user, err = validate_session(session_id, require_user=True)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if not file_id:
        return jsonify({"success": False, "message": "File ID is required."}), 400

    app_id = session["app_id"]
    conn = get_db_connection()
    file_record = conn.execute("SELECT * FROM files WHERE app_id = ? AND file_id = ?", (app_id, file_id)).fetchone()
    conn.close()

    if not file_record:
        return jsonify({"success": False, "message": "File not found."}), 404

    if user["level"] < file_record["protected_level"]:
        return jsonify({"success": False, "message": "Subscription tier too low to download this file."}), 403

    if not os.path.exists(file_record["file_path"]):
        return jsonify({"success": False, "message": "File asset is missing on server storage."}), 500

    return send_file(file_record["file_path"], as_attachment=True, download_name=file_record["file_name"])


# -------------------------------------------------------------
# 8. HEARTBEAT & SESSION CHECK
# -------------------------------------------------------------
@api_v1_bp.route("/check", methods=["POST"])
def check_session():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()

    session, user, err = validate_session(session_id, require_user=False)
    if err:
        return jsonify({"success": False, "message": err}), 401

    if user:
        if user["status"] == "BANNED":
            return jsonify({"success": False, "message": "Your account has been banned."}), 403
        if is_expired(user["expiry_timestamp"]):
            return jsonify({"success": False, "message": "Subscription has expired."}), 403

    return jsonify({
        "success": True,
        "message": "Session is active and valid.",
        "username": user["username"] if user else None,
        "level": user["level"] if user else None,
        "expiry": format_expiry(user["expiry_timestamp"]) if user else None
    })


# -------------------------------------------------------------
# 9. CLIENT LOG TELEMETRY
# -------------------------------------------------------------
@api_v1_bp.route("/log", methods=["POST"])
def client_log():
    data = request.get_json(silent=True) or request.form.to_dict()
    session_id = data.get("session_id", "").strip()
    msg = data.get("message", "").strip()

    session, user, err = validate_session(session_id)
    if err:
        return jsonify({"success": False, "message": err}), 401

    username = user["username"] if user else "anonymous"
    ip = get_client_ip()
    log_event(session["app_id"], "CLIENT_LOG", username, ip, msg[:255])

    return jsonify({"success": True, "message": "Log recorded."})


# -------------------------------------------------------------
# 10. KEYAUTH 1.2 / 1.0 COMPATIBLE GATEWAY (POST /1.2/ and POST /)
# -------------------------------------------------------------
import hmac
import hashlib
import json
from flask import make_response

@api_v1_bp.route("/1.2/", methods=["POST"])
@api_v1_bp.route("/1.1/", methods=["POST"])
@api_v1_bp.route("/1.0/", methods=["POST"])
@api_v1_bp.route("/", methods=["POST"])
def keyauth_legacy_gateway():
    data = request.form.to_dict() or request.get_json(silent=True) or {}
    req_type = data.get("type", "").strip().lower()

    app_id = data.get("ownerid", data.get("app_id", "")).strip()
    name = data.get("name", "").strip()
    session_id = data.get("sessionid", data.get("session_id", "")).strip()
    enckey = data.get("enckey", "").strip()

    conn = get_db_connection()
    app = None
    if app_id:
        app = conn.execute("SELECT * FROM apps WHERE app_id = ? OR name = ?", (app_id, app_id)).fetchone()
    if not app and name:
        app = conn.execute("SELECT * FROM apps WHERE name = ?", (name,)).fetchone()

    secret = app["secret"] if app else "secret"

    def signed_json(d):
        conn.close()
        body_text = json.dumps(d, separators=(',', ':'))
        hkey = secret
        if enckey:
            hkey = f"{enckey}-{secret}"
        sig = hmac.new(hkey.encode('utf-8'), body_text.encode('utf-8'), hashlib.sha256).hexdigest()
        r = make_response(body_text)
        r.headers["Content-Type"] = "application/json"
        r.headers["signature"] = sig
        return r

    if not app:
        return signed_json({"success": False, "message": "KeyAuth_Invalid"})

    if req_type == "init":
        ver = data.get("ver", data.get("version", "1.0")).strip()
        now_ts = int(datetime.now(timezone.utc).timestamp())
        sess = "txc_sess_" + generate_token(16)
        conn.execute("""
        INSERT INTO sessions (session_id, app_id, user_id, username, hwid, ip_address, encryption_key, created_at, last_active, valid)
        VALUES (?, ?, NULL, NULL, '', ?, '', ?, ?, 1)
        """, (sess, app["app_id"], get_client_ip(), now_ts, now_ts))
        conn.commit()

        users_count = conn.execute("SELECT count(*) as c FROM users WHERE app_id = ?", (app["app_id"],)).fetchone()["c"]
        keys_count = conn.execute("SELECT count(*) as c FROM license_keys WHERE app_id = ?", (app["app_id"],)).fetchone()["c"]

        return signed_json({
            "success": True,
            "message": "Initialized",
            "sessionid": sess,
            "newSession": True,
            "appinfo": {
                "numUsers": str(users_count),
                "numOnlineUsers": "1",
                "numKeys": str(keys_count),
                "version": app["version"],
                "customerPanelLink": "",
                "downloadLink": app["download_url"]
            }
        })

    elif req_type == "login":
        username = data.get("username", "").strip()
        password = data.get("pass", data.get("password", "")).strip()
        hwid = data.get("hwid", "").strip()

        user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app["app_id"], username)).fetchone()
        if not user or not verify_password(password, user["password_hash"], user["salt"]):
            return signed_json({"success": False, "message": "Username or password is incorrect."})

        if user["status"] == "BANNED":
            return signed_json({"success": False, "message": "Your account has been banned."})

        if is_expired(user["expiry_timestamp"]):
            return signed_json({"success": False, "message": "Your subscription has expired."})

        now_ts = int(datetime.now(timezone.utc).timestamp())
        conn.execute("UPDATE users SET last_login = ?, ip_address = ? WHERE id = ?", (now_ts, get_client_ip(), user["id"]))
        if session_id:
            conn.execute("UPDATE sessions SET username = ?, user_id = ?, last_active = ? WHERE session_id = ?", (username, user["id"], now_ts, session_id))
        conn.commit()

        return signed_json({
            "success": True,
            "message": "Logged in successfully",
            "info": {
                "username": user["username"],
                "ip": get_client_ip(),
                "hwid": user["hwid"] or hwid,
                "createdate": str(user["created_at"]),
                "lastlogin": str(now_ts),
                "subscriptions": [
                    {
                        "subscription": "Default",
                        "expiry": str(user["expiry_timestamp"]),
                        "timeleft": str(max(0, int(user["expiry_timestamp"] - now_ts))) if user["expiry_timestamp"] != -1 else "Lifetime"
                    }
                ]
            }
        })

    elif req_type == "license":
        key_code = data.get("key", "").strip()
        hwid = data.get("hwid", "").strip()

        key_record = conn.execute("SELECT * FROM license_keys WHERE app_id = ? AND key_code = ?", (app["app_id"], key_code)).fetchone()
        if not key_record:
            return signed_json({"success": False, "message": "License key does not exist."})
        if key_record["status"] == "BANNED":
            return signed_json({"success": False, "message": "This key is banned."})

        user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app["app_id"], key_code)).fetchone()
        now_ts = int(datetime.now(timezone.utc).timestamp())

        if not user:
            expiry_ts = calculate_expiry(key_record["duration_days"])
            pwd_hash, salt = hash_password(key_code)
            conn.execute("""
            INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)
            """, (app["app_id"], key_code, pwd_hash, salt, hwid, key_record["level"], expiry_ts, get_client_ip(), now_ts, now_ts))
            conn.execute("UPDATE license_keys SET status = 'USED', used_by = ?, used_at = ? WHERE id = ?", (key_code, now_ts, key_record["id"]))
            conn.commit()
            try:
                from backend.storage_manager import sync_users, sync_keys
                sync_users(conn)
                sync_keys(conn)
            except Exception:
                pass
            user = conn.execute("SELECT * FROM users WHERE app_id = ? AND username = ?", (app["app_id"], key_code)).fetchone()
        else:
            if is_expired(user["expiry_timestamp"]):
                return signed_json({"success": False, "message": "License has expired."})
            conn.execute("UPDATE users SET last_login = ?, ip_address = ? WHERE id = ?", (now_ts, get_client_ip(), user["id"]))
            conn.commit()

        return signed_json({
            "success": True,
            "message": "License authenticated successfully",
            "info": {
                "username": user["username"],
                "ip": get_client_ip(),
                "hwid": user["hwid"] or hwid,
                "createdate": str(user["created_at"]),
                "lastlogin": str(now_ts),
                "subscriptions": [
                    {
                        "subscription": "Default",
                        "expiry": str(user["expiry_timestamp"]),
                        "timeleft": str(max(0, int(user["expiry_timestamp"] - now_ts))) if user["expiry_timestamp"] != -1 else "Lifetime"
                    }
                ]
            }
        })

    elif req_type == "register":
        username = data.get("username", "").strip()
        password = data.get("pass", data.get("password", "")).strip()
        key_code = data.get("key", "").strip()
        hwid = data.get("hwid", "").strip()

        key_record = conn.execute("SELECT * FROM license_keys WHERE app_id = ? AND key_code = ? AND status = 'UNUSED'", (app["app_id"], key_code)).fetchone()
        if not key_record:
            return signed_json({"success": False, "message": "Invalid or already used license key."})

        existing = conn.execute("SELECT id FROM users WHERE app_id = ? AND username = ?", (app["app_id"], username)).fetchone()
        if existing:
            return signed_json({"success": False, "message": "Username already exists."})

        now_ts = int(datetime.now(timezone.utc).timestamp())
        expiry_ts = calculate_expiry(key_record["duration_days"])
        pwd_hash, salt = hash_password(password)

        conn.execute("""
        INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', 0, ?)
        """, (app["app_id"], username, pwd_hash, salt, hwid, key_record["level"], expiry_ts, get_client_ip(), now_ts))
        conn.execute("UPDATE license_keys SET status = 'USED', used_by = ?, used_at = ? WHERE id = ?", (username, now_ts, key_record["id"]))
        conn.commit()
        try:
            from backend.storage_manager import sync_users, sync_keys
            sync_users(conn)
            sync_keys(conn)
        except Exception:
            pass

        return signed_json({"success": True, "message": "Registered successfully."})

    elif req_type == "check":
        session, user, err = validate_session(session_id)
        if err:
            return signed_json({"success": False, "message": err})
        return signed_json({"success": True, "message": "Session is valid."})

    elif req_type == "var":
        var_name = data.get("varid", "").strip()
        v = conn.execute("SELECT * FROM variables WHERE app_id = ? AND name = ?", (app["app_id"], var_name)).fetchone()
        val = v["value"] if v else ""
        return signed_json({"success": bool(v), "message": val, "response": val})

    elif req_type == "fetchstats":
        users_count = conn.execute("SELECT count(*) as c FROM users WHERE app_id = ?", (app["app_id"],)).fetchone()["c"]
        keys_count = conn.execute("SELECT count(*) as c FROM license_keys WHERE app_id = ?", (app["app_id"],)).fetchone()["c"]
        return signed_json({
            "success": True,
            "appinfo": {
                "numUsers": str(users_count),
                "numOnlineUsers": "1",
                "numKeys": str(keys_count),
                "version": app["version"],
                "customerPanelLink": "",
                "downloadLink": app["download_url"]
            }
        })

    elif req_type == "log":
        log_msg = data.get("message", "").strip()
        log_event(app["app_id"], "CLIENT_LOG", "client", get_client_ip(), log_msg[:255])
        return signed_json({"success": True, "message": "Logged."})

    return signed_json({"success": False, "message": f"Unsupported action '{req_type}'."})

