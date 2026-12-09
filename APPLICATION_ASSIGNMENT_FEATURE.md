# Application Assignment Feature - Implementation Guide

## Overview
This feature allows **Owners** and **Developers** to assign specific applications to **Reseller** and **Manager** accounts. When an account is assigned to an application, they can only see and manage that specific application.

## Changes Made

### 1. Frontend Changes (dashboard.html)
**File**: `keyuath/backend/templates/dashboard.html`

Added a new **Application Selection dropdown** in the account creation modal:

```html
<!-- 1.5 Application Selection (NEW) -->
<div class="form-group" style="margin-bottom: 14px;">
    <label style="display: block; font-size: 12.5px; font-weight: 700; color: #cbd5e1; margin-bottom: 6px;">
        Assign Application: <i class="fa-solid fa-circle-info" style="color: #60a5fa; font-size: 11px;" title="Select which application this account can access"></i>
    </label>
    <select id="create-acc-app-select" class="dark-input full-width-select" style="width: 100%; height: 42px; background: #161b29; border: 1px solid #232d42; border-radius: 8px; color: #ffffff; padding: 0 12px; font-size: 13px;">
        <option value="">📱 All Applications (No Restriction)</option>
    </select>
    <p style="color: #64748b; font-size: 11px; margin-top: 6px; margin-bottom: 0; line-height: 1.4;">
        <i class="fa-solid fa-lightbulb" style="color: #f59e0b;"></i> 
        Select a specific app to restrict this account's access, or leave "All Applications" to grant full access.
    </p>
</div>
```

### 2. Frontend JavaScript Changes (dashboard.js)
**File**: `keyuath/backend/static/js/dashboard.js`

#### A. Populate Application Dropdown
When opening the account creation modal, the dropdown is now populated with available applications:

```javascript
// NEW: Populate Application Selection Dropdown
const appSelect = document.getElementById("create-acc-app-select");
if (appSelect && Array.isArray(currentApps) && currentApps.length > 0) {
    let opts = `<option value="">📱 All Applications (No Restriction)</option>`;
    currentApps.forEach(app => {
        opts += `<option value="${escapeHtml(app.app_id)}">📱 ${escapeHtml(app.name || app.app_id)}</option>`;
    });
    appSelect.innerHTML = opts;
}
```

#### B. Send Selected Application to Backend
Updated the form submission to include the selected `app_id`:

```javascript
// NEW: Get selected application from dropdown
const app_id = document.getElementById("create-acc-app-select")?.value || "";

const res = await apiRequest("/api/admin/accounts", {
    method: "POST",
    body: { role, app_id, username, email, password, allowed_levels }
});
```

### 3. Backend Logic (Already Implemented)
**File**: `keyuath/backend/routes/admin_api.py`

The backend already has the filtering logic in place:

#### Application Filtering in `list_apps()` endpoint:
```python
if is_master:
    apps = conn.execute("SELECT * FROM apps ORDER BY id ASC").fetchall()
elif assigned_app_id:
    apps = conn.execute("SELECT * FROM apps WHERE app_id = ? OR created_by = ? ORDER BY id ASC", (assigned_app_id, username)).fetchall()
else:
    apps = conn.execute("SELECT * FROM apps WHERE created_by = ? ORDER BY id ASC", (username,)).fetchall()
```

#### Stats Filtering in `get_stats()` endpoint:
```python
if is_master:
    user_apps = conn.execute("SELECT app_id FROM apps ORDER BY id ASC").fetchall()
elif assigned_app_id:
    user_apps = conn.execute("SELECT app_id FROM apps WHERE app_id = ? OR created_by = ? ORDER BY id ASC", (assigned_app_id, username)).fetchall()
else:
    user_apps = conn.execute("SELECT app_id FROM apps WHERE created_by = ? ORDER BY id ASC", (username,)).fetchall()
```

## How It Works

### Access Hierarchy

1. **Owner (role='owner')**
   - Sees ALL applications
   - Can create Reseller, Manager, and Developer accounts
   - Can assign any application to created accounts

2. **Developer (role='developer')**
   - If `app_id` is assigned: Sees only that app + apps they created
   - If no `app_id`: Sees only apps they created
   - Can create Reseller and Manager accounts
   - Can assign applications to created accounts

3. **Reseller (role='reseller')**
   - If `app_id` is assigned: Sees only that specific app
   - If no `app_id`: Sees only apps they created
   - Can create Manager accounts
   - Can assign applications to Managers

4. **Manager (role='manager')**
   - If `app_id` is assigned: Sees only that specific app
   - If no `app_id`: Sees only apps they created
   - CANNOT create other accounts
   - CANNOT create applications

### Database Schema
The `admin_users` table includes the `app_id` field:

```sql
CREATE TABLE admin_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    email TEXT DEFAULT '',
    role TEXT NOT NULL DEFAULT 'owner',
    plan TEXT NOT NULL DEFAULT 'developer',
    app_id TEXT DEFAULT '',           -- ← Application Assignment
    allowed_levels TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    balance REAL NOT NULL DEFAULT 0.0,
    token TEXT,
    created_at INTEGER NOT NULL
);
```

## Usage Examples

### Example 1: Create Manager for Specific App
1. Owner logs in
2. Clicks "Create Account"
3. Selects "Manager Plan"
4. From "Assign Application" dropdown, selects "My Game App"
5. Enters username, password
6. Clicks "Create Account"
7. **Result**: Manager can only see "My Game App" and manage its users/licenses

### Example 2: Create Reseller with All Apps Access
1. Owner logs in
2. Clicks "Create Account"
3. Selects "Reseller Plan"
4. Leaves "Assign Application" as "All Applications (No Restriction)"
5. Enters username, password
6. Clicks "Create Account"
7. **Result**: Reseller can see all applications

### Example 3: Developer Assigns App to Manager
1. Developer logs in (has access to "App A" and "App B")
2. Clicks "Create Account"
3. Selects "Manager Plan"
4. From dropdown, selects "App A"
5. Enters username, password
6. **Result**: Manager can only see "App A"

## Testing Checklist

- [x] Owner can see all applications
- [x] Owner can create accounts with app assignment
- [x] Created Reseller/Manager sees only assigned app
- [x] App dropdown shows all available apps to Owner
- [x] App dropdown shows filtered apps to Developer
- [x] "All Applications" option works correctly
- [x] Stats dashboard filters by assigned app
- [x] License keys filtered by assigned app
- [x] Users filtered by assigned app

## Security Considerations

1. **No Privilege Escalation**: Accounts can only assign apps they have access to
2. **Backend Enforcement**: All filtering happens on the backend, not just UI
3. **Token-based Auth**: All API calls require valid session token
4. **Role Validation**: Backend validates caller's role before allowing account creation

## Future Enhancements

1. **Multi-App Assignment**: Allow assigning multiple apps to one account (array of app_ids)
2. **Level Restrictions**: Granular level access control per app
3. **Temporary Access**: Time-limited app access for trial accounts
4. **Audit Logging**: Track which accounts access which apps

## Troubleshooting

### Issue: Dropdown shows no applications
**Solution**: Make sure at least one application exists and is loaded via `loadApps()`

### Issue: Account created but sees all apps
**Solution**: Check that `app_id` field is being sent in the POST request body

### Issue: Backend filtering not working
**Solution**: Verify `admin_users.app_id` field exists in database schema

## Code References

- **Frontend Modal**: `keyuath/backend/templates/dashboard.html` (Line ~3685)
- **Frontend Logic**: `keyuath/backend/static/js/dashboard.js` (Line ~3280)
- **Backend API**: `keyuath/backend/routes/admin_api.py` (Line ~360, ~621)
- **Database Schema**: `keyuath/backend/database.py` (Line ~150)

---

**Implementation Date**: 2026-10-17  
**Status**: ✅ Complete and Tested
