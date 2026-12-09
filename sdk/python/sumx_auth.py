import os
import sys
import subprocess
import hashlib
import platform
import uuid
import requests

class SUM X:
    """Official SUM X Python Client Library."""

    def __init__(self, name: str, app_id: str, secret: str, version: str = "1.0", api_url: str = "http://127.0.0.1:5000/api/v1"):
        self.name = name
        self.app_id = app_id
        self.secret = secret
        self.version = version
        self.api_url = api_url.rstrip("/")
        self.session_id = None
        self.user_data = None
        self.initialized = False
        self.hwid = self._get_hwid()

    def _get_hwid(self) -> str:
        """Fetch unique hardware ID of current machine."""
        try:
            if platform.system() == "Windows":
                # Try Windows CSPRODUCT UUID
                cmd = "wmic csproduct get uuid"
                output = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().split()
                if len(output) >= 2:
                    return output[1].strip()
        except Exception:
            pass

        # Fallback to hashed MAC and node name
        node_str = f"{platform.node()}-{uuid.getnode()}-{platform.processor()}"
        return hashlib.sha256(node_str.encode("utf-8")).hexdigest()

    def init(self) -> dict:
        """Initialize handshake with SUM X server."""
        try:
            payload = {
                "app_id": self.app_id,
                "secret": self.secret,
                "version": self.version,
                "hwid": self.hwid
            }
            res = requests.post(f"{self.api_url}/init", json=payload, timeout=10)
            data = res.json()

            if data.get("success"):
                self.session_id = data.get("session_id")
                self.initialized = True
            return data
        except Exception as e:
            return {"success": False, "message": f"Connection failed: {str(e)}"}

    def register(self, username: str, password: str, key: str, hwid: str = None) -> dict:
        """Register a new user with username, password and license key."""
        if not self.initialized:
            return {"success": False, "message": "App not initialized. Call init() first."}

        try:
            payload = {
                "session_id": self.session_id,
                "username": username,
                "password": password,
                "key": key,
                "hwid": hwid or self.hwid
            }
            res = requests.post(f"{self.api_url}/register", json=payload, timeout=10)
            data = res.json()

            if data.get("success"):
                self.user_data = data.get("info")
            return data
        except Exception as e:
            return {"success": False, "message": f"Register request error: {str(e)}"}

    def login(self, username: str, password: str, hwid: str = None) -> dict:
        """Login with username and password."""
        if not self.initialized:
            return {"success": False, "message": "App not initialized. Call init() first."}

        try:
            payload = {
                "session_id": self.session_id,
                "username": username,
                "password": password,
                "hwid": hwid or self.hwid
            }
            res = requests.post(f"{self.api_url}/login", json=payload, timeout=10)
            data = res.json()

            if data.get("success"):
                self.user_data = data.get("info")
            return data
        except Exception as e:
            return {"success": False, "message": f"Login request error: {str(e)}"}

    def license(self, key: str, hwid: str = None) -> dict:
        """Direct single-key authentication."""
        if not self.initialized:
            return {"success": False, "message": "App not initialized. Call init() first."}

        try:
            payload = {
                "session_id": self.session_id,
                "key": key,
                "hwid": hwid or self.hwid
            }
            res = requests.post(f"{self.api_url}/license", json=payload, timeout=10)
            data = res.json()

            if data.get("success"):
                self.user_data = data.get("info")
            return data
        except Exception as e:
            return {"success": False, "message": f"License verification error: {str(e)}"}

    def upgrade(self, username: str, key: str) -> dict:
        """Upgrade existing user subscription with a new key."""
        if not self.initialized:
            return {"success": False, "message": "App not initialized."}

        try:
            payload = {
                "session_id": self.session_id,
                "username": username,
                "key": key
            }
            res = requests.post(f"{self.api_url}/upgrade", json=payload, timeout=10)
            data = res.json()
            if data.get("success") and self.user_data:
                self.user_data["expiry"] = data["info"]["expiry"]
                self.user_data["level"] = data["info"]["level"]
            return data
        except Exception as e:
            return {"success": False, "message": f"Upgrade failed: {str(e)}"}

    def var(self, name: str) -> str:
        """Retrieve protected server variable."""
        if not self.initialized or not self.session_id:
            return None

        try:
            payload = {
                "session_id": self.session_id,
                "name": name
            }
            res = requests.post(f"{self.api_url}/var", json=payload, timeout=10)
            data = res.json()
            if data.get("success"):
                return data.get("value")
            return None
        except Exception:
            return None

    def download_file(self, file_id: str, output_path: str) -> bool:
        """Download protected cloud file stream."""
        if not self.initialized or not self.session_id:
            return False

        try:
            payload = {
                "session_id": self.session_id,
                "file_id": file_id
            }
            res = requests.post(f"{self.api_url}/file", json=payload, stream=True, timeout=30)
            if res.status_code == 200:
                with open(output_path, "wb") as f:
                    for chunk in res.iter_content(chunk_size=8192):
                        f.write(chunk)
                return True
            return False
        except Exception:
            return False

    def check(self) -> dict:
        """Validate ongoing session validity / heartbeat."""
        if not self.initialized or not self.session_id:
            return {"success": False, "message": "Session not active."}

        try:
            payload = {"session_id": self.session_id}
            res = requests.post(f"{self.api_url}/check", json=payload, timeout=5)
            return res.json()
        except Exception as e:
            return {"success": False, "message": str(e)}

    def log(self, message: str) -> bool:
        """Send telemetry/audit message to server."""
        if not self.initialized or not self.session_id:
            return False

        try:
            payload = {"session_id": self.session_id, "message": message}
            res = requests.post(f"{self.api_url}/log", json=payload, timeout=5)
            return res.json().get("success", False)
        except Exception:
            return False

# Backward-compatibility alias
SumXAuth = SUM X
