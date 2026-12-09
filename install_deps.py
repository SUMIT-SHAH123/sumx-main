#!/usr/bin/env python3
"""
Quick dependency installer for SUM X Auth
"""
import subprocess
import sys

def install_package(package):
    """Install a Python package using pip"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        return True
    except subprocess.CalledProcessError:
        return False

def main():
    print("=" * 60)
    print("  SUM X Auth - Dependency Installer")
    print("=" * 60)
    print()
    
    packages = [
        "Flask>=3.0.0",
        "flask-cors>=4.0.0",
        "requests>=2.31.0",
    ]
    
    # Optional packages
    optional_packages = [
        "gunicorn>=21.2.0",
        "psycopg2-binary>=2.9.9"
    ]
    
    print("Installing core dependencies...")
    print()
    
    failed = []
    for package in packages:
        print(f"Installing {package}...")
        if not install_package(package):
            failed.append(package)
            print(f"  ✗ Failed: {package}")
        else:
            print(f"  ✓ Installed: {package}")
        print()
    
    print("Installing optional dependencies (may fail on Windows)...")
    print()
    
    for package in optional_packages:
        print(f"Installing {package}...")
        if not install_package(package):
            print(f"  ⚠ Optional package failed: {package}")
        else:
            print(f"  ✓ Installed: {package}")
        print()
    
    print("=" * 60)
    if failed:
        print("⚠ INSTALLATION COMPLETED WITH ERRORS")
        print()
        print("Failed packages:")
        for pkg in failed:
            print(f"  - {pkg}")
        print()
        print("You may need to install these manually.")
    else:
        print("✓ ALL CORE DEPENDENCIES INSTALLED SUCCESSFULLY!")
    print("=" * 60)
    print()
    print("You can now run: python backend/server.py")
    print()

if __name__ == "__main__":
    main()
