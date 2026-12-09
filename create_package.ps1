# Create Minimal Package (18 Files)
$source = "e:\SRC\WEBSITE\keyuath\keyuath"
$target = "e:\SRC\WEBSITE\keyuath\keyuath_minimal"

# Clean and create target
if (Test-Path $target) { Remove-Item $target -Recurse -Force }
New-Item -ItemType Directory -Path $target | Out-Null

# Root files (5)
Copy-Item "$source\app.py" "$target\"
Copy-Item "$source\wsgi.py" "$target\"
Copy-Item "$source\requirements.txt" "$target\"
Copy-Item "$source\Procfile" "$target\"
Copy-Item "$source\render.yaml" "$target\"

# Backend directories
New-Item -ItemType Directory -Path "$target\backend" -Force | Out-Null
New-Item -ItemType Directory -Path "$target\backend\routes" -Force | Out-Null
New-Item -ItemType Directory -Path "$target\backend\templates" -Force | Out-Null
New-Item -ItemType Directory -Path "$target\backend\static" -Force | Out-Null
New-Item -ItemType Directory -Path "$target\backend\static\css" -Force | Out-Null
New-Item -ItemType Directory -Path "$target\backend\static\js" -Force | Out-Null

# Backend core (5)
Copy-Item "$source\backend\__init__.py" "$target\backend\"
Copy-Item "$source\backend\server.py" "$target\backend\"
Copy-Item "$source\backend\database.py" "$target\backend\"
Copy-Item "$source\backend\crypto_utils.py" "$target\backend\"
Copy-Item "$source\backend\storage_manager.py" "$target\backend\"

# Routes (3)
if (Test-Path "$source\backend\routes\__init__.py") {
    Copy-Item "$source\backend\routes\__init__.py" "$target\backend\routes\"
} else {
    New-Item -ItemType File -Path "$target\backend\routes\__init__.py" | Out-Null
}
Copy-Item "$source\backend\routes\api_v1.py" "$target\backend\routes\"
Copy-Item "$source\backend\routes\admin_api.py" "$target\backend\routes\"

# Frontend (4)
Copy-Item "$source\backend\templates\dashboard.html" "$target\backend\templates\"
Copy-Item "$source\backend\static\SUMX.png" "$target\backend\static\"
Copy-Item "$source\backend\static\css\dashboard.css" "$target\backend\static\css\"
Copy-Item "$source\backend\static\js\dashboard.js" "$target\backend\static\js\"

Write-Host "========================================" -ForegroundColor Green
Write-Host "  SUCCESS! Package Created" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Location: $target" -ForegroundColor Yellow
Write-Host "Files: 18 (under 100 limit)" -ForegroundColor Yellow
Write-Host ""
Write-Host "Opening folder..." -ForegroundColor Cyan
Start-Process explorer $target
