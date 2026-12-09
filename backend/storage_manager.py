import os
import json
import sqlite3
import secrets
from datetime import datetime, timezone

STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "storage")
os.makedirs(STORAGE_DIR, exist_ok=True)


def get_storage_path(filename: str) -> str:
    """Get absolute path to a file in storage directory."""
    os.makedirs(STORAGE_DIR, exist_ok=True)
    return os.path.join(STORAGE_DIR, filename)


def save_json_file(filename: str, data: dict | list):
    """Safely write JSON data with indentation."""
    try:
        path = get_storage_path(filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[StorageManager Error] Failed to save {filename}: {e}")


def load_json_file(filename: str, default=None):
    """Safely load JSON data from storage."""
    try:
        path = get_storage_path(filename)
        if not os.path.exists(path):
            return default if default is not None else []
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[StorageManager Error] Failed to load {filename}: {e}")
        return default if default is not None else []


# ==================== SYNC FUNCTIONS ====================

def sync_accounts(conn=None):
    """Sync all admin, reseller, manager, and developer accounts to storage/accounts.json."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        query = """
        SELECT u.id, u.username, u.plain_pass, u.email, u.role, u.plan, u.app_id, u.allowed_levels, u.status, u.balance, u.created_at,
               a.name as app_name
        FROM admin_users u
        LEFT JOIN apps a ON u.app_id = a.app_id
        ORDER BY u.id ASC
        """
        rows = conn.execute(query).fetchall()
        accounts = []
        for r in rows:
            accounts.append({
                "id": r["id"],
                "username": r["username"],
                "password": "[PROTECTED_HASH]",
                "role": r["role"],
                "plan": r["plan"] or r["role"],
                "app_id": r["app_id"] or "",
                "app_name": r["app_name"] or "All Applications",
                "email": r["email"] or "",
                "allowed_levels": r["allowed_levels"] or "",
                "status": r["status"] or "ACTIVE",
                "balance": float(r["balance"] or 0.0),
                "created_at": r["created_at"],
                "formatted_date": datetime.fromtimestamp(r["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            })

        save_json_file("accounts.json", accounts)
    finally:
        if close_conn:
            conn.close()


def sync_apps(conn=None):
    """Sync all applications to storage/apps.json."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        rows = conn.execute("SELECT * FROM apps ORDER BY id ASC").fetchall()
        apps = []
        for a in rows:
            apps.append({
                "id": a["id"],
                "app_id": a["app_id"],
                "name": a["name"],
                "secret": a["secret"],
                "version": a["version"],
                "status": a["status"],
                "download_url": a["download_url"],
                "hwid_lock": bool(a["hwid_lock"]),
                "webhook_url": a["webhook_url"],
                "description": a["description"] if "description" in a.keys() else "",
                "created_at": a["created_at"],
                "formatted_created": datetime.fromtimestamp(a["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            })

        save_json_file("apps.json", apps)

        # Save app_info.json inside storage/applications/<app_name>/
        for a_data in apps:
            folder = get_safe_app_folder(a_data["name"], a_data["app_id"])
            with open(os.path.join(folder, "app_info.json"), "w", encoding="utf-8") as f:
                json.dump(a_data, f, indent=2, ensure_ascii=False)
    finally:
        if close_conn:
            conn.close()


def get_safe_app_folder(app_name: str, app_id: str = "") -> str:
    """Create and return clean folder path for an application inside storage/applications/."""
    clean_name = "".join(c for c in (app_name or "") if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    if not clean_name:
        clean_name = app_id or "default_app"
    app_folder = os.path.join(STORAGE_DIR, "applications", clean_name)
    os.makedirs(app_folder, exist_ok=True)
    return app_folder


def sync_keys(conn=None):
    """Sync all license keys to storage/licenses.json, storage/licenses.txt, and storage/applications/<app_name>/."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        query = """
        SELECT k.*, a.name as app_name
        FROM license_keys k
        LEFT JOIN apps a ON k.app_id = a.app_id
        ORDER BY k.id DESC
        """
        rows = conn.execute(query).fetchall()
        keys = []
        keys_by_app = {}

        # Also get list of all apps to ensure each app has its folder initialized
        all_apps = conn.execute("SELECT app_id, name FROM apps").fetchall()
        for a in all_apps:
            keys_by_app[a["name"]] = {"app_id": a["app_id"], "app_name": a["name"], "keys": []}

        for k in rows:
            app_id = k["app_id"]
            app_name = k["app_name"] or "Unknown App"
            created_str = datetime.fromtimestamp(k["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            key_data = {
                "id": k["id"],
                "app_id": app_id,
                "app_name": app_name,
                "key_code": k["key_code"],
                "level": k["level"],
                "duration_days": k["duration_days"],
                "status": k["status"],
                "used_by": k["used_by"] or None,
                "used_at": k["used_at"],
                "created_by": k["created_by"],
                "created_at": k["created_at"],
                "formatted_created": created_str,
                "notes": k["notes"] or ""
            }
            keys.append(key_data)

            if app_name not in keys_by_app:
                keys_by_app[app_name] = {"app_id": app_id, "app_name": app_name, "keys": []}
            keys_by_app[app_name]["keys"].append(key_data)

        # 1. Global JSON
        save_json_file("licenses.json", keys)

        # 2. Global Human-Readable Text File
        txt_lines = [
            "=" * 80,
            "                   SUM X — ALL APPLICATION LICENSE KEYS",
            f"Last Updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Total Licenses: {len(keys)}",
            "=" * 80,
            ""
        ]
        for k in keys:
            txt_lines.append(
                f"[{k['status']:7s}] Key: {k['key_code']:28s} | Application: {k['app_name']} (ID: {k['app_id']}) | "
                f"Level: {k['level']} | Days: {k['duration_days']:4g} | Used By: {k['used_by'] or 'None':15s} | "
                f"Created: {k['formatted_created']}"
            )
        txt_path = get_storage_path("licenses.txt")
        try:
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("\n".join(txt_lines) + "\n")
        except Exception as e:
            print(f"[StorageManager Error] Failed to write licenses.txt: {e}")

        # 3. Per-Application Subfolders inside storage/applications/<app_name>/
        for app_name, app_group in keys_by_app.items():
            folder = get_safe_app_folder(app_name, app_group["app_id"])
            
            # Application Licenses JSON
            with open(os.path.join(folder, "licenses.json"), "w", encoding="utf-8") as f:
                json.dump(app_group["keys"], f, indent=2, ensure_ascii=False)

            # Application Raw Keys List (for easy copy-paste)
            with open(os.path.join(folder, "keys_list.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(k["key_code"] for k in app_group["keys"]) + "\n")

            # Application Detailed Text
            unused_cnt = sum(1 for k in app_group["keys"] if k["status"] == "UNUSED")
            used_cnt = sum(1 for k in app_group["keys"] if k["status"] == "USED")
            app_lines = [
                "=" * 80,
                f"APPLICATION: {app_name} (ID: {app_group['app_id']}) — LICENSE KEYS",
                f"Total Licenses: {len(app_group['keys'])} | Unused: {unused_cnt} | Used: {used_cnt}",
                "=" * 80,
                ""
            ]
            for k in app_group["keys"]:
                app_lines.append(
                    f"[{k['status']:7s}] {k['key_code']} | Level: {k['level']} | Duration: {k['duration_days']:4g} Days | "
                    f"Used By: {k['used_by'] or 'None'} | Created: {k['formatted_created']}"
                )
            with open(os.path.join(folder, "licenses.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(app_lines) + "\n")

    finally:
        if close_conn:
            conn.close()


def sync_users(conn=None):
    """Sync all registered end-users to storage/users.json, storage/users.txt, and storage/applications/<app_name>/."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        query = """
        SELECT u.*, a.name as app_name
        FROM users u
        LEFT JOIN apps a ON u.app_id = a.app_id
        ORDER BY u.id DESC
        """
        rows = conn.execute(query).fetchall()
        users = []
        users_by_app = {}

        # Also get list of all apps to ensure each app has its folder initialized
        all_apps = conn.execute("SELECT app_id, name FROM apps").fetchall()
        for a in all_apps:
            users_by_app[a["name"]] = {"app_id": a["app_id"], "app_name": a["name"], "users": []}

        for u in rows:
            app_id = u["app_id"]
            app_name = u["app_name"] or "Unknown App"
            created_str = datetime.fromtimestamp(u["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            expiry_str = "Lifetime" if u["expiry_timestamp"] == -1 else (
                datetime.fromtimestamp(u["expiry_timestamp"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                if u["expiry_timestamp"] else "Expired"
            )
            last_login_str = (
                datetime.fromtimestamp(u["last_login"], timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                if u["last_login"] else "Never"
            )

            user_data = {
                "id": u["id"],
                "app_id": app_id,
                "app_name": app_name,
                "username": u["username"],
                "hwid": u["hwid"] or "",
                "level": u["level"],
                "expiry_timestamp": u["expiry_timestamp"],
                "expiry_formatted": expiry_str,
                "ip_address": u["ip_address"] or "",
                "status": u["status"] or "ACTIVE",
                "last_login": u["last_login"],
                "last_login_formatted": last_login_str,
                "created_at": u["created_at"],
                "formatted_created": created_str
            }
            users.append(user_data)

            if app_name not in users_by_app:
                users_by_app[app_name] = {"app_id": app_id, "app_name": app_name, "users": []}
            users_by_app[app_name]["users"].append(user_data)

        # 1. Global JSON
        save_json_file("users.json", users)

        # 2. Global Human-Readable Text File
        txt_lines = [
            "=" * 80,
            "                   SUM X — ALL APPLICATION REGISTERED USERS",
            f"Last Updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Total Users: {len(users)}",
            "=" * 80,
            ""
        ]
        for u in users:
            txt_lines.append(
                f"[{u['status']:7s}] User: {u['username']:24s} | Application: {u['app_name']} (ID: {u['app_id']}) | "
                f"Level: {u['level']} | Expiry: {u['expiry_formatted']:23s} | IP: {u['ip_address']:15s} | "
                f"HWID: {u['hwid'][:18] + '...' if u['hwid'] else 'None':21s} | Last Login: {u['last_login_formatted']}"
            )
        txt_path = get_storage_path("users.txt")
        try:
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("\n".join(txt_lines) + "\n")
        except Exception as e:
            print(f"[StorageManager Error] Failed to write users.txt: {e}")

        # 3. Per-Application Subfolders inside storage/applications/<app_name>/
        for app_name, app_group in users_by_app.items():
            folder = get_safe_app_folder(app_name, app_group["app_id"])

            # Application Users JSON
            with open(os.path.join(folder, "users.json"), "w", encoding="utf-8") as f:
                json.dump(app_group["users"], f, indent=2, ensure_ascii=False)

            # Application Usernames List
            with open(os.path.join(folder, "users_list.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(u["username"] for u in app_group["users"]) + "\n")

            # Application Detailed Text
            active_cnt = sum(1 for u in app_group["users"] if u["status"] == "ACTIVE")
            app_lines = [
                "=" * 80,
                f"APPLICATION: {app_name} (ID: {app_group['app_id']}) — REGISTERED USERS",
                f"Total Users: {len(app_group['users'])} | Active Users: {active_cnt}",
                "=" * 80,
                ""
            ]
            for u in app_group["users"]:
                app_lines.append(
                    f"[{u['status']:7s}] {u['username']:24s} | Level: {u['level']} | Expiry: {u['expiry_formatted']:23s} | "
                    f"IP: {u['ip_address']:15s} | HWID: {u['hwid'][:18] + '...' if u['hwid'] else 'None':21s} | "
                    f"Created: {u['formatted_created']}"
                )
            with open(os.path.join(folder, "users.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(app_lines) + "\n")

    finally:
        if close_conn:
            conn.close()


def sync_all_apps_records(conn=None):
    """Write complete comprehensive human-readable report grouped by application to storage/all_apps_records.txt."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        apps = conn.execute("SELECT * FROM apps ORDER BY id ASC").fetchall()
        report = [
            "=" * 85,
            "               SUM X — COMPLETE SYSTEM APPLICATION RECORDS",
            f"Last Synced: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Total Applications: {len(apps)}",
            "=" * 85,
            ""
        ]

        for app in apps:
            app_id = app["app_id"]
            app_name = app["name"]
            keys = conn.execute("SELECT * FROM license_keys WHERE app_id = ? ORDER BY id DESC", (app_id,)).fetchall()
            users = conn.execute("SELECT * FROM users WHERE app_id = ? ORDER BY id DESC", (app_id,)).fetchall()

            unused_cnt = sum(1 for k in keys if k["status"] == "UNUSED")
            used_cnt = sum(1 for k in keys if k["status"] == "USED")

            report.append("=" * 85)
            report.append(f"APPLICATION: {app_name} (App ID: {app_id})")
            report.append(f"Status: {app['status']} | Version: {app['version']} | HWID Lock: {'Enabled' if app['hwid_lock'] else 'Disabled'}")
            report.append(f"Total Licenses: {len(keys)} (Unused: {unused_cnt}, Used: {used_cnt}) | Total Users: {len(users)}")
            report.append("-" * 85)

            report.append("  [LICENSE KEYS]")
            if keys:
                for idx, k in enumerate(keys, 1):
                    created_str = datetime.fromtimestamp(k["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                    report.append(
                        f"    {idx:2d}. [{k['status']:6s}] {k['key_code']} | Level {k['level']} | "
                        f"Duration: {k['duration_days']:4g} Days | Used By: {k['used_by'] or 'None'} | "
                        f"Created By: {k['created_by']} ({created_str})"
                    )
            else:
                report.append("    (No license keys created yet for this application)")

            report.append("")
            report.append("  [REGISTERED USERS]")
            if users:
                for idx, u in enumerate(users, 1):
                    created_str = datetime.fromtimestamp(u["created_at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                    expiry_str = "Lifetime" if u["expiry_timestamp"] == -1 else (
                        datetime.fromtimestamp(u["expiry_timestamp"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                        if u["expiry_timestamp"] else "Expired"
                    )
                    report.append(
                        f"    {idx:2d}. [{u['status']:6s}] User: {u['username']} | Level {u['level']} | "
                        f"Expiry: {expiry_str} | IP: {u['ip_address']} | HWID: {u['hwid'][:18] + '...' if u['hwid'] else 'None'} | "
                        f"Joined: {created_str}"
                    )
            else:
                report.append("    (No registered users yet for this application)")

            report.append("")

        txt_path = get_storage_path("all_apps_records.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(report) + "\n")
    except Exception as e:
        print(f"[StorageManager Error] Failed to write all_apps_records.txt: {e}")
    finally:
        if close_conn:
            conn.close()


def sync_owner_credentials():
    """Write master owner credentials — NEVER store plaintext passwords."""
    close_conn = False
    conn = None
    try:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True
        row = conn.execute(
            "SELECT username, password_hash, salt FROM admin_users "
            "WHERE LOWER(role) = 'owner' ORDER BY id ASC LIMIT 1"
        ).fetchone()
    except Exception as e:
        print(f"[StorageManager Warning] Could not load owner from DB for sync: {e}")
        row = None

    if row:
        u = row["username"]
        h = row["password_hash"] or ""
        s = row["salt"] or ""
    else:
        u = "(set in backend/config.py)"
        h = ""
        s = ""

    creds_txt = (
        "============================================================\n"
        "              SUM X MASTER OWNER CREDENTIALS\n"
        "============================================================\n"
        f"Owner Username : {u}\n"
        "Password Store : [SALTED SHA-256 HASH ONLY — NO PLAINTEXT]\n"
        "Hash Algorithm : SHA-256 ( salt(16B hex) + password )\n"
        f"Salt (hex)     : {s}\n"
        f"Hash (hex)     : {h}\n"
        "Default Role   : Root Master Administrator (Owner Account)\n"
        "Portal Access  : Full Unrestricted Access\n"
        "Security Note  : Recover plaintext password via password reset.\n"
        "                 This file intentionally contains NO plaintext.\n"
        f"Last Updated   : {datetime.now(timezone.utc).isoformat()}\n"
        "============================================================\n"
    )
    txt_path = get_storage_path("owner_credentials.txt")
    try:
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(creds_txt)
    except Exception as e:
        print(f"[StorageManager Error] Failed to write owner_credentials.txt: {e}")

    save_json_file("owner_credentials.json", {
        "master_owner": {
            "username": u,
            "password_hash": h,
            "salt": s,
            "hash_algorithm": "SHA-256(salt + password)",
            "role": "owner",
            "plan": "owner",
            "storage_note": "Password stored as salted cryptographic hash. No plaintext retained."
        },
        "updated_at": datetime.now(timezone.utc).isoformat()
    })
    if conn and close_conn:
        try:
            conn.close()
        except Exception:
            pass


def sync_all_to_storage(conn=None):
    """Synchronize entire database and metrics to storage/ folder."""
    close_conn = False
    if conn is None:
        from backend.database import get_db_connection
        conn = get_db_connection()
        close_conn = True

    try:
        sync_owner_credentials()
        sync_apps(conn)
        sync_accounts(conn)
        sync_keys(conn)
        sync_users(conn)
        sync_all_apps_records(conn)

        # Write overall system metrics summary
        apps_count = conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
        users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        keys_count = conn.execute("SELECT COUNT(*) FROM license_keys").fetchone()[0]
        accounts_count = conn.execute("SELECT COUNT(*) FROM admin_users").fetchone()[0]

        summary = {
            "last_synced": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            "total_applications": apps_count,
            "total_users": users_count,
            "total_license_keys": keys_count,
            "total_managed_accounts": accounts_count,
            "storage_files": [
                "storage/accounts.json",
                "storage/apps.json",
                "storage/licenses.json",
                "storage/licenses.txt",
                "storage/users.json",
                "storage/users.txt",
                "storage/all_apps_records.txt",
                "storage/owner_credentials.txt",
                "storage/owner_credentials.json",
                "storage/system_stats.json",
                "storage/applications/<app_name>/"
            ]
        }
        save_json_file("system_stats.json", summary)
    finally:
        if close_conn:
            conn.close()


# ==================== RESTORE FROM STORAGE ====================

def restore_from_storage(conn):
    """
    Restore any missing data from storage/ JSON files into SQLite.
    Prevents data loss if SQLite was recreated/reset on server restart or cloud redeploy.
    """
    from backend.crypto_utils import hash_password, generate_token

    now_ts = int(datetime.now(timezone.utc).timestamp())

    # 1. Restore Apps
    stored_apps = load_json_file("apps.json", default=[])
    if isinstance(stored_apps, list) and len(stored_apps) > 0:
        for a in stored_apps:
            existing = conn.execute("SELECT id FROM apps WHERE app_id = ?", (a.get("app_id"),)).fetchone()
            if not existing and a.get("app_id") and a.get("name"):
                conn.execute("""
                INSERT INTO apps (app_id, name, secret, version, status, download_url, hwid_lock, webhook_url, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    a.get("app_id"),
                    a.get("name"),
                    a.get("secret", ""),
                    a.get("version", "1.0"),
                    a.get("status", "ONLINE"),
                    a.get("download_url", ""),
                    1 if a.get("hwid_lock", True) else 0,
                    a.get("webhook_url", ""),
                    a.get("description", ""),
                    a.get("created_at", now_ts)
                ))
        conn.commit()

    # 2. Restore Managed Accounts (Resellers, Managers, Developers)
    stored_accs = load_json_file("accounts.json", default=[])
    if isinstance(stored_accs, list) and len(stored_accs) > 0:
        for acc in stored_accs:
            username = acc.get("username", "").strip()
            acc_role = (acc.get("role") or acc.get("plan") or "").lower()
            if not username or acc_role == "owner":
                continue
            existing = conn.execute("SELECT id FROM admin_users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
            if not existing:
                pwd_hash, salt = hash_password(secrets.token_urlsafe(16))
                token = generate_token(32)
                role = acc.get("role", "manager").lower()
                conn.execute("""
                INSERT INTO admin_users (username, password_hash, salt, plain_pass, email, role, plan, app_id, allowed_levels, status, balance, token, created_at)
                VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    username,
                    pwd_hash,
                    salt,
                    acc.get("email", ""),
                    role,
                    acc.get("plan", role),
                    acc.get("app_id", ""),
                    acc.get("allowed_levels", ""),
                    acc.get("status", "ACTIVE"),
                    float(acc.get("balance", 0.0)),
                    token,
                    acc.get("created_at", now_ts)
                ))
        conn.commit()

    # 3. Restore License Keys
    stored_keys = load_json_file("licenses.json", default=[])
    if isinstance(stored_keys, list) and len(stored_keys) > 0:
        for k in stored_keys:
            key_code = k.get("key_code", "").strip()
            app_id = k.get("app_id", "").strip()
            if not key_code or not app_id:
                continue
            # Ensure app exists before inserting foreign key
            app_check = conn.execute("SELECT id FROM apps WHERE app_id = ?", (app_id,)).fetchone()
            if not app_check:
                continue
            existing = conn.execute("SELECT id FROM license_keys WHERE key_code = ?", (key_code,)).fetchone()
            if not existing:
                conn.execute("""
                INSERT INTO license_keys (app_id, key_code, level, duration_days, status, used_by, used_at, created_by, created_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    app_id,
                    key_code,
                    int(k.get("level", 1)),
                    float(k.get("duration_days", 30)),
                    k.get("status", "UNUSED"),
                    k.get("used_by"),
                    k.get("used_at"),
                    k.get("created_by", "admin"),
                    k.get("created_at", now_ts),
                    k.get("notes", "")
                ))
        conn.commit()

    # 4. Restore Users
    stored_users = load_json_file("users.json", default=[])
    if isinstance(stored_users, list) and len(stored_users) > 0:
        for u in stored_users:
            app_id = u.get("app_id", "").strip()
            username = u.get("username", "").strip()
            if not app_id or not username:
                continue
            app_check = conn.execute("SELECT id FROM apps WHERE app_id = ?", (app_id,)).fetchone()
            if not app_check:
                continue
            existing = conn.execute("SELECT id FROM users WHERE app_id = ? AND username = ?", (app_id, username)).fetchone()
            if not existing:
                pwd_hash, salt = hash_password("RestoredUserPassword123")
                conn.execute("""
                INSERT INTO users (app_id, username, password_hash, salt, hwid, level, expiry_timestamp, ip_address, status, last_login, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    app_id,
                    username,
                    pwd_hash,
                    salt,
                    u.get("hwid", ""),
                    int(u.get("level", 1)),
                    int(u.get("expiry_timestamp", -1)),
                    u.get("ip_address", "127.0.0.1"),
                    u.get("status", "ACTIVE"),
                    int(u.get("last_login", 0)),
                    int(u.get("created_at", now_ts))
                ))
        conn.commit()
