import os
import zipfile
import io
import base64

ROOT_DIR = r"c:\Users\sumx\Desktop\keyuath"
backend_dir = os.path.join(ROOT_DIR, "backend")

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(backend_dir):
        for f in files:
            full_path = os.path.join(root, f)
            rel_path = os.path.relpath(full_path, ROOT_DIR)
            zf.write(full_path, rel_path)

b64 = base64.b64encode(buf.getvalue()).decode("ascii")
bundle_path = os.path.join(ROOT_DIR, "backend_bundle.py")
with open(bundle_path, "w", encoding="ascii") as out:
    out.write(f'BACKEND_B64 = """{b64}"""\n\n')
    out.write("""def extract_backend():
    import os, io, base64, zipfile
    if not os.path.exists("backend") or not os.path.exists(os.path.join("backend", "server.py")):
        print("[*] Auto-extracting embedded backend package...")
        data = base64.b64decode(BACKEND_B64.strip())
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(".")
        print("[*] Extraction complete.")
""")

print("Successfully generated backend_bundle.py! Size:", len(b64))
