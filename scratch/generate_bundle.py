import os
import io
import zipfile
import base64

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
backend_path = os.path.join(ROOT_DIR, "backend")

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(backend_path):
        if "__pycache__" in root or os.path.join("backend", "storage") in root:
            continue
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, ROOT_DIR)
            zf.write(full_path, rel_path)

b64_data = base64.b64encode(buf.getvalue()).decode("utf-8")

bundle_code = f'''BACKEND_B64 = """{b64_data}"""

def extract_backend():
    import os, io, base64, zipfile
    print("[*] Synchronizing latest security-hardened backend files from backend_bundle.py...")
    try:
        data = base64.b64decode(BACKEND_B64.strip())
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(".")
        marker = os.path.join("backend", ".v2_5_installed")
        try:
            with open(marker, "w") as f:
                f.write("v2.5_security_hardened_20261002")
        except Exception:
            pass
        print("[*] [SUCCESS] All backend files extracted and synchronized (v2.5)!")
    except Exception as exc:
        print("[!] [ERROR] Backend extraction failed: " + str(exc))
'''

bundle_file = os.path.join(ROOT_DIR, "backend_bundle.py")
with open(bundle_file, "w", encoding="utf-8") as f:
    f.write(bundle_code)

print("Updated backend_bundle.py successfully generated with latest backend files!")
