import os
import time
import secrets
import hashlib
from datetime import datetime, timezone
from functools import wraps
from flask import Blueprint, request, jsonify, current_app
try:
    from backend.database import get_db_connection, log_event
    from backend.crypto_utils import (
        hash_password,
        verify_password,
        generate_token,
        generate_app_secret,
        generate_owner_id,
        generate_license_key,
        calculate_expiry,
        format_expiry
    )
    from backend.storage_manager import (
        sync_accounts,
        sync_apps,
        sync_keys,
        sync_users,
        sync_all_to_storage
    )
except ImportError:
    from database import get_db_connection, log_event
    from crypto_utils import (
        hash_password,
        verify_password,
        generate_token,
        generate_app_secret,
        generate_owner_id,
        generate_license_key,
        calculate_expiry,
        format_expiry
    )
    from storage_manager import (
        sync_accounts,
        sync_apps,
        sync_keys,
        sync_users,
        sync_all_to_storage
    )

admin_api_bp = Blueprint("admin_api", __name__)

STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "storage")
os.makedirs(STORAGE_DIR, exist_ok=True)


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        elif request.cookies.get("sumx_admin_token") or request.cookies.get("sumx_admin_token"):
            token = request.cookies.get("sumx_admin_token") or request.cookies.get("sumx_admin_token")
        elif request.args.get("token"):
            token = request.args.get("token")

        if not token:
            return jsonify({"success": False, "message": "Authentication required."}), 401

        conn = get_db_connection()
        admin = conn.execute("SELECT * FROM admin_users WHERE token = ?", (token,)).fetchone()
        conn.close()

        if not admin:
            return jsonify({"success": False, "message": "Invalid or expired session token."}), 401

        request.current_admin = dict(admin)
        return f(*args, **kwargs)
    return decorated


# Rate-limiting tracking: IP -> {"count": int, "lockout_until": float}
LOGIN_ATTEMPTS = {}

def get_client_ip_admin():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "127.0.0.1").split(",")[0].strip()

# -------------------------------------------------------------
# AUTHENTICATION
# -------------------------------------------------------------
VALID_PLANS = ["manager", "reseller", "developer", "owner"]

@admin_api_bp.route("/login", methods=["POST"])
def admin_login():
    client_ip = get_client_ip_admin()
    now_time = time.time()

    # Rate limiting / brute-force lockout check
    if client_ip in LOGIN_ATTEMPTS:
        lock_info = LOGIN_ATTEMPTS[client_ip]
        if lock_info.get("lockout_until", 0) > now_time:
            remaining = int(lock_info["lockout_until"] - now_time)
            return jsonify({
                "success": False,
                "message": f"Too many failed login attempts. Account portal locked for security ({remaining}s remaining)."
            }), 429

    data = request.get_json(silent=True) or request.form.to_dict()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    plan = data.get("plan", "developer").strip().lower()
    if plan not in VALID_PLANS:
        plan = "developer"

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required."}), 400

    conn = get_db_connection()
    admin = conn.execute("SELECT * FROM admin_users WHERE username = ? COLLATE NOCASE OR (email != '' AND email = ? COLLATE NOCASE)", (username, username)).fetchone()

    if not admin or not verify_password(password, admin["password_hash"], admin["salt"]):
        conn.close()
        # Record failed attempt
        if client_ip not in LOGIN_ATTEMPTS:
            LOGIN_ATTEMPTS[client_ip] = {"count": 1, "lockout_until": 0}
        else:
            LOGIN_ATTEMPTS[client_ip]["count"] += 1
            if LOGIN_ATTEMPTS[client_ip]["count"] >= 5:
                LOGIN_ATTEMPTS[client_ip]["lockout_until"] = now_time + 900  # 15 minutes lockout
                return jsonify({
                    "success": False,
                    "message": "Too many failed login attempts. Temporarily locked for 15 minutes."
                }), 429

        return jsonify({"success": False, "message": "Invalid username or password. Only accounts authorized by the Owner can login."}), 401

    # Reset attempts on successful password verification
    LOGIN_ATTEMPTS.pop(client_ip, None)

    # Determine ownership by ROLE (owner), NOT by a hardcoded username — so any account
    # with role='owner' (e.g. SUMX_OWNER) receives full Master Owner privileges.
    acc_role = (admin["role"] or "developer").lower()
    is_owner = acc_role == "owner"

    # STRICT ROLE & PORTAL ISOLATION:
    if plan == "owner":
        if not is_owner:
            conn.close()
            return jsonify({"success": False, "message": "Access Denied: Only Master Owner accounts (role='owner') can login through the Owner portal."}), 403
    else:
        if is_owner:
            conn.close()
            return jsonify({"success": False, "message": "This is a Master Owner account. Please click 'Log in as Owner' to login."}), 403
        if acc_role != plan:
            conn.close()
            return jsonify({"success": False, "message": f"Access Denied: This account is registered as a {acc_role.capitalize()}, not a {plan.capitalize()}. Please select the {acc_role.capitalize()} portal to login."}), 403

    token = generate_token(32)
    effective_plan = "owner" if is_owner else acc_role

    conn.execute("UPDATE admin_users SET token = ?, plan = ? WHERE id = ?", (token, effective_plan, admin["id"]))
    conn.commit()
    
    # Reload admin row
    admin = conn.execute("SELECT * FROM admin_users WHERE id = ?", (admin["id"],)).fetchone()
    conn.close()

    resp = jsonify({
        "success": True,
        "message": "Login successful.",
        "token": token,
        "admin": {
            "id": admin["id"],
            "username": admin["username"],
            "role": admin["role"],
            "plan": admin["plan"] if "plan" in admin.keys() else effective_plan,
            "app_id": admin["app_id"] if "app_id" in admin.keys() else "",
            "balance": admin["balance"]
        }
    })
    resp.set_cookie("sumx_admin_token", token, max_age=86400 * 7, httponly=False, samesite="Lax")
    resp.set_cookie("sumx_admin_token", token, max_age=86400 * 7, httponly=False, samesite="Lax")
    return resp


@admin_api_bp.route("/register", methods=["POST"])
def admin_register():
    data = request.get_json(silent=True) or request.form.to_dict()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    plan = data.get("plan", "developer").strip().lower()
    if plan not in VALID_PLANS:
        plan = "developer"

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required."}), 400
    if len(username) < 3:
        return jsonify({"success": False, "message": "Username must be at least 3 characters."}), 400
    if len(password) < 4:
        return jsonify({"success": False, "message": "Password must be at least 4 characters."}), 400

    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM admin_users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"success": False, "message": "Username already exists. Please login."}), 400

    pwd_hash, salt = hash_password(password)
    token = generate_token(32)
    now_ts = int(datetime.now(timezone.utc).timestamp())

    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO admin_users (username, password_hash, salt, role, plan, balance, token, created_at)
    VALUES (?, ?, ?, 'admin', ?, 100.0, ?, ?)
    """, (username, pwd_hash, salt, plan, token, now_ts))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    resp = jsonify({
        "success": True,
        "message": "Account created successfully.",
        "token": token,
        "admin": {
            "id": new_id,
            "username": username,
            "role": "admin",
            "plan": plan,
            "balance": 100.0
        }
    })
    resp.set_cookie("sumx_admin_token", token, max_age=86400 * 7, httponly=False, samesite="Lax")
    resp.set_cookie("sumx_admin_token", token, max_age=86400 * 7, httponly=False, samesite="Lax")
    return resp


@admin_api_bp.route("/select-plan", methods=["POST"])
@require_admin
def admin_select_plan():
    admin = request.current_admin
    data = request.get_json(silent=True) or request.form.to_dict()
    plan = data.get("plan", "").strip().lower()
    if plan not in VALID_PLANS:
        return jsonify({"success": False, "message": f"Invalid plan. Choose from {VALID_PLANS}"}), 400

    conn = get_db_connection()
    conn.execute("UPDATE admin_users SET plan = ? WHERE id = ?", (plan, admin["id"]))
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Switched to {plan.capitalize()} Plan.",
        "plan": plan
    })


@admin_api_bp.route("/me", methods=["GET"])
@require_admin
def get_current_admin():
    admin = request.current_admin
    plan = admin["plan"] if "plan" in admin.keys() and admin["plan"] else "developer"
    return jsonify({
        "success": True,
        "admin": {
            "id": admin["id"],
            "username": admin["username"],
            "role": admin["role"],
            "plan": plan,
            "balance": admin["balance"]
        }
    })


@admin_api_bp.route("/change-password", methods=["POST"])
@require_admin
def change_password():
    admin = request.current_admin
    acc_role = (admin.get("role") or "developer").lower()
    is_master = acc_role == "owner"
    if not is_master:
        return jsonify({
            "success": False,
            "message": "Password modification restricted by security policy. Only Root Master Owner (role='owner') can change credentials. GO TO OWNER."
        }), 403

    data = request.get_json(silent=True) or request.form.to_dict()
    old_password = data.get("old_password", "").strip()
    new_password = data.get("new_password", "").strip()

    if not verify_password(old_password, admin["password_hash"], admin["salt"]):
        return jsonify({"success": False, "message": "Incorrect current password. Please enter your valid old password."}), 400

    if len(new_password) < 6:
        return jsonify({"success": False, "message": "New password must be at least 6 characters."}), 400

    new_hash, new_salt = hash_password(new_password)
    conn = get_db_connection()
    conn.execute("UPDATE admin_users SET password_hash = ?, salt = ?, plain_pass = '' WHERE id = ?", (new_hash, new_salt, admin["id"]))
    conn.commit()
    try:
        sync_accounts(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": "Master Owner password changed successfully."})


@admin_api_bp.route("/reset-password-by-username", methods=["POST"])
def reset_password_by_username():
    """Disabled by security policy."""
    return jsonify({
        "success": False,
        "message": "Direct self-service password reset is disabled. Please contact the Master Owner (role='owner'): GO TO OWNER."
    }), 403


@admin_api_bp.route("/accounts/<int:acc_id>/reset-password", methods=["POST"])
@require_admin
def reset_managed_account_password(acc_id):
    current_admin = request.current_admin
    acc_role = (current_admin.get("role") or "developer").lower()
    is_master = acc_role == "owner"

    if not is_master:
        return jsonify({"success": False, "message": "Unauthorized. Only Master Owner (role='owner') can reset account passwords. GO TO OWNER."}), 403

    data = request.get_json(silent=True) or request.form.to_dict()
    new_password = data.get("new_password", "").strip()
    if not new_password or len(new_password) < 4:
        return jsonify({"success": False, "message": "New password must be at least 4 characters."}), 400

    conn = get_db_connection()
    target = conn.execute("SELECT * FROM admin_users WHERE id = ?", (acc_id,)).fetchone()
    if not target:
        conn.close()
        return jsonify({"success": False, "message": "Account not found."}), 404

    new_hash, new_salt = hash_password(new_password)
    conn.execute("UPDATE admin_users SET password_hash = ?, salt = ?, plain_pass = '' WHERE id = ?", (new_hash, new_salt, acc_id))
    conn.commit()
    try:
        sync_accounts(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": f"Password for {target['username']} has been updated successfully."})


def mask_email(email_str: str) -> str:
    if not email_str or "@" not in email_str:
        return "Protected"
    parts = email_str.split("@")
    user, domain = parts[0], parts[1]
    if len(user) <= 2:
        masked_user = user[0] + "***"
    else:
        masked_user = user[0] + "***" + user[-1]
    return f"{masked_user}@{domain}"


# -------------------------------------------------------------
# MANAGED ACCOUNTS (Reseller / Manager / Developer Sub-Accounts)
# -------------------------------------------------------------
@admin_api_bp.route("/accounts", methods=["GET"])
@require_admin
def get_managed_accounts():
    current_admin = request.current_admin
    _role = (current_admin.get("role") or "developer").lower()
    _plan = (current_admin.get("plan") or _role or "developer").lower()
    can_view_accounts = _role == "owner" or _role == "developer" or _plan == "owner" or _plan == "developer"
    is_master = _role == "owner" or _plan == "owner"

    # Zero-Trust Security: Only Owner AND Developer roles may view accounts data
    if not can_view_accounts:
        return jsonify({
            "success": False,
            "message": "Access Denied: Only Master Owner (role='owner') and Developer (role='developer') accounts may access Managed Accounts."
        }), 403

    conn = get_db_connection()
    app_id = request.args.get("app_id", "").strip()
    role_filter = request.args.get("role", "").strip()

    query = """
    SELECT u.id, u.username, u.email, u.role, u.plan, u.app_id, u.allowed_levels, u.status, u.balance, u.created_at,
           a.name as app_name
    FROM admin_users u
    LEFT JOIN apps a ON u.app_id = a.app_id
    WHERE 1=1
    """
    params = []
    if app_id:
        query += " AND (u.app_id = ? OR u.app_id = '')"
        params.append(app_id)
    if role_filter:
        query += " AND (u.role = ? OR u.plan = ?)"
        params.extend([role_filter, role_filter])

    query += " ORDER BY u.id DESC"
    cursor = conn.execute(query, tuple(params))
    accounts = []
    for r in cursor.fetchall():
        accounts.append({
            "id": r["id"],
            "username": r["username"],
            "password": "[Protected / Hashed]",
            "email": r["email"] if r["email"] else "N/A",
            "role": r["role"],
            "plan": r["plan"] or r["role"],
            "app_id": r["app_id"] or "",
            "app_name": r["app_name"] or "All Applications",
            "allowed_levels": r["allowed_levels"] or "All Levels",
            "status": r["status"] or "ACTIVE",
            "balance": r["balance"] or 0.0,
            "created_at": r["created_at"],
            "formatted_date": datetime.fromtimestamp(r["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M")
        })
    conn.close()
    return jsonify({"success": True, "accounts": accounts, "is_owner": is_master, "can_view_accounts": can_view_accounts})


@admin_api_bp.route("/accounts", methods=["POST"])
@require_admin
def create_managed_account():
    current_admin = request.current_admin
    caller_role = (current_admin.get("role") or "developer").lower()
    caller_plan = (current_admin.get("plan") or caller_role or "developer").lower()

    if caller_role == "owner" or caller_plan == "owner":
        caller_tier = "owner"
    elif caller_role == "developer" or caller_plan == "developer":
        caller_tier = "developer"
    elif caller_role == "reseller" or caller_plan == "reseller":
        caller_tier = "reseller"
    else:
        caller_tier = "manager"

    if caller_tier == "manager":
        return jsonify({"success": False, "message": "Access Denied: Manager accounts cannot create managed accounts."}), 403

    ALLOWED_CREATE = {
        "owner": {"reseller", "manager", "developer"},
        "developer": {"reseller", "manager"},
        "reseller": {"manager"}
    }
    allowed = ALLOWED_CREATE.get(caller_tier, set())

    data = request.get_json(silent=True) or request.form.to_dict()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    email = data.get("email", "").strip()
    role = (data.get("role", "reseller") or "reseller").strip().lower()
    app_id = data.get("app_id", "").strip()
    allowed_levels = data.get("allowed_levels", "").strip()

    if role not in allowed:
        return jsonify({
            "success": False,
            "message": "Access Denied: " + caller_tier.capitalize() + " accounts may only create roles: " + str(sorted(allowed)) + ". Requested role='" + role + "' is not permitted."
        }), 403

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400
    if len(username) < 3:
        return jsonify({"success": False, "message": "Username must be at least 3 characters."}), 400
    if len(password) < 4:
        return jsonify({"success": False, "message": "Password must be at least 4 characters."}), 400

    # NEW VALIDATION: Manager and Reseller MUST have app_id assigned
    if role in ("manager", "reseller"):
        if not app_id:
            return jsonify({
                "success": False,
                "message": f"{role.capitalize()} accounts MUST be assigned to a specific application. Please select an application."
            }), 400
        
        # Verify that the caller has access to this app_id
        conn = get_db_connection()
        app_check = conn.execute("SELECT app_id, created_by FROM apps WHERE app_id = ?", (app_id,)).fetchone()
        if not app_check:
            conn.close()
            return jsonify({"success": False, "message": "Invalid application selected."}), 400
        
        # Check if caller owns this app
        caller_username = current_admin["username"]
        caller_assigned_app = (current_admin.get("app_id") or "").strip()
        is_owner_tier = caller_tier == "owner"
        
        app_creator = app_check["created_by"] if "created_by" in app_check.keys() else ""
        
        # Allow if: Owner, OR app creator, OR assigned to this app
        if not is_owner_tier and app_creator != caller_username and caller_assigned_app != app_id:
            conn.close()
            return jsonify({
                "success": False,
                "message": f"Access Denied: You do not have permission to assign accounts to application '{app_id}'. You can only assign apps you own or are assigned to."
            }), 403
        
        conn.close()

    valid_roles = sorted(allowed | {"owner", "admin"})
    if role not in valid_roles:
        role = (sorted(allowed))[0]

    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM admin_users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"success": False, "message": f"Account with username '{username}' already exists."}), 400

    pwd_hash, salt = hash_password(password)
    token = generate_token(32)
    now_ts = int(datetime.now(timezone.utc).timestamp())
    initial_balance = 50.0 if role == "reseller" else 0.0

    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO admin_users (username, password_hash, salt, plain_pass, email, role, plan, app_id, allowed_levels, status, balance, token, created_at)
    VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?)
    """, (username, pwd_hash, salt, email, role, role, app_id, allowed_levels, initial_balance, token, now_ts))
    conn.commit()
    new_id = cursor.lastrowid

    log_event(app_id or "SYSTEM", "ACCOUNT_CREATE", request.current_admin["username"], get_client_ip_admin(), f"Created {role} account: {username}")
    
    try:
        sync_accounts(conn)
    except Exception as e:
        print(f"[Storage Sync Warning] {e}")

    conn.close()

    return jsonify({
        "success": True,
        "message": f"Account '{username}' ({role.capitalize()}) created successfully.",
        "account_id": new_id
    })


@admin_api_bp.route("/accounts/<int:account_id>", methods=["DELETE"])
@require_admin
def delete_managed_account(account_id):
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"

    if not is_master:
        return jsonify({"success": False, "message": "Access Denied: Only Master Owner can delete accounts."}), 403

    conn = get_db_connection()
    acc = conn.execute("SELECT * FROM admin_users WHERE id = ?", (account_id,)).fetchone()
    if not acc:
        conn.close()
        return jsonify({"success": False, "message": "Account not found."}), 404

    if (acc["role"] or acc["plan"] or "developer").lower() == "owner":
        conn.close()
        return jsonify({"success": False, "message": "Cannot delete master administrator account."}), 403

    conn.execute("DELETE FROM admin_users WHERE id = ?", (account_id,))
    conn.commit()
    try:
        sync_accounts(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": f"Account '{acc['username']}' deleted successfully."})


# -------------------------------------------------------------
# DASHBOARD OVERVIEW & STATS
# -------------------------------------------------------------
@admin_api_bp.route("/stats", methods=["GET"])
@require_admin
def get_stats():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() in ("owner", "admin", "manager")
    assigned_app_id = (current_admin["app_id"] or "").strip()
    username = current_admin["username"]

    app_id = request.args.get("app_id", "").strip()

    conn = get_db_connection()
    
    # Check database type and persistence
    from backend.database import is_postgres, get_database_url
    using_postgres = is_postgres()
    is_cloud_env = bool(os.environ.get("RENDER") or os.environ.get("DYNO") or os.environ.get("VERCEL"))
    has_persistence_warning = is_cloud_env and not using_postgres

    if is_master:
        user_apps = conn.execute("SELECT app_id FROM apps ORDER BY id ASC").fetchall()
    elif assigned_app_id:
        user_apps = conn.execute("SELECT app_id FROM apps WHERE app_id = ? OR created_by = ? ORDER BY id ASC", (assigned_app_id, username)).fetchall()
    else:
        user_apps = conn.execute("SELECT app_id FROM apps WHERE created_by = ? ORDER BY id ASC", (username,)).fetchall()

    user_app_ids = [r["app_id"] for r in user_apps]

    if not app_id and user_app_ids:
        app_id = user_app_ids[0]
    elif app_id and app_id not in user_app_ids and not is_master:
        app_id = user_app_ids[0] if user_app_ids else ""

    app_filter = "WHERE app_id = ?" if app_id else ("WHERE 1=0" if (not is_master and not user_app_ids) else "")
    params = (app_id,) if app_id else ()

    total_apps = len(user_app_ids) if not is_master else conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
    total_users = conn.execute(f"SELECT COUNT(*) FROM users {app_filter}", params).fetchone()[0]
    total_keys = conn.execute(f"SELECT COUNT(*) FROM license_keys {app_filter}", params).fetchone()[0]
    unused_keys = conn.execute(f"SELECT COUNT(*) FROM license_keys WHERE status = 'UNUSED' {'AND app_id = ?' if app_id else ('AND 1=0' if not is_master and not user_app_ids else '')}", params).fetchone()[0]
    active_users = conn.execute(f"SELECT COUNT(*) FROM users WHERE status = 'ACTIVE' {'AND app_id = ?' if app_id else ('AND 1=0' if not is_master and not user_app_ids else '')}", params).fetchone()[0]
    banned_users = conn.execute(f"SELECT COUNT(*) FROM users WHERE status = 'BANNED' {'AND app_id = ?' if app_id else ('AND 1=0' if not is_master and not user_app_ids else '')}", params).fetchone()[0]
    total_sessions = conn.execute(f"SELECT COUNT(*) FROM sessions {app_filter}", params).fetchone()[0]

    # Recent 10 audit logs
    logs_cursor = conn.execute(f"SELECT * FROM audit_logs {app_filter} ORDER BY timestamp DESC LIMIT 10", params)
    recent_logs = []
    for r in logs_cursor.fetchall():
        recent_logs.append({
            "id": r["id"],
            "app_id": r["app_id"],
            "action": r["action"],
            "username": r["username"],
            "ip_address": r["ip_address"],
            "details": r["details"],
            "timestamp": r["timestamp"],
            "formatted_time": datetime.fromtimestamp(r["timestamp"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        })

    # Level distribution
    level_rows = conn.execute(f"SELECT level, COUNT(*) as count FROM users {app_filter} GROUP BY level", params).fetchall()
    levels_distribution = {f"Level {r['level']}": r["count"] for r in level_rows}

    conn.close()

    return jsonify({
        "success": True,
        "stats": {
            "app_id": app_id,
            "total_apps": total_apps,
            "total_users": total_users,
            "active_users": active_users,
            "banned_users": banned_users,
            "total_keys": total_keys,
            "unused_keys": unused_keys,
            "used_keys": total_keys - unused_keys,
            "total_sessions": total_sessions,
            "levels_distribution": levels_distribution,
            "recent_logs": recent_logs
        },
        "database_info": {
            "type": "postgresql" if using_postgres else "sqlite",
            "persistent": using_postgres,
            "warning": has_persistence_warning,
            "warning_message": "⚠️ EPHEMERAL STORAGE: Applications will be deleted on server restart! Add DATABASE_URL environment variable with PostgreSQL to enable persistence." if has_persistence_warning else None
        }
    })


# -------------------------------------------------------------
# APPLICATION MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/apps", methods=["GET"])
@require_admin
def list_apps():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    assigned_app_id = (current_admin["app_id"] or "").strip()
    username = current_admin["username"]

    conn = get_db_connection()
    if is_master:
        apps = conn.execute("SELECT * FROM apps ORDER BY id ASC").fetchall()
    elif assigned_app_id:
        apps = conn.execute("SELECT * FROM apps WHERE app_id = ? OR created_by = ? ORDER BY id ASC", (assigned_app_id, username)).fetchall()
    else:
        apps = conn.execute("SELECT * FROM apps WHERE created_by = ? ORDER BY id ASC", (username,)).fetchall()

    app_list = []
    for a in apps:
        app_list.append({
            "id": a["id"],
            "app_id": a["app_id"],
            "name": a["name"],
            "secret": a["secret"],
            "version": a["version"],
            "status": a["status"],
            "download_url": a["download_url"],
            "hwid_lock": bool(a["hwid_lock"]),
            "webhook_url": a["webhook_url"] if is_master else ("[CONFIGURED_ENCRYPTED]" if a["webhook_url"] else ""),
            "description": a["description"] if "description" in a.keys() else "",
            "created_by": a["created_by"] if "created_by" in a.keys() and a["created_by"] else "sumx",
            "created_at": a["created_at"],
            "formatted_created": datetime.fromtimestamp(a["created_at"], timezone.utc).strftime("%Y-%m-%d")
        })
    conn.close()
    return jsonify({"success": True, "apps": app_list, "is_owner": is_master})


@admin_api_bp.route("/apps", methods=["POST"])
@require_admin
def create_app():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    caller_role = (current_admin["role"] or "").lower()
    caller_plan = (current_admin["plan"] or caller_role or "developer").lower()

    if not is_master and (caller_plan == "manager" or caller_role == "manager"):
        return jsonify({"success": False, "message": "Manager accounts cannot create applications."}), 403

    data = request.get_json(silent=True) or request.form.to_dict()
    name = data.get("name", "").strip()
    version = data.get("version", "1.0").strip()
    download_url = data.get("download_url", "").strip()
    webhook_url = data.get("webhook_url", "").strip()
    description = data.get("description", "").strip()
    hwid_lock = 1 if data.get("hwid_lock", True) else 0

    if not name:
        return jsonify({"success": False, "message": "App name is required."}), 400

    app_id = generate_owner_id(10)
    secret = generate_app_secret(32)
    now_ts = int(datetime.now(timezone.utc).timestamp())
    creator_username = current_admin["username"]

    conn = get_db_connection()
    try:
        conn.execute("""
        INSERT INTO apps (app_id, name, secret, version, status, download_url, hwid_lock, webhook_url, description, created_at, created_by)
        VALUES (?, ?, ?, ?, 'ONLINE', ?, ?, ?, ?, ?, ?)
        """, (app_id, name, secret, version, download_url, hwid_lock, webhook_url, description, now_ts, creator_username))
        conn.commit()
        try:
            sync_apps(conn)
        except Exception:
            pass
    except Exception as e:
        conn.close()
        return jsonify({"success": False, "message": f"Error creating app: {str(e)}"}), 400

    conn.close()
    return jsonify({
        "success": True,
        "message": "Application created successfully.",
        "app": {
            "app_id": app_id,
            "name": name,
            "secret": secret,
            "version": version
        }
    })


@admin_api_bp.route("/apps/<app_id>", methods=["PUT"])
@require_admin
def update_app(app_id):
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"

    data = request.get_json(silent=True) or request.form.to_dict()
    conn = get_db_connection()
    app = conn.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,)).fetchone()
    if not app:
        conn.close()
        return jsonify({"success": False, "message": "App not found."}), 404

    name = data.get("name", app["name"]).strip()
    # Only Master Owner can update or change secrets
    secret = data.get("secret", app["secret"]).strip() if is_master else app["secret"]
    version = data.get("version", app["version"]).strip()
    status = data.get("status", app["status"]).strip().upper()
    download_url = data.get("download_url", app["download_url"]).strip()
    hwid_lock = 1 if data.get("hwid_lock", bool(app["hwid_lock"])) else 0
    webhook_url = data.get("webhook_url", app["webhook_url"]).strip() if is_master else app["webhook_url"]
    existing_desc = app["description"] if "description" in app.keys() else ""
    description = data.get("description", existing_desc).strip()

    conn.execute("""
    UPDATE apps 
    SET name = ?, secret = ?, version = ?, status = ?, download_url = ?, hwid_lock = ?, webhook_url = ?, description = ?
    WHERE app_id = ?
    """, (name, secret, version, status, download_url, hwid_lock, webhook_url, description, app_id))
    conn.commit()
    try:
        sync_apps(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": "App updated successfully."})


@admin_api_bp.route("/apps/<app_id>", methods=["DELETE"])
@require_admin
def delete_app(app_id):
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    caller_role = (current_admin["role"] or "").lower()
    caller_plan = (current_admin["plan"] or caller_role or "developer").lower()

    if not is_master and (caller_plan == "manager" or caller_role == "manager"):
        return jsonify({"success": False, "message": "Manager accounts cannot delete applications."}), 403

    conn = get_db_connection()
    # Cascade delete
    conn.execute("DELETE FROM apps WHERE app_id = ?", (app_id,))
    conn.execute("DELETE FROM license_keys WHERE app_id = ?", (app_id,))
    conn.execute("DELETE FROM users WHERE app_id = ?", (app_id,))
    conn.execute("DELETE FROM variables WHERE app_id = ?", (app_id,))
    conn.execute("DELETE FROM files WHERE app_id = ?", (app_id,))
    conn.execute("DELETE FROM sessions WHERE app_id = ?", (app_id,))
    conn.commit()
    try:
        sync_apps(conn)
        sync_keys(conn)
        sync_users(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": "Application and all associated data deleted."})



# -------------------------------------------------------------
# LICENSE KEY MANAGEMENT & GENERATOR
# -------------------------------------------------------------
@admin_api_bp.route("/keys", methods=["GET"])
@require_admin
def list_keys():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    assigned_app_id = (current_admin["app_id"] or "").strip()
    role = (current_admin["role"] or current_admin.get("plan", "")).lower()

    app_id = request.args.get("app_id", "").strip()
    if not is_master and assigned_app_id:
        app_id = assigned_app_id

    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "").strip().upper()

    conn = get_db_connection()
    query = "SELECT * FROM license_keys WHERE 1=1"
    params = []

    if app_id:
        query += " AND app_id = ?"
        params.append(app_id)
    if status_filter:
        query += " AND status = ?"
        params.append(status_filter)
    if search:
        query += " AND (key_code LIKE ? OR used_by LIKE ? OR notes LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += " ORDER BY id DESC LIMIT 500"
    rows = conn.execute(query, params).fetchall()

    key_list = []
    for k in rows:
        key_code_val = k["key_code"]
        used_by_val = k["used_by"]

        if not is_master:
            if role == "manager":
                parts = key_code_val.split("-")
                if len(parts) >= 4:
                    key_code_val = f"{parts[0]}-••••-••••-{parts[-1]}"

        key_list.append({
            "id": k["id"],
            "app_id": k["app_id"],
            "key_code": key_code_val,
            "level": k["level"],
            "duration_days": k["duration_days"],
            "status": k["status"],
            "used_by": used_by_val,
            "used_at": k["used_at"],
            "created_by": k["created_by"],
            "created_at": k["created_at"],
            "formatted_created": datetime.fromtimestamp(k["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "notes": k["notes"] if is_master else ("[Protected Note]" if k["notes"] else ""),
            "is_encrypted": not is_master
        })
    conn.close()

    return jsonify({"success": True, "keys": key_list, "is_owner": is_master})


@admin_api_bp.route("/keys/generate", methods=["POST"])
@require_admin
def generate_keys():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    prefix = data.get("prefix", "").strip().upper()
    mask = data.get("mask", "").strip()
    count = min(int(data.get("count", data.get("amount", 1))), 1000)
    level = int(data.get("level", 1))
    notes = data.get("notes", data.get("note", "")).strip()

    # Charset options
    lowercase = data.get("lowercase", False)
    if isinstance(lowercase, str):
        lowercase = lowercase.lower() in ["true", "1", "yes"]
    uppercase = data.get("uppercase", True)
    if isinstance(uppercase, str):
        uppercase = uppercase.lower() in ["true", "1", "yes"]

    # Expiry calculation
    unit = (data.get("unit") or data.get("expiry_unit") or "days").lower()
    duration = float(data.get("duration", data.get("duration_days", 30)))
    if unit in ["lifetime", "never"] or duration == -1:
        duration_days = -1
    elif unit in ["hours", "hour"]:
        duration_days = round(duration / 24.0, 4)
    elif unit in ["months", "month"]:
        duration_days = duration * 30.0
    elif unit in ["years", "year"]:
        duration_days = duration * 365.0
    else:
        duration_days = duration

    if not app_id:
        return jsonify({"success": False, "message": "App ID is required."}), 400

    conn = get_db_connection()
    now_ts = int(datetime.now(timezone.utc).timestamp())
    generated_keys = []

    charset = ""
    if uppercase:
        charset += "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    if lowercase:
        charset += "abcdefghijklmnopqrstuvwxyz0123456789"
    if not charset:
        charset = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

    for _ in range(count):
        if mask and "*" in mask:
            chars = list(mask)
            for i in range(len(chars)):
                if chars[i] == "*":
                    chars[i] = secrets.choice(charset)
            key_code = "".join(chars)
        elif prefix:
            key_code = generate_license_key(prefix=prefix)
        else:
            # Default KeyAuth standard 6x6 format
            p1 = ''.join(secrets.choice(charset) for _ in range(6))
            p2 = ''.join(secrets.choice(charset) for _ in range(6))
            p3 = ''.join(secrets.choice(charset) for _ in range(6))
            p4 = ''.join(secrets.choice(charset) for _ in range(6))
            p5 = ''.join(secrets.choice(charset) for _ in range(6))
            p6 = ''.join(secrets.choice(charset) for _ in range(6))
            key_code = f"{p1}-{p2}-{p3}-{p4}-{p5}-{p6}"

        try:
            conn.execute("""
            INSERT INTO license_keys (app_id, key_code, level, duration_days, status, created_by, created_at, notes)
            VALUES (?, ?, ?, ?, 'UNUSED', ?, ?, ?)
            """, (app_id, key_code, level, duration_days, request.current_admin["username"], now_ts, notes))
            generated_keys.append(key_code)
        except Exception:
            pass

    conn.commit()
    try:
        sync_keys(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({
        "success": True,
        "message": f"Generated {len(generated_keys)} license keys.",
        "keys": generated_keys
    })


@admin_api_bp.route("/keys/<int:key_id>", methods=["DELETE"])
@require_admin
def delete_key(key_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM license_keys WHERE id = ?", (key_id,))
    conn.commit()
    try:
        sync_keys(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "Key deleted."})


@admin_api_bp.route("/keys/<int:key_id>/status", methods=["PUT"])
@require_admin
def update_key_status(key_id):
    data = request.get_json(silent=True) or request.form.to_dict()
    new_status = data.get("status", "ACTIVE").upper()
    conn = get_db_connection()
    conn.execute("UPDATE license_keys SET status = ? WHERE id = ?", (new_status, key_id))
    conn.commit()
    try:
        sync_keys(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": f"Key status updated to {new_status}."})


@admin_api_bp.route("/keys/bulk-delete", methods=["POST"])
@require_admin
def bulk_delete_keys():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    status = data.get("status", "").strip().upper() # e.g. "UNUSED" or "USED"
    
    conn = get_db_connection()
    if status and app_id:
        conn.execute("DELETE FROM license_keys WHERE app_id = ? AND status = ?", (app_id, status))
    elif app_id:
        conn.execute("DELETE FROM license_keys WHERE app_id = ?", (app_id,))
    conn.commit()
    try:
        sync_keys(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": "Keys cleared."})


# -------------------------------------------------------------
# USER MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/users", methods=["GET"])
@require_admin
def list_users():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    assigned_app_id = (current_admin["app_id"] or "").strip()

    app_id = request.args.get("app_id", "").strip()
    if not is_master and assigned_app_id:
        app_id = assigned_app_id

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    query = "SELECT * FROM users WHERE 1=1"
    params = []

    if app_id:
        query += " AND app_id = ?"
        params.append(app_id)
    if search:
        query += " AND (username LIKE ? OR hwid LIKE ? OR ip_address LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += " ORDER BY id DESC LIMIT 500"
    rows = conn.execute(query, params).fetchall()

    user_list = []
    for u in rows:
        user_list.append({
            "id": u["id"],
            "app_id": u["app_id"],
            "username": u["username"],
            "hwid": u["hwid"] or "",
            "level": u["level"],
            "expiry_timestamp": u["expiry_timestamp"],
            "expiry_formatted": format_expiry(u["expiry_timestamp"]),
            "ip_address": u["ip_address"] or "",
            "status": u["status"],
            "last_login": u["last_login"],
            "last_login_formatted": datetime.fromtimestamp(u["last_login"], timezone.utc).strftime("%Y-%m-%d %H:%M") if u["last_login"] else "Never",
            "created_at": u["created_at"],
            "created_formatted": datetime.fromtimestamp(u["created_at"], timezone.utc).strftime("%Y-%m-%d"),
            "is_encrypted": False
        })
    conn.close()

    return jsonify({"success": True, "users": user_list, "is_owner": is_master})


@admin_api_bp.route("/users", methods=["POST"])
@require_admin
def create_manual_user():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    email = data.get("email", "").strip()
    subscription = data.get("subscription", "").strip()
    level = int(data.get("level", 1) if str(data.get("level", "1")).isdigit() else 1)
    duration_days = float(data.get("duration_days", 30))
    hwid = data.get("hwid", "").strip()
    hwid_affected = data.get("hwid_affected", True)
    if isinstance(hwid_affected, str):
        hwid_affected = hwid_affected.lower() in ["true", "1", "yes"]

    # Expiration parse
    expiration_val = data.get("expiration")
    if expiration_val:
        try:
            if isinstance(expiration_val, (int, float)):
                expiry_ts = int(expiration_val)
            elif str(expiration_val).isdigit():
                expiry_ts = int(expiration_val)
            else:
                dt = datetime.fromisoformat(expiration_val.replace("Z", "+00:00"))
                expiry_ts = int(dt.timestamp())
        except Exception:
            expiry_ts = calculate_expiry(duration_days)
    else:
        expiry_ts = calculate_expiry(duration_days)

    if not app_id or not username:
        return jsonify({"success": False, "message": "App ID and username are required."}), 400

    if not password:
        password = secrets.token_hex(6)

    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM users WHERE app_id = ? AND username = ? COLLATE NOCASE", (app_id, username)).fetchone()
    if existing:
        conn.close()
        return jsonify({"success": False, "message": "Username already exists in this application."}), 409

    now_ts = int(datetime.now(timezone.utc).timestamp())
    pwd_hash, salt = hash_password(password)
    initial_hwid = hwid if hwid_affected else ""

    conn.execute("""
    INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, '127.0.0.1', 'ACTIVE', 0, ?)
    """, (app_id, username, pwd_hash, salt, initial_hwid, level, expiry_ts, now_ts))
    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": f"User '{username}' created successfully."})


@admin_api_bp.route("/apps/<app_id>/refresh-secret", methods=["POST"])
@require_admin
def refresh_app_secret(app_id):
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    assigned_app_id = (current_admin["app_id"] or "").strip()
    username = current_admin["username"]

    conn = get_db_connection()
    app = conn.execute("SELECT * FROM apps WHERE app_id = ?", (app_id,)).fetchone()
    if not app:
        conn.close()
        return jsonify({"success": False, "message": "Application not found."}), 404

    # Allow if master owner or user created this app or user is assigned to this app
    if not is_master and assigned_app_id != app_id and app["created_by"] != username:
        conn.close()
        return jsonify({"success": False, "message": "Access Denied: You do not have permission to refresh this application's secret."}), 403

    new_secret = generate_app_secret(32)
    conn.execute("UPDATE apps SET secret = ? WHERE app_id = ?", (new_secret, app_id))
    conn.commit()
    try:
        sync_apps(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({"success": True, "message": "Secret refreshed.", "secret": new_secret})


@admin_api_bp.route("/users/<int:user_id>", methods=["PUT"])
@require_admin
def update_user(user_id):
    data = request.get_json(silent=True) or request.form.to_dict()
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "message": "User not found."}), 404

    level = int(data.get("level", user["level"]))
    status = data.get("status", user["status"]).upper()
    password = data.get("password", "").strip()

    if password:
        is_master = (request.current_admin.get("role") or "developer").lower() == "owner"
        if not is_master:
            conn.close()
            return jsonify({"success": False, "message": "Password modification restricted. Only Master Owner can change user passwords. GO TO OWNER."}), 403
        pwd_hash, salt = hash_password(password)
        conn.execute("UPDATE users SET level = ?, status = ?, password_hash = ?, salt = ? WHERE id = ?",
                     (level, status, pwd_hash, salt, user_id))
    else:
        conn.execute("UPDATE users SET level = ?, status = ? WHERE id = ?", (level, status, user_id))

    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "User updated."})


@admin_api_bp.route("/owner/change-user-password", methods=["POST"])
@require_admin
def owner_change_user_password():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    if not is_master:
        return jsonify({
            "success": False, 
            "message": "Access Denied: Only Master Owner (role='owner') can change passwords."
        }), 403

    data = request.get_json(silent=True) or request.form.to_dict()
    account_id = data.get("account_id") or data.get("acc_id")
    app_id = (data.get("app_id") or "").strip()
    username = (data.get("username") or "").strip()
    new_password = (data.get("new_password") or "").strip()

    if not new_password or len(new_password) < 4:
        return jsonify({
            "success": False, 
            "message": "New password must be at least 4 characters long."
        }), 400

    conn = get_db_connection()

    # Priority 1: Target is an admin account by account_id
    if account_id:
        target = conn.execute("SELECT * FROM admin_users WHERE id = ?", (account_id,)).fetchone()
        if not target:
            conn.close()
            return jsonify({"success": False, "message": "Account not found."}), 404
        pwd_hash, salt = hash_password(new_password)
        conn.execute("UPDATE admin_users SET password_hash = ?, salt = ?, plain_pass = '' WHERE id = ?", (pwd_hash, salt, account_id))
        conn.commit()
        try:
            sync_accounts(conn)
        except Exception:
            pass
        log_event("SYSTEM", "OWNER_ACCOUNT_PWD_CHANGE", current_admin.get("username", "owner"), request.remote_addr, f"Owner updated password for account '{target['username']}' ({target['role']})")
        conn.close()
        return jsonify({"success": True, "message": f"Password for account '{target['username']}' ({target['role'].upper()}) updated successfully!"})

    # Priority 2: Target is an application end-user by app_id and username
    if app_id and username:
        app_row = conn.execute("SELECT name FROM apps WHERE app_id = ?", (app_id,)).fetchone()
        app_name = app_row["name"] if app_row else app_id

        user = conn.execute(
            "SELECT id, username FROM users WHERE app_id = ? AND username = ? COLLATE NOCASE",
            (app_id, username)
        ).fetchone()
        if not user:
            conn.close()
            return jsonify({
                "success": False, 
                "message": f"User '{username}' not found in application '{app_name}'."
            }), 404

        pwd_hash, salt = hash_password(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
            (pwd_hash, salt, user["id"])
        )
        conn.commit()

        try:
            sync_users(conn)
        except Exception:
            pass

        log_event(app_id, "OWNER_USER_PWD_CHANGE", current_admin.get("username", "owner"), request.remote_addr, f"Owner changed password for user '{user['username']}' in app '{app_name}'")
        conn.close()

        return jsonify({
            "success": True, 
            "message": f"Password for user '{user['username']}' in application '{app_name}' updated successfully!"
        })

    # Priority 3: Target is an admin account by username (without app_id)
    if username:
        target = conn.execute("SELECT * FROM admin_users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if target:
            pwd_hash, salt = hash_password(new_password)
            conn.execute("UPDATE admin_users SET password_hash = ?, salt = ?, plain_pass = '' WHERE id = ?", (pwd_hash, salt, target["id"]))
            conn.commit()
            try:
                sync_accounts(conn)
            except Exception:
                pass
            log_event("SYSTEM", "OWNER_ACCOUNT_PWD_CHANGE", current_admin.get("username", "owner"), request.remote_addr, f"Owner updated password for account '{target['username']}' ({target['role']})")
            conn.close()
            return jsonify({"success": True, "message": f"Password for account '{target['username']}' ({target['role'].upper()}) updated successfully!"})

    conn.close()
    return jsonify({
        "success": False, 
        "message": "Account or User selection and New Password are required."
    }), 400


@admin_api_bp.route("/users/<int:user_id>/reset-hwid", methods=["POST"])
@require_admin
def reset_user_hwid(user_id):
    conn = get_db_connection()
    conn.execute("UPDATE users SET hwid = '' WHERE id = ?", (user_id,))
    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "HWID reset successfully."})


@admin_api_bp.route("/users/reset-all-hwid", methods=["POST"])
@require_admin
def reset_all_users_hwid():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    if not app_id:
        return jsonify({"success": False, "message": "App ID is required."}), 400

    conn = get_db_connection()
    conn.execute("UPDATE users SET hwid = '' WHERE app_id = ?", (app_id,))
    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "All users' HWID reset successfully."})


@admin_api_bp.route("/users/<int:user_id>/extend", methods=["POST"])
@require_admin
def extend_user_time(user_id):
    data = request.get_json(silent=True) or request.form.to_dict()
    days = float(data.get("days", 30))

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"success": False, "message": "User not found."}), 404

    now_ts = int(datetime.now(timezone.utc).timestamp())
    current_expiry = user["expiry_timestamp"]

    if days == -1 or current_expiry == -1:
        new_expiry = -1
    else:
        base_time = max(current_expiry, now_ts)
        new_expiry = int(base_time + (days * 86400))

    conn.execute("UPDATE users SET expiry_timestamp = ? WHERE id = ?", (new_expiry, user_id))
    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()

    return jsonify({
        "success": True, 
        "message": "Subscription time extended.",
        "expiry_formatted": format_expiry(new_expiry)
    })


@admin_api_bp.route("/users/extend-bulk", methods=["POST"])
@require_admin
def extend_users_bulk():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    user_id = data.get("user_id", "all")
    unit = (data.get("unit") or "days").lower()
    duration = float(data.get("duration", 30))
    active_only = data.get("active_only", False)
    if isinstance(active_only, str):
        active_only = active_only.lower() in ["true", "1", "yes"]

    multiplier = 86400 # days
    if unit in ["hours", "hour"]:
        multiplier = 3600
    elif unit in ["months", "month"]:
        multiplier = 86400 * 30
    elif unit in ["years", "year"]:
        multiplier = 86400 * 365
    
    seconds_to_add = int(duration * multiplier)
    now_ts = int(datetime.now(timezone.utc).timestamp())

    conn = get_db_connection()
    if str(user_id).lower() == "all" or not user_id:
        query = "SELECT id, expiry_timestamp FROM users WHERE app_id = ?"
        params = [app_id]
        if active_only:
            query += " AND status = 'ACTIVE' AND (expiry_timestamp > ? OR expiry_timestamp = -1)"
            params.append(now_ts)
        users = conn.execute(query, params).fetchall()
        for u in users:
            if u["expiry_timestamp"] != -1:
                base_time = max(u["expiry_timestamp"], now_ts)
                new_expiry = base_time + seconds_to_add
                conn.execute("UPDATE users SET expiry_timestamp = ? WHERE id = ?", (new_expiry, u["id"]))
    else:
        u = conn.execute("SELECT id, expiry_timestamp FROM users WHERE id = ?", (user_id,)).fetchone()
        if u and u["expiry_timestamp"] != -1:
            base_time = max(u["expiry_timestamp"], now_ts)
            new_expiry = base_time + seconds_to_add
            conn.execute("UPDATE users SET expiry_timestamp = ? WHERE id = ?", (new_expiry, user_id))

    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "Users extended successfully."})


@admin_api_bp.route("/users/subtract-bulk", methods=["POST"])
@require_admin
def subtract_users_bulk():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    user_id = data.get("user_id", "all")
    unit = (data.get("unit") or "days").lower()
    duration = float(data.get("duration", 1))

    multiplier = 86400
    if unit in ["hours", "hour"]:
        multiplier = 3600
    elif unit in ["months", "month"]:
        multiplier = 86400 * 30
    elif unit in ["years", "year"]:
        multiplier = 86400 * 365
    
    seconds_to_sub = int(duration * multiplier)

    conn = get_db_connection()
    if str(user_id).lower() == "all" or not user_id:
        users = conn.execute("SELECT id, expiry_timestamp FROM users WHERE app_id = ?", (app_id,)).fetchall()
        for u in users:
            if u["expiry_timestamp"] != -1:
                new_expiry = max(0, u["expiry_timestamp"] - seconds_to_sub)
                conn.execute("UPDATE users SET expiry_timestamp = ? WHERE id = ?", (new_expiry, u["id"]))
    else:
        u = conn.execute("SELECT id, expiry_timestamp FROM users WHERE id = ?", (user_id,)).fetchone()
        if u and u["expiry_timestamp"] != -1:
            new_expiry = max(0, u["expiry_timestamp"] - seconds_to_sub)
            conn.execute("UPDATE users SET expiry_timestamp = ? WHERE id = ?", (new_expiry, user_id))

    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "Time subtracted from users successfully."})


@admin_api_bp.route("/users/<int:user_id>", methods=["DELETE"])
@require_admin
def delete_user(user_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    try:
        sync_users(conn)
    except Exception:
        pass
    conn.close()
    return jsonify({"success": True, "message": "User deleted."})


# -------------------------------------------------------------
# VARIABLES MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/variables", methods=["GET"])
@require_admin
def list_variables():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    app_id = request.args.get("app_id", "").strip()

    conn = get_db_connection()
    if app_id:
        rows = conn.execute("SELECT * FROM variables WHERE app_id = ? ORDER BY id DESC", (app_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM variables ORDER BY id DESC").fetchall()

    var_list = []
    for v in rows:
        var_list.append({
            "id": v["id"],
            "app_id": v["app_id"],
            "name": v["name"],
            "value": v["value"] if is_master else "[ENCRYPTED_VALUE_HIDDEN]",
            "protected_level": v["protected_level"],
            "created_at": v["created_at"],
            "is_encrypted": not is_master
        })
    conn.close()
    return jsonify({"success": True, "variables": var_list, "is_owner": is_master})


@admin_api_bp.route("/variables", methods=["POST"])
@require_admin
def create_variable():
    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    name = data.get("name", "").strip()
    value = data.get("value", "").strip()
    level = int(data.get("protected_level", 1))

    if not app_id or not name:
        return jsonify({"success": False, "message": "App ID and variable name required."}), 400

    now_ts = int(datetime.now(timezone.utc).timestamp())
    conn = get_db_connection()
    try:
        conn.execute("""
        INSERT INTO variables (app_id, name, value, protected_level, created_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(app_id, name) DO UPDATE SET value = excluded.value, protected_level = excluded.protected_level
        """, (app_id, name, value, level, now_ts))
        conn.commit()
    except Exception as e:
        conn.close()
        return jsonify({"success": False, "message": f"Variable already exists or error: {e}"}), 400

    conn.close()
    return jsonify({"success": True, "message": "Variable created."})


@admin_api_bp.route("/variables/<int:var_id>", methods=["DELETE"])
@require_admin
def delete_variable(var_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM variables WHERE id = ?", (var_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Variable deleted."})


# -------------------------------------------------------------
# CLOUD PROTECTED FILES MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/files", methods=["GET"])
@require_admin
def list_files():
    app_id = request.args.get("app_id", "").strip()
    conn = get_db_connection()
    if app_id:
        rows = conn.execute("SELECT * FROM files WHERE app_id = ? ORDER BY id DESC", (app_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM files ORDER BY id DESC").fetchall()

    file_list = []
    for f in rows:
        file_list.append({
            "id": f["id"],
            "app_id": f["app_id"],
            "file_id": f["file_id"],
            "file_name": f["file_name"],
            "file_size": f["file_size"],
            "protected_level": f["protected_level"],
            "created_at": f["created_at"],
            "formatted_size": f"{round(f['file_size'] / 1024, 2)} KB"
        })
    conn.close()
    return jsonify({"success": True, "files": file_list})


@admin_api_bp.route("/files", methods=["POST"])
@require_admin
def upload_file():
    app_id = request.form.get("app_id", "").strip()
    level = int(request.form.get("protected_level", 1))

    if not app_id or "file" not in request.files:
        return jsonify({"success": False, "message": "App ID and file required."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "message": "No file selected."}), 400

    file_id = "txc_file_" + generate_token(12)
    saved_filename = f"{file_id}_{file.filename}"
    saved_path = os.path.join(STORAGE_DIR, saved_filename)
    file.save(saved_path)
    file_size = os.path.getsize(saved_path)

    now_ts = int(datetime.now(timezone.utc).timestamp())
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO files (app_id, file_id, file_name, file_path, file_size, protected_level, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (app_id, file_id, file.filename, saved_path, file_size, level, now_ts))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "File uploaded successfully.", "file_id": file_id})


@admin_api_bp.route("/files/<int:file_row_id>", methods=["DELETE"])
@require_admin
def delete_file(file_row_id):
    conn = get_db_connection()
    f = conn.execute("SELECT * FROM files WHERE id = ?", (file_row_id,)).fetchone()
    if f:
        if os.path.exists(f["file_path"]):
            try:
                os.remove(f["file_path"])
            except Exception:
                pass
        conn.execute("DELETE FROM files WHERE id = ?", (file_row_id,))
        conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "File deleted."})


# -------------------------------------------------------------
# AUDIT & LOGS MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/logs", methods=["GET"])
@require_admin
def list_logs():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    app_id = request.args.get("app_id", "").strip()
    conn = get_db_connection()
    if app_id:
        rows = conn.execute("SELECT * FROM audit_logs WHERE app_id = ? ORDER BY timestamp DESC LIMIT 200", (app_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 200").fetchall()

    log_list = []
    for r in rows:
        log_list.append({
            "id": r["id"],
            "app_id": r["app_id"],
            "action": r["action"],
            "username": r["username"],
            "ip_address": r["ip_address"] if is_master else "[ENCRYPTED_IP]",
            "details": r["details"],
            "timestamp": r["timestamp"],
            "formatted_time": datetime.fromtimestamp(r["timestamp"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        })
    conn.close()
    return jsonify({"success": True, "logs": log_list, "is_owner": is_master})


@admin_api_bp.route("/logs/clear", methods=["POST"])
@require_admin
def clear_logs():
    current_admin = request.current_admin
    is_master = (current_admin.get("role") or "developer").lower() == "owner"
    if not is_master:
        return jsonify({"success": False, "message": "Access Denied: Only Master Owner can clear audit logs."}), 403

    data = request.get_json(silent=True) or request.form.to_dict()
    app_id = data.get("app_id", "").strip()
    conn = get_db_connection()
    if app_id:
        conn.execute("DELETE FROM audit_logs WHERE app_id = ?", (app_id,))
    else:
        conn.execute("DELETE FROM audit_logs")
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Logs cleared."})


# -------------------------------------------------------------
# STORAGE & BACKUP MANAGEMENT
# -------------------------------------------------------------
@admin_api_bp.route("/storage/sync", methods=["POST"])
@require_admin
def manual_storage_sync():
    conn = get_db_connection()
    try:
        sync_all_to_storage(conn)
    finally:
        conn.close()
    return jsonify({"success": True, "message": "All data synchronized to storage/ folder successfully."})


@admin_api_bp.route("/storage/status", methods=["GET"])
@require_admin
def storage_status():
    from backend.storage_manager import load_json_file, STORAGE_DIR
    stats = load_json_file("system_stats.json", default={})
    return jsonify({
        "success": True,
        "storage_dir": STORAGE_DIR,
        "stats": stats
    })
