import hashlib
import hmac
import secrets
import string
import time
import base64
from datetime import datetime, timezone
try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad, unpad
    HAS_PYCRYPTODOME = True
except ImportError:
    HAS_PYCRYPTODOME = False


def hash_password(password: str, salt: str = None) -> tuple[str, str]:
    """Hash password with SHA-256 and salt."""
    if not salt:
        salt = secrets.token_hex(16)
    hashed = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return hashed, salt


def verify_password(password: str, hashed: str, salt: str) -> bool:
    """Verify password against hashed value."""
    computed_hash = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return hmac.compare_digest(computed_hash, hashed)


def generate_token(length: int = 32) -> str:
    """Generate cryptographically secure random alphanumeric token."""
    return secrets.token_urlsafe(length)


def generate_app_secret(length: int = 32) -> str:
    """Generate 64-character hex secret string like 'ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0'."""
    return secrets.token_hex(length)


def generate_owner_id(length: int = 10) -> str:
    """Generate alphanumeric Account Owner / App ID like '32CUFGiBFU'."""
    chars = string.ascii_uppercase + string.ascii_lowercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


def generate_license_key(prefix: str = "sumx", sections: int = 4, section_len: int = 4) -> str:
    """Generate format like sumx-A89F-78K2-99XZ"""
    chars = string.ascii_uppercase + string.digits
    parts = []
    if prefix:
        parts.append(prefix.upper().strip())
    for _ in range(sections):
        part = "".join(secrets.choice(chars) for _ in range(section_len))
        parts.append(part)
    return "-".join(parts)


def hash_hwid(raw_hwid: str) -> str:
    """Standardize and hash client HWID."""
    if not raw_hwid:
        return ""
    clean_hwid = str(raw_hwid).strip().lower()
    return hashlib.sha256(clean_hwid.encode("utf-8")).hexdigest()


def calculate_expiry(days: float) -> int:
    """Calculate expiry timestamp in seconds from current UTC time. -1 for lifetime."""
    if days is None or days < 0:
        return -1
    now_ts = int(datetime.now(timezone.utc).timestamp())
    return int(now_ts + (days * 86400))


def is_expired(expiry_timestamp: int) -> bool:
    """Check if timestamp is expired. -1 means lifetime (never expires)."""
    if expiry_timestamp == -1:
        return False
    now_ts = int(datetime.now(timezone.utc).timestamp())
    return now_ts > expiry_timestamp


def format_expiry(expiry_timestamp: int) -> str:
    """Human readable expiry string."""
    if expiry_timestamp == -1:
        return "Lifetime"
    try:
        dt = datetime.fromtimestamp(expiry_timestamp, timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        return "Unknown"


def encrypt_payload(data: str, secret_key: str) -> str:
    """AES-256-CBC payload encryption if pycryptodome is available, otherwise base64."""
    if not HAS_PYCRYPTODOME:
        return base64.b64encode(data.encode("utf-8")).decode("utf-8")
    
    key = hashlib.sha256(secret_key.encode("utf-8")).digest()
    iv = secrets.token_bytes(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded = pad(data.encode("utf-8"), AES.block_size)
    encrypted = cipher.encrypt(padded)
    return base64.b64encode(iv + encrypted).decode("utf-8")


def decrypt_payload(encrypted_b64: str, secret_key: str) -> str:
    """AES-256-CBC payload decryption."""
    if not HAS_PYCRYPTODOME:
        return base64.b64decode(encrypted_b64.encode("utf-8")).decode("utf-8")
    
    try:
        raw = base64.b64decode(encrypted_b64.encode("utf-8"))
        iv = raw[:16]
        encrypted = raw[16:]
        key = hashlib.sha256(secret_key.encode("utf-8")).digest()
        cipher = AES.new(key, AES.MODE_CBC, iv)
        decrypted = unpad(cipher.decrypt(encrypted), AES.block_size)
        return decrypted.decode("utf-8")
    except Exception:
        return ""
