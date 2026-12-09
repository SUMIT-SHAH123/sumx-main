// SUM X Dashboard Controller (SUM X Engine)
// ===== SUM X AUTH — Landing Page & Login Modal Controller =====
let _selectedPortal = 'developer';

function openLoginModal(portal) {
    console.log('openLoginModal called with portal:', portal);
    _selectedPortal = portal || 'developer';
    
    // Update both the new dropdown trigger UI AND the hidden native select
    const portalData = {
        developer: { icon: 'fa-code', color: '#60a5fa', label: 'Developer' },
        reseller:  { icon: 'fa-store', color: '#c084fc', label: 'Reseller' },
        manager:   { icon: 'fa-user-shield', color: '#67e8f9', label: 'Manager' },
        owner:     { icon: 'fa-crown', color: '#fbbf24', label: 'Owner' }
    };
    const pd = portalData[_selectedPortal] || portalData.developer;
    const triggerLabel = document.getElementById('portal-trigger-label');
    const triggerEl = document.getElementById('portal-trigger');
    const nativeSelect = document.getElementById('portal-select');
    if (triggerLabel) triggerLabel.innerHTML = '<i class="fa-solid ' + pd.icon + '" style="color:' + pd.color + ';"></i> ' + pd.label;
    if (triggerEl) triggerEl.style.borderColor = pd.color;
    if (nativeSelect) nativeSelect.value = _selectedPortal;
    
    // Sync legacy pbtn UI if present (older views)
    if (typeof selectPortal === 'function') {
        try { selectPortal(_selectedPortal); } catch (err) { /* ignore missing pbtn elements */ }
    }
    
    _updateModalForPortal(_selectedPortal);
    
    const overlay = document.getElementById('login-modal-overlay');
    console.log('Modal overlay element:', overlay);
    
    if (overlay) {
        // Force display styles
        overlay.style.display = 'flex';
        overlay.style.position = 'fixed';
        overlay.style.inset = '0';
        overlay.style.zIndex = '99999';
        overlay.style.alignItems = 'center';
        overlay.style.justifyContent = 'center';
        overlay.classList.add('active');
        console.log('Modal opened successfully');
    } else {
        console.error('Login modal overlay not found!');
    }
    
    document.body.style.overflow = 'hidden';
    // Scroll to top to prevent any scrolling issues
    window.scrollTo(0, 0);
}
function selectPortalFromDropdown(val) {
    _selectedPortal = val;
    _updateModalForPortal(val);
}
function _updateModalForPortal(plan) {
    const labels = { owner:'Sign In as Owner', developer:'Sign In as Developer', reseller:'Sign In as Reseller', manager:'Sign In as Manager' };
    // Update button text
    const t = document.getElementById('modal-btn-text');
    if (t) t.textContent = labels[plan] || 'Sign In';
    // Style the visible portal-trigger element & the login button color based on portal
    const triggerEl = document.getElementById('portal-trigger');
    const loginBtn = document.getElementById('modal-login-btn');
    const colors = { owner:'#fbbf24', developer:'#3b82f6', reseller:'#a78bfa', manager:'#22d3ee' };
    const btnGrads = {
        owner:'linear-gradient(135deg,#d97706,#92400e)',
        developer:'linear-gradient(135deg,#3b82f6,#1d4ed8)',
        reseller:'linear-gradient(135deg,#7c3aed,#4c1d95)',
        manager:'linear-gradient(135deg,#0891b2,#164e63)'
    };
    const shadows = {
        owner:'0 4px 18px rgba(217,119,6,0.4)',
        developer:'0 4px 18px rgba(59,130,246,0.35)',
        reseller:'0 4px 18px rgba(124,58,237,0.35)',
        manager:'0 4px 18px rgba(8,145,178,0.35)'
    };
    if (triggerEl) triggerEl.style.borderColor = colors[plan] || colors.developer;
    if (loginBtn) {
        loginBtn.style.background = btnGrads[plan] || btnGrads.developer;
        loginBtn.style.boxShadow = shadows[plan] || shadows.developer;
    }
}
function closeLoginModal() {
    const overlay = document.getElementById('login-modal-overlay');
    if (overlay) {
        overlay.classList.remove('active');
        overlay.style.display = 'none';
    }
    document.body.style.overflow = '';
}
function selectPortal(plan) {
    _selectedPortal = plan;
    const classMap = { owner:'own', developer:'dev', reseller:'res', manager:'mgr' };
    const anyBtn = document.getElementById('pbtn-owner') || document.getElementById('pbtn-developer');
    if (anyBtn) {
        ['owner','developer','reseller','manager'].forEach(p => {
            const btn = document.getElementById('pbtn-' + p);
            if (!btn) return;
            const isFullWidth = (p === 'owner' || p === 'developer');
            btn.className = 'pbtn ' + classMap[p] + (isFullWidth ? ' own-full' : '');
            if (p === plan) btn.classList.add('sel', classMap[p]);
            // Owner always gold-tinted
            if (p === 'owner') {
                btn.style.cssText = plan === 'owner'
                    ? 'border-color:#f59e0b;background:rgba(245,158,11,0.12);color:#fbbf24;grid-column:span 2;font-size:0.9rem;padding:12px;'
                    : 'border-color:rgba(245,158,11,0.25);background:rgba(245,158,11,0.05);color:#d97706;grid-column:span 2;font-size:0.9rem;padding:12px;';
            } else if (p === 'developer') {
                btn.style.cssText = 'grid-column:span 2;';
            } else {
                btn.style.cssText = '';
            }
        });
    }
    const labels = { owner:'Sign In as Owner', developer:'Sign In as Developer', reseller:'Sign In as Reseller', manager:'Sign In as Manager' };
    const t = document.getElementById('modal-btn-text');
    if (t) t.textContent = labels[plan] || 'Sign In';
    // Owner = gold button
    const loginBtn = document.getElementById('modal-login-btn');
    if (loginBtn && (plan === 'owner')) {
        loginBtn.style.background = 'linear-gradient(135deg,#d97706,#92400e)';
        loginBtn.style.boxShadow = '0 4px 18px rgba(217,119,6,0.4)';
    } else if (loginBtn && (plan !== 'owner')) {
        // Don't override here — _updateModalForPortal handles all 4 portal colors uniformly
    }
}
function handleModalLogin(e) {
    e.preventDefault();
    const username = document.getElementById('modal-username').value.trim();
    const password = document.getElementById('modal-password').value.trim();
    // Read portal from dropdown
    const dd = document.getElementById('portal-select');
    if (dd) _selectedPortal = dd.value;    if (!username || !password) { showToast('Please enter username and password','error'); return; }
    const btn = document.getElementById('modal-login-btn');
    if (btn) { btn.disabled = true; btn.innerHTML = 'Signing in...'; }
    fetch('/api/admin/login', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ username, password, plan: _selectedPortal })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            authToken = data.token;
            localStorage.setItem('toxic_admin_token', authToken);
            localStorage.setItem('sumx_admin_token', authToken);
            currentAdmin = data.admin;
            _switchToDashboard();
            if (currentAdmin.app_id) { activeAppId = currentAdmin.app_id; localStorage.setItem('sumx_active_app', activeAppId); }
            updateAdminUI(); applyPlanPermissions();
            showToast('Welcome ' + currentAdmin.username + '!');
            loadApps();
        } else {
            showToast(data.message || 'Login failed', 'error');
            if (btn) { btn.disabled = false; btn.innerHTML = '<span id="modal-btn-text">' + (({ owner:'Sign In as Owner', developer:'Sign In as Developer', reseller:'Sign In as Reseller', manager:'Sign In as Manager' })[_selectedPortal] || 'Sign In') + '</span> →'; }
        }
    })
    .catch(err => {
        showToast('Error: ' + err.message, 'error');
        if (btn) { btn.disabled = false; btn.innerHTML = '<span id="modal-btn-text">Sign In</span> →'; }
    });
}
function _switchToDashboard() {
    const landing = document.getElementById('landing-page');
    const overlay = document.getElementById('login-modal-overlay');
    const appWrapper = document.getElementById('app-wrapper');
    
    if (landing) landing.style.display = 'none';
    if (overlay) overlay.classList.remove('active');
    if (appWrapper) appWrapper.style.display = 'flex';
    
    document.body.classList.add('logged-in');
    document.body.style.overflow = '';
}

// Landing Page Navigation Functions (Not needed after login - removed)
window.showLandingHero = function() {
    showToast('Please use sidebar navigation', 'info');
};

window.showLandingFeatures = function() {
    showToast('Please use sidebar navigation', 'info');
};

window.showLandingSDK = function() {
    showToast('Please use sidebar navigation', 'info');
};

window.showLandingPricing = function() {
    showToast('Please use sidebar navigation', 'info');
};
document.addEventListener('DOMContentLoaded', function() {
    // Init portal dropdown styling on load
    _updateModalForPortal(_selectedPortal);
    const dd = document.getElementById('portal-select');
    if (dd) dd.value = _selectedPortal;
    // Close modal on backdrop click
    const overlay = document.getElementById('login-modal-overlay');
    if (overlay) overlay.addEventListener('click', function(e) { if (e.target === overlay) closeLoginModal(); });
    // Try restore session from localStorage
    const savedToken = localStorage.getItem('toxic_admin_token') || localStorage.getItem('sumx_admin_token');
    if (savedToken) {
        fetch('/api/admin/me', { headers:{ 'Authorization': 'Bearer ' + savedToken } })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                authToken = savedToken; currentAdmin = data.admin;
                _switchToDashboard();
                updateAdminUI(); applyPlanPermissions(); loadApps();
            }
        }).catch(() => {});
    }
    
    // Sidebar toggle functionality
    const sidebarToggle = document.getElementById('sidebar-toggle');
    const sidebar = document.querySelector('.sidebar');
    const sidebarBackdrop = document.getElementById('sidebar-backdrop');
    
    if (sidebarToggle && sidebar && sidebarBackdrop) {
        sidebarToggle.addEventListener('click', function(e) {
            e.stopPropagation();
            sidebar.classList.toggle('active');
            sidebarBackdrop.classList.toggle('active');
        });
        
        sidebarBackdrop.addEventListener('click', function() {
            sidebar.classList.remove('active');
            sidebarBackdrop.classList.remove('active');
        });
    }
});
// ===== END Landing Controller =====

function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
window.escapeHtml = escapeHtml;

let authToken = localStorage.getItem("sumx_admin_token") || localStorage.getItem("sumx_admin_token") || "";
let currentAdmin = null;
let currentApps = [];
let activeAppId = localStorage.getItem("sumx_active_app") || localStorage.getItem("sumx_active_app") || "";
let activeAppSecret = "";
let currentKeys = [];
let currentUsers = [];
let currentLang = "csharp";

// Plan Metadata & State
const PLAN_METADATA = {
    manager: {
        id: "manager",
        name: "Manager Plan",
        badge: "Manager",
        roleText: "Manager Subscription",
        dropdownTitle: "Manager Tier",
        color: "#38bdf8",
        icon: "fa-user-shield",
        desc: "Management & Moderation Tier"
    },
    reseller: {
        id: "reseller",
        name: "Reseller Plan",
        badge: "Reseller",
        roleText: "Reseller Subscription",
        dropdownTitle: "Reseller Tier",
        color: "#a855f7",
        icon: "fa-store",
        desc: "Key Distribution & Reseller Tier"
    },
    developer: {
        id: "developer",
        name: "Developer Plan",
        badge: "Developer Pro",
        roleText: "Developer Subscription",
        dropdownTitle: "Developer Pro",
        color: "#60a5fa",
        icon: "fa-code",
        desc: "All-Access Developer Suite"
    },
    owner: {
        id: "owner",
        name: "Owner Account",
        badge: "System Owner",
        roleText: "Owner Account",
        dropdownTitle: "Master Owner",
        color: "#f59e0b",
        icon: "fa-crown",
        desc: "Root Master Administrator"
    }
};

let selectedPlan = localStorage.getItem("sumx_selected_plan") || "developer";

// DOM Elements
const loginOverlay = document.getElementById("login-overlay");
const toastContainer = document.getElementById("toast-container");

// API Request Wrapper
async function apiRequest(endpoint, options = {}) {
    options.headers = options.headers || {};
    if (authToken) {
        options.headers["Authorization"] = `Bearer ${authToken}`;
    }
    if (!(options.body instanceof FormData) && options.body && typeof options.body === "object") {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(options.body);
    }

    try {
        const res = await fetch(endpoint, options);
        const text = await res.text();
        let data;
        try {
            data = JSON.parse(text);
        } catch (_) {
            data = { success: false, message: text || `HTTP ${res.status}` };
        }

        if (res.status === 401 && !endpoint.includes("/login")) {
            logout();
            throw new Error("Session expired. Please log in again.");
        }

        if (!res.ok && !data.success) {
            throw new Error(data.message || `Request failed with status ${res.status}`);
        }

        return data;
    } catch (err) {
        console.error("API Error:", err);
        throw err;
    }
}

// Toast Notifications
function showToast(message, type = "success") {
    if (!toastContainer) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    const icon = type === "success" ? "fa-circle-check" : "fa-circle-exclamation";
    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${message}</span>`;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = "0";
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

// Admin Plan & Role Helper
function getEffectivePlan() {
    const accRole = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase();
    if (accRole === "owner") {
        return "owner";
    }
    if (currentAdmin && currentAdmin.plan) {
        return currentAdmin.plan.toLowerCase();
    }
    if (currentAdmin && currentAdmin.role) {
        return currentAdmin.role.toLowerCase();
    }
    return (selectedPlan || "developer").toLowerCase();
}

function applyPlanPermissions() {
    const plan = getEffectivePlan();
    const roleLower = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase();
    const isMasterOwner = roleLower === "owner";
    const canManageAccounts = roleLower === "owner" || roleLower === "developer";
    
    // Tab Navigation Elements
    const accountsNav = document.querySelector('.nav-item[data-tab="accounts"]');
    const variablesNav = document.querySelector('.nav-item[data-tab="variables"]');
    const filesNav = document.querySelector('.nav-item[data-tab="files"]');
    const webhooksNav = document.querySelector('.nav-item[data-tab="webhooks"]');
    const implNav = document.querySelector('.nav-item[data-tab="implementation"]');

    // Managed Accounts Tab is reserved for Master Owner (role="owner") OR Developer (role="developer")
    if (accountsNav) {
        accountsNav.style.display = canManageAccounts ? "flex" : "none";
    }

    if (plan === "manager") {
        // MANAGER: Strictly Apps (view), Licenses, Users, Sessions, Settings
        if (variablesNav) variablesNav.style.display = "none";
        if (filesNav) filesNav.style.display = "none";
        if (webhooksNav) webhooksNav.style.display = "none";
        if (implNav) implNav.style.display = "none";

        // Active tab guard
        const activeNav = document.querySelector('.nav-item.active');
        if (activeNav) {
            const curTab = activeNav.getAttribute("data-tab");
            if (["accounts", "variables", "files", "webhooks", "implementation"].includes(curTab)) {
                switchTab("apps");
            }
        }
    } else if (plan === "reseller") {
        // RESELLER: Apps (view), Licenses, Users, Sessions, Settings
        if (variablesNav) variablesNav.style.display = "none";
        if (filesNav) filesNav.style.display = "none";
        if (webhooksNav) webhooksNav.style.display = "none";
        if (implNav) implNav.style.display = "none";

        const activeNav = document.querySelector('.nav-item.active');
        if (activeNav) {
            const curTab = activeNav.getAttribute("data-tab");
            if (["accounts", "variables", "files", "webhooks", "implementation"].includes(curTab)) {
                switchTab("apps");
            }
        }
    } else if (plan === "developer" && !isMasterOwner) {
        // DEVELOPER (Non-owner): Apps, Licenses, Users, Variables, Files, Webhooks, Implementation, Settings, Manage Accounts
        if (accountsNav) accountsNav.style.display = "flex";
        if (variablesNav) variablesNav.style.display = "flex";
        if (filesNav) filesNav.style.display = "flex";
        if (webhooksNav) webhooksNav.style.display = "flex";
        if (implNav) implNav.style.display = "flex";

        const activeNav = document.querySelector('.nav-item.active');
        if (activeNav) {
            const curTab = activeNav.getAttribute("data-tab");
            if (["variables", "files", "webhooks", "implementation"].includes(curTab)) {
                // Developer keeps accounts tab
            }
        }
    } else if (isMasterOwner) {
        // MASTER OWNER: All 10 tabs unlocked!
        if (accountsNav) accountsNav.style.display = "flex";
        if (variablesNav) variablesNav.style.display = "flex";
        if (filesNav) filesNav.style.display = "flex";
        if (webhooksNav) webhooksNav.style.display = "flex";
        if (implNav) implNav.style.display = "flex";
    } else {
        if (variablesNav) variablesNav.style.display = "flex";
        if (filesNav) filesNav.style.display = "flex";
        if (webhooksNav) webhooksNav.style.display = "flex";
        if (implNav) implNav.style.display = "flex";
    }

    // "+ Create Application" permission:
    // Manager: CANNOT create applications
    // Reseller, Developer, Owner: CAN create applications
    const createAppBtn = document.getElementById("btn-create-app-action");
    if (createAppBtn) {
        createAppBtn.style.display = (plan === "manager") ? "none" : "";
    }

    // Owner dedicated buttons in Accounts tab
    const ownerCreateBtn = document.getElementById("btn-owner-create-account");
    const generalAddBtn = document.getElementById("btn-add-account-action");
    const ownerChangeUserPwdBtn = document.getElementById("btn-owner-change-user-pwd");
    if (ownerCreateBtn) {
        ownerCreateBtn.style.display = isMasterOwner ? "inline-flex" : "none";
    }
    if (generalAddBtn) {
        const showAddBtn = (roleLower === "developer" || roleLower === "reseller");
        generalAddBtn.style.display = showAddBtn ? "inline-flex" : "none";
    }
    if (ownerChangeUserPwdBtn) {
        ownerChangeUserPwdBtn.style.display = isMasterOwner ? "inline-flex" : "none";
    }

    // Settings tab - password update permissions
    const nonOwnerNotice = document.getElementById("settings-non-owner-notice");
    const changePassForm = document.getElementById("change-password-form");
    if (nonOwnerNotice && changePassForm) {
        if (isMasterOwner) {
            nonOwnerNotice.style.display = "none";
            changePassForm.style.display = "block";
        } else {
            nonOwnerNotice.style.display = "block";
            changePassForm.style.display = "none";
        }
    }
}

// Admin UI Update Helper
function updateAdminUI() {
    if (!currentAdmin) return;
    const name = currentAdmin.username || "Developer";
    const letter = name.charAt(0).toUpperCase();
    const planKey = (currentAdmin.plan || selectedPlan || "developer").toLowerCase();
    const meta = PLAN_METADATA[planKey] || PLAN_METADATA.developer;
    const isOwner = planKey === "owner";

    // Sidebar avatar — show logo for owner, letter for others
    const adminNameEl = document.getElementById("current-admin-name");
    const adminAvatarEl = document.getElementById("admin-avatar-letter");
    const sidebarPlanEl = document.getElementById("sidebar-user-plan-badge");
    if (adminNameEl) adminNameEl.innerText = name;
    if (adminAvatarEl) {
        if (isOwner) {
            adminAvatarEl.innerHTML = '<img src="/static/SUMX.png" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">';
            adminAvatarEl.style.background = "transparent";
            adminAvatarEl.style.border = "2px solid #f59e0b";
            adminAvatarEl.style.padding = "0";
        } else {
            adminAvatarEl.innerHTML = letter;
            adminAvatarEl.style.background = "";
            adminAvatarEl.style.border = "";
            adminAvatarEl.style.padding = "";
        }
    }
    if (sidebarPlanEl) sidebarPlanEl.innerText = meta.name;

    // Topbar avatar — show logo for owner, letter for others
    const topAdminNameEl = document.getElementById("topbar-admin-name");
    const topAvatarEl = document.getElementById("topbar-avatar-letter");
    const topPlanBadgeEl = document.getElementById("topbar-plan-badge");
    if (topAdminNameEl) topAdminNameEl.innerText = name;
    if (topAvatarEl) {
        if (isOwner) {
            topAvatarEl.innerHTML = '<img src="/static/SUMX.png" style="width:100%;height:100%;object-fit:cover;border-radius:50%;">';
            topAvatarEl.style.background = "transparent";
            topAvatarEl.style.border = "2px solid #f59e0b";
            topAvatarEl.style.padding = "0";
            topAvatarEl.style.overflow = "hidden";
        } else {
            topAvatarEl.innerHTML = letter;
            topAvatarEl.style.background = "";
            topAvatarEl.style.border = "";
            topAvatarEl.style.padding = "";
            topAvatarEl.style.overflow = "";
        }
    }
    if (topPlanBadgeEl) topPlanBadgeEl.innerText = meta.roleText;

    // Dropdown header
    const dropTitle = document.getElementById("dropdown-plan-title");
    if (dropTitle) dropTitle.innerText = meta.dropdownTitle;

    // Apply Role & Plan UI Tab Permissions
    applyPlanPermissions();
}

// Profile Dropdown Toggle
function toggleProfileDropdown(e) {
    if (e) e.stopPropagation();
    const pill = document.getElementById("header-profile-pill");
    const menu = document.getElementById("profile-dropdown-menu");
    if (!menu || !pill) return;

    const isOpen = menu.classList.contains("active");
    if (isOpen) {
        closeProfileDropdown();
    } else {
        menu.classList.add("active");
        pill.classList.add("active");
    }
}

function closeProfileDropdown() {
    const pill = document.getElementById("header-profile-pill");
    const menu = document.getElementById("profile-dropdown-menu");
    if (menu) menu.classList.remove("active");
    if (pill) pill.classList.remove("active");
}

document.addEventListener("click", (e) => {
    const wrapper = document.querySelector(".profile-dropdown-wrapper");
    if (wrapper && !wrapper.contains(e.target)) {
        closeProfileDropdown();
    }
});

// ==================== 3-PLAN SELECTION FLOW ====================
window.selectPlanCard = function(plan) {
    if (!PLAN_METADATA[plan]) plan = "developer";
    selectedPlan = plan;
    localStorage.setItem("sumx_selected_plan", selectedPlan);

    // Update active highlight on cards
    document.querySelectorAll(".plan-select-card").forEach(c => {
        if (c.getAttribute("data-plan") === plan) {
            c.classList.add("active");
        } else {
            c.classList.remove("active");
        }
    });

    // Update bottom continue button
    const btnText = document.getElementById("btn-selected-plan-text");
    if (btnText) {
        btnText.innerText = PLAN_METADATA[plan].name;
    }
};

window.choosePlanAndProceed = function(plan, e) {
    if (e) e.stopPropagation();
    selectPlanCard(plan);
    proceedWithSelectedPlan();
};

window.proceedWithSelectedPlan = function() {
    goToAuthForm("login");
};

window.goToPlanSelection = function() {
    const planView = document.getElementById("plan-selection-view");
    const authView = document.getElementById("auth-form-view");
    if (planView) planView.style.display = "block";
    if (authView) authView.style.display = "none";
    selectPlanCard(selectedPlan);
};

window.goToAuthForm = function(mode = "login") {
    const planView = document.getElementById("plan-selection-view");
    const authView = document.getElementById("auth-form-view");
    if (planView) planView.style.display = "none";
    if (authView) authView.style.display = "block";

    syncAuthFormWithPlan(selectedPlan);
    toggleAuthMode(mode);
};

window.switchAuthFormPlan = function(plan) {
    if (!PLAN_METADATA[plan]) plan = "developer";
    selectedPlan = plan;
    localStorage.setItem("sumx_selected_plan", selectedPlan);
    syncAuthFormWithPlan(plan);
};

function syncAuthFormWithPlan(plan) {
    const meta = PLAN_METADATA[plan] || PLAN_METADATA.developer;

    // Indicator pill
    const indEl = document.getElementById("auth-selected-tier-indicator");
    const indName = document.getElementById("auth-indicator-tier-name");
    if (indEl) {
        indEl.className = `selected-tier-indicator ${plan}`;
    }
    if (indName) {
        indName.innerHTML = `<i class="fa-solid ${meta.icon}"></i> ${meta.name}`;
    }

    // Submit button texts (Fixed for the selected portal)
    const loginBtnText = document.getElementById("login-btn-text");
    if (loginBtnText) {
        loginBtnText.innerText = `Log In to ${meta.name}`;
    }
    const signupBtnText = document.getElementById("signup-btn-text");
    if (signupBtnText) {
        signupBtnText.innerText = `Register for ${meta.name}`;
    }
}

// In-Dashboard Plan Switcher Modal
window.openPlanSwitchModal = function() {
    const activePlan = (currentAdmin && currentAdmin.plan ? currentAdmin.plan : selectedPlan).toLowerCase();
    ["manager", "reseller", "developer"].forEach(p => {
        const card = document.getElementById(`modal-card-${p}`);
        const btn = document.getElementById(`btn-modal-plan-${p}`);
        if (card && btn) {
            if (p === activePlan) {
                card.classList.add("active");
                btn.innerText = "Current Plan";
            } else {
                card.classList.remove("active");
                btn.innerText = "Switch Plan";
            }
        }
    });
    openModal("switch-plan-modal");
};

window.switchActiveSessionPlan = async function(newPlan) {
    if (!PLAN_METADATA[newPlan]) return;
    try {
        const res = await apiRequest("/api/admin/select-plan", {
            method: "POST",
            body: { plan: newPlan }
        });
        if (res.success) {
            selectedPlan = newPlan;
            localStorage.setItem("sumx_selected_plan", newPlan);
            if (currentAdmin) currentAdmin.plan = newPlan;
            updateAdminUI();
            closeModal("switch-plan-modal");
            showToast(`Switched to ${PLAN_METADATA[newPlan].name}!`);
        } else {
            showToast(res.message || "Failed to switch plan", "error");
        }
    } catch (e) {
        showToast("Error switching plan: " + e.message, "error");
    }
};

// Authentication Check — replaced by DOMContentLoaded session restore above
async function checkAuth() {
    if (!authToken) {
        // Show landing page instead of old overlay
        const landing = document.getElementById('landing-page');
        const appWrapper = document.getElementById('app-wrapper');
        if (landing) landing.style.display = 'block';
        if (appWrapper) appWrapper.style.display = 'none';
        return;
    }
    try {
        const res = await apiRequest("/api/admin/me");
        if (res.success) {
            currentAdmin = res.admin;
            if (currentAdmin.plan) {
                selectedPlan = currentAdmin.plan;
                localStorage.setItem("sumx_selected_plan", selectedPlan);
            }
            _switchToDashboard();
            updateAdminUI();
            await loadApps();
        } else {
            const landing = document.getElementById('landing-page');
            const appWrapper = document.getElementById('app-wrapper');
            if (landing) landing.style.display = 'block';
            if (appWrapper) appWrapper.style.display = 'none';
        }
    } catch (e) {
        const landing = document.getElementById('landing-page');
        const appWrapper = document.getElementById('app-wrapper');
        if (landing) landing.style.display = 'block';
        if (appWrapper) appWrapper.style.display = 'none';
    }
}

function showLogin() {
    if (loginOverlay) {
        loginOverlay.classList.add("active");
        goToPlanSelection();
    }
}

function hideLogin() {
    if (loginOverlay) loginOverlay.classList.remove("active");
}

function logout() {
    authToken = "";
    localStorage.removeItem("sumx_admin_token");
    localStorage.removeItem("sumx_active_app");
    localStorage.removeItem("sumx_selected_plan");
    localStorage.removeItem("toxic_admin_token");
    localStorage.removeItem("toxic_active_app");
    currentAdmin = null;
    currentApps = [];
    activeAppId = "";
    activeAppSecret = "";
    closeProfileDropdown();
    syncActiveAppInfo();
    renderMyAppsList();

    // Show landing page
    document.body.classList.remove('logged-in');
    const landing = document.getElementById('landing-page');
    const appWrapper = document.getElementById('app-wrapper');
    
    if (landing) landing.style.display = 'block';
    if (appWrapper) appWrapper.style.display = 'none';
    
    window.scrollTo(0, 0);
}

// Login Form Submit
const loginForm = document.getElementById("admin-login-form");
if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const usernameInput = document.getElementById("login-username");
        const passwordInput = document.getElementById("login-password");
        if (!usernameInput || !passwordInput) return;

        const username = usernameInput.value.trim();
        const password = passwordInput.value.trim();

        try {
            const res = await apiRequest("/api/admin/login", {
                method: "POST",
                body: { username, password, plan: selectedPlan }
            });
            if (res.success) {
                authToken = res.token;
                localStorage.setItem("sumx_admin_token", authToken);
                localStorage.setItem("sumx_admin_token", authToken);
                currentAdmin = res.admin;
                currentApps = [];

                // If user has an assigned app_id (like a manager or reseller assigned to an app), switch to it
                if (currentAdmin.app_id) {
                    activeAppId = currentAdmin.app_id;
                    localStorage.setItem("sumx_active_app", activeAppId);
                    localStorage.setItem("sumx_active_app", activeAppId);
                } else {
                    activeAppId = "";
                    localStorage.removeItem("sumx_active_app");
                    localStorage.removeItem("sumx_active_app");
                }

                updateAdminUI();
                applyPlanPermissions();
                hideLogin();
                const planKey = (currentAdmin.plan || currentAdmin.role || selectedPlan || 'developer').toLowerCase();
                const planMeta = PLAN_METADATA[planKey] || PLAN_METADATA.developer;
                showToast(`Welcome ${currentAdmin.username}! Logged in as ${planMeta.name}`);
                await loadApps();
            } else {
                showToast(res.message || "Invalid credentials", "error");
            }
        } catch (err) {
            showToast("Login failed: " + err.message, "error");
        }
    });
}

// Sign Up Form Submit
const signupForm = document.getElementById("admin-signup-form");
if (signupForm) {
    signupForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const username = document.getElementById("signup-username")?.value.trim();
        const password = document.getElementById("signup-password")?.value.trim();
        if (!username || !password) {
            showToast("Please fill in username and password", "error");
            return;
        }
        try {
            const res = await apiRequest("/api/admin/register", {
                method: "POST",
                body: { username, password, plan: selectedPlan }
            });
            if (res.success) {
                authToken = res.token;
                localStorage.setItem("sumx_admin_token", authToken);
                localStorage.setItem("sumx_admin_token", authToken);
                currentAdmin = res.admin;
                updateAdminUI();
                hideLogin();
                showToast(`Account created with ${PLAN_METADATA[selectedPlan]?.name || 'Developer'}!`);
                await loadApps();
            } else {
                showToast(res.message || "Registration failed", "error");
            }
        } catch (err) {
            showToast("Registration failed: " + err.message, "error");
        }
    });
}

// Auth Mode Toggle (Login <-> Sign up)
window.toggleAuthMode = function(mode) {
    const loginForm = document.getElementById("admin-login-form");
    const signupForm = document.getElementById("admin-signup-form");
    const promptEl = document.getElementById("auth-header-prompt");
    
    if (mode === 'signup') {
        if (loginForm) loginForm.style.display = "none";
        if (signupForm) signupForm.style.display = "flex";
        if (promptEl) {
            promptEl.innerHTML = `Already have an account? <a href="javascript:void(0)" class="keyauth-blue-link" onclick="toggleAuthMode('login')">Log in</a>`;
        }
    } else {
        if (signupForm) signupForm.style.display = "none";
        if (loginForm) loginForm.style.display = "flex";
        if (promptEl) {
            promptEl.innerHTML = `Don't have an account yet? <a href="javascript:void(0)" class="keyauth-blue-link" onclick="toggleAuthMode('signup')">Sign up</a>`;
        }
    }
};

window.handleForgotPassword = function() {
    openModal("forgot-password-modal");
};

window.copyOwnerContact = function() {
    const ownerLabel = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase() === "owner"
        ? currentAdmin.username
        : (currentAdmin ? "the Master Owner" : "the Master Owner");
    showToast(`Contact any user with role="owner" (Root Master Owner tier) to request credential modifications.`, "info");
};

window.handleSocialAuth = function(provider) {
    showToast(`Connecting with ${provider}...`, "success");
};

const logoutBtn = document.getElementById("logout-btn");
if (logoutBtn) {
    logoutBtn.addEventListener("click", logout);
}

// Tab Navigation
function switchTab(tabName) {
    const plan = getEffectivePlan();
    const roleLower = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase();
    const isMasterOwner = roleLower === "owner";
    const canManageAccounts = roleLower === "owner" || roleLower === "developer";

    // Managed Accounts Tab is strictly restricted to Master Owner (role="owner") OR Developer (role="developer")
    if (tabName === "accounts" && !canManageAccounts) {
        showToast('Access Restricted: Managed Accounts are reserved for Master Owner (role="owner") and Developer (role="developer") accounts only.', "error");
        switchTab("apps");
        return;
    }
    
    // Role Tab Access Guards
    if (plan === "manager" && ["accounts", "variables", "files", "webhooks", "implementation"].includes(tabName)) {
        showToast("Manager accounts do not have access to this section.", "error");
        switchTab("apps");
        return;
    }

    if (plan === "reseller" && ["accounts", "variables", "files", "webhooks", "implementation"].includes(tabName)) {
        showToast("Reseller accounts do not have access to this section.", "error");
        switchTab("apps");
        return;
    }

    document.querySelectorAll(".nav-item").forEach(el => el.classList.remove("active"));
    const activeNav = document.querySelector(`.nav-item[data-tab="${tabName}"]`);
    if (activeNav) activeNav.classList.add("active");

    document.querySelectorAll(".tab-pane").forEach(pane => pane.classList.remove("active"));
    let targetPane = document.getElementById(`tab-${tabName}`);
    if (!targetPane && (tabName === "keys" || tabName === "licenses")) {
        targetPane = document.getElementById("tab-keys") || document.getElementById("tab-licenses");
    }
    if (targetPane) targetPane.classList.add("active");

    const tabMeta = {
        apps: {
            crumb: "Manage Apps",
            title: "Manage Applications",
            desc: 'Manage your applications. Applications are the backbone of all the data. <a href="#" class="text-blue" onclick="switchTab(\'sdk\')">Learn More.</a>'
        },
        keys: {
            crumb: "Licenses",
            title: "Licenses",
            desc: 'Licenses allow your users to register on your application. <a href="#" class="text-blue" onclick="openModal(\'generate-keys-modal\')">Learn More.</a>'
        },
        users: {
            crumb: "Users",
            title: "Users",
            desc: "Manage authenticated users registered on your application. Reset HWID or manage subscriptions."
        },
        accounts: {
            crumb: "Manage Accounts",
            title: "Manage Accounts & Sub-Portals",
            desc: "Create and manage accounts for Resellers, Managers, and Developers assigned to your applications."
        },
        tokens: {
            crumb: "Tokens",
            title: "Tokens",
            desc: "Manage authentication tokens and temporary sessions."
        },
        subscriptions: {
            crumb: "Subscriptions",
            title: "Subscriptions",
            desc: "Manage user subscriptions, tiers, and auto-renewals."
        },
        chats: {
            crumb: "Chats",
            title: "Chats",
            desc: "Real-time in-app chats and support communication channel."
        },
        sessions: {
            crumb: "Sessions",
            title: "Sessions & Security Logs",
            desc: "Real-time client telemetry, connection handshakes, and access audit trail."
        },
        webhooks: {
            crumb: "Webhooks",
            title: "Discord Webhooks",
            desc: "Receive real-time notifications on Discord when users register, login, or fail checks."
        },
        files: {
            crumb: "Files",
            title: "Protected Cloud Files",
            desc: "Upload encrypted binaries or assets streamable only by active authorized users."
        },
        variables: {
            crumb: "Variables",
            title: "Remote Variables",
            desc: "Store encrypted string variables, game memory offsets, dynamic URLs, or secret keys."
        },
        settings: {
            crumb: "Settings",
            title: "Panel Settings",
            desc: "Manage admin credentials and server preferences."
        },
        implementation: {
            crumb: "Implementation",
            title: "SDK Implementation & Quickstart",
            desc: "Complete step-by-step developer integration guides for C#, C++, Python, and Java with live auto-filled credentials."
        },
        sdk: {
            crumb: "Resources",
            title: "Integration Code Snippets",
            desc: "Pre-filled integration code in your preferred programming language."
        }
    };
    
    const meta = tabMeta[tabName] || tabMeta.apps;
    const breadcrumbEl = document.getElementById("breadcrumb-current-tab") || document.getElementById("breadcrumb-section");
    if (breadcrumbEl) {
        breadcrumbEl.innerText = meta.crumb;
    }

    const titleEl = document.getElementById("page-main-title");
    if (titleEl) {
        titleEl.innerText = meta.title;
    }

    const descEl = document.getElementById("page-main-desc");
    if (descEl) {
        descEl.innerHTML = meta.desc;
    }

    // Refresh tab content
    if (tabName === "apps") loadAppsTab();
    if (tabName === "keys") loadKeys();
    if (tabName === "users") loadUsers();
    if (tabName === "accounts") loadAccounts();
    if (tabName === "sessions") loadLogs();
    if (tabName === "variables") loadVariables();
    if (tabName === "files") loadFiles();
    if (tabName === "webhooks") loadWebhookTab();
    if (tabName === "implementation") syncImplementationTab();
    if (tabName === "sdk") updateSdkSnippet();
}

document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", (e) => {
        e.preventDefault();
        const tab = item.getAttribute("data-tab");
        if (tab) switchTab(tab);
    });
});

// Applications Data Loader
async function loadApps() {
    try {
        const res = await apiRequest("/api/admin/apps");
        if (res.success) {
            currentApps = res.apps || [];
            
            if (currentApps.length === 0) {
                activeAppId = "";
                localStorage.removeItem("sumx_active_app");
                syncActiveAppInfo();
                loadAppsTab();
                return;
            }

            if (!activeAppId || !currentApps.some(a => a.app_id === activeAppId)) {
                activeAppId = currentApps[0].app_id;
                localStorage.setItem("sumx_active_app", activeAppId);
            }

            syncActiveAppInfo();
            loadAppsTab();
        }
    } catch (e) {
        showToast("Failed to load applications", "error");
    }
}

let isSecretRevealed = false;
let isOwnerIdRevealed = false;

function toggleOwnerIdReveal() {
    isOwnerIdRevealed = !isOwnerIdRevealed;
    const ownerEl = document.getElementById("app-cred-id");
    const eyeIcon = document.getElementById("owner-eye-icon");
    if (!ownerEl) return;

    if (isOwnerIdRevealed) {
        ownerEl.classList.add("revealed");
        if (eyeIcon) eyeIcon.className = "fa-regular fa-eye-slash";
    } else {
        ownerEl.classList.remove("revealed");
        if (eyeIcon) eyeIcon.className = "fa-regular fa-eye";
    }
}

function toggleSecretReveal() {
    isSecretRevealed = !isSecretRevealed;
    const secretEl = document.getElementById("app-cred-secret");
    const eyeIcon = document.getElementById("secret-eye-icon");
    if (!secretEl) return;

    if (isSecretRevealed) {
        secretEl.classList.add("revealed");
        if (eyeIcon) eyeIcon.className = "fa-regular fa-eye-slash";
    } else {
        secretEl.classList.remove("revealed");
        if (eyeIcon) eyeIcon.className = "fa-regular fa-eye";
    }
}

function scrollSecretBy(delta) {
    const container = document.getElementById("secret-scroll-container");
    if (container) {
        container.scrollBy({ left: delta, behavior: "smooth" });
        setTimeout(updateSecretScrollThumb, 60);
    }
}

function updateSecretScrollThumb() {
    const container = document.getElementById("secret-scroll-container");
    const thumb = document.getElementById("secret-scroll-thumb");
    const track = document.getElementById("secret-scroll-track");
    if (!container || !thumb || !track) return;

    const maxScroll = container.scrollWidth - container.clientWidth;
    if (maxScroll <= 0) {
        thumb.style.left = "0%";
        return;
    }
    const ratio = container.scrollLeft / maxScroll;
    const thumbWidthPercent = (thumb.offsetWidth / track.offsetWidth) * 100 || 35;
    const maxThumbLeft = 100 - thumbWidthPercent;
    const currentLeft = Math.min(maxThumbLeft, Math.max(0, ratio * maxThumbLeft));
    thumb.style.left = `${currentLeft}%`;
}

(function () {
    let _sbInited = false;
    let isDragging = false;
    let startX = 0;
    let startScrollLeft = 0;
    let dragContainer = null;
    let dragTrack = null;
    let dragThumb = null;

    function onMouseMove(e) {
        if (!isDragging || !dragContainer || !dragTrack || !dragThumb) return;
        const deltaX = e.clientX - startX;
        const trackWidth = dragTrack.offsetWidth - dragThumb.offsetWidth;
        if (trackWidth <= 0) return;
        const maxScroll = dragContainer.scrollWidth - dragContainer.clientWidth;
        const scrollDelta = (deltaX / trackWidth) * maxScroll;
        dragContainer.scrollLeft = startScrollLeft + scrollDelta;
        updateSecretScrollThumb();
    }

    function onMouseUp() {
        if (isDragging && dragThumb) {
            isDragging = false;
            dragThumb.classList.remove("dragging");
            document.body.style.userSelect = "";
        }
    }

    window.initSecretScrollbarControls = function () {
        const container = document.getElementById("secret-scroll-container");
        const track = document.getElementById("secret-scroll-track");
        const thumb = document.getElementById("secret-scroll-thumb");
        if (!container || !track || !thumb) return;

        if (!_sbInited) {
            // Only attach the document-level listeners once
            document.addEventListener("mousemove", onMouseMove);
            document.addEventListener("mouseup", onMouseUp);
            _sbInited = true;
        }

        // Store references shared by drag state
        dragContainer = container;
        dragTrack = track;
        dragThumb = thumb;

        // Flag attached handlers (thumb/track/wheel/scroll) with a marker so we don't double-bind
        if (thumb.dataset.sbBound === "1" && track.dataset.sbBound === "1" && container.dataset.sbBound === "1") {
            return;
        }

        // Track click to jump
        track.addEventListener("click", (e) => {
            if (e.target === thumb) return;
            const rect = track.getBoundingClientRect();
            const clickX = e.clientX - rect.left;
            const clickRatio = Math.max(0, Math.min(1, clickX / rect.width));
            const maxScroll = container.scrollWidth - container.clientWidth;
            container.scrollTo({ left: clickRatio * maxScroll, behavior: "smooth" });
        });
        track.dataset.sbBound = "1";

        // Thumb Dragging (Danda drag)
        thumb.addEventListener("mousedown", (e) => {
            e.preventDefault();
            e.stopPropagation();
            isDragging = true;
            startX = e.clientX;
            startScrollLeft = container.scrollLeft;
            thumb.classList.add("dragging");
            document.body.style.userSelect = "none";
        });
        thumb.dataset.sbBound = "1";

        // Touch support for thumb on mobile
        thumb.addEventListener("touchstart", (e) => {
            const t = e.touches[0];
            if (!t) return;
            e.stopPropagation();
            isDragging = true;
            startX = t.clientX;
            startScrollLeft = container.scrollLeft;
            thumb.classList.add("dragging");
        }, { passive: true });
        document.addEventListener("touchmove", (e) => {
            if (!isDragging) return;
            const t = e.touches[0];
            if (!t) return;
            const deltaX = t.clientX - startX;
            const trackWidth = track.offsetWidth - thumb.offsetWidth;
            if (trackWidth <= 0) return;
            const maxScroll = container.scrollWidth - container.clientWidth;
            const scrollDelta = (deltaX / trackWidth) * maxScroll;
            container.scrollLeft = startScrollLeft + scrollDelta;
            updateSecretScrollThumb();
        }, { passive: true });
        document.addEventListener("touchend", onMouseUp);

        // Mouse wheel horizontal scroll
        container.addEventListener("wheel", (e) => {
            if (e.deltaY !== 0) {
                e.preventDefault();
                container.scrollLeft += e.deltaY;
                updateSecretScrollThumb();
            }
        }, { passive: false });

        container.addEventListener("scroll", updateSecretScrollThumb);
        container.dataset.sbBound = "1";

        updateSecretScrollThumb();
    };
})();

function syncActiveAppInfo() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId);
    if (activeApp) {
        const pickerNameEl = document.getElementById("current-picker-app-name");
        if (pickerNameEl) pickerNameEl.innerText = activeApp.name;
        
        activeAppSecret = activeApp.secret || "";
        
        const bApp = document.getElementById("breadcrumb-app-name");
        if (bApp) bApp.innerText = activeApp.name;

        const cName = document.getElementById("app-cred-name");
        if (cName) cName.innerText = activeApp.name;

        const cId = document.getElementById("app-cred-id");
        if (cId) cId.innerText = activeApp.app_id;

        const cSec = document.getElementById("app-cred-secret");
        if (cSec) cSec.innerText = activeApp.secret;

        const cVer = document.getElementById("app-cred-version");
        if (cVer) cVer.innerText = activeApp.version;

        const hStat = document.getElementById("header-app-status");
        if (hStat) hStat.innerText = activeApp.status === "ONLINE" ? "SUM X Online" : activeApp.status;

        renderActiveSnippet();
        syncImplementationTab();
        setTimeout(updateSecretScrollThumb, 50);
    } else {
        const pickerNameEl = document.getElementById("current-picker-app-name");
        if (pickerNameEl) pickerNameEl.innerText = "No Applications";
        
        activeAppSecret = "";
        activeAppId = "";
        
        const bApp = document.getElementById("breadcrumb-app-name");
        if (bApp) bApp.innerText = "None";

        const cName = document.getElementById("app-cred-name");
        if (cName) cName.innerText = "None";

        const cId = document.getElementById("app-cred-id");
        if (cId) cId.innerText = "N/A";

        const cSec = document.getElementById("app-cred-secret");
        if (cSec) cSec.innerText = "••••••••••••••••";

        const cVer = document.getElementById("app-cred-version");
        if (cVer) cVer.innerText = "1.0";
    }

    renderAppPickerDropdown();
}

// ==================== APP PICKER DROPDOWN HANDLER ====================
let isAppPickerOpen = false;

function toggleAppPickerDropdown(e) {
    if (e) e.stopPropagation();
    if (currentApps.length === 0) return;
    isAppPickerOpen = !isAppPickerOpen;
    renderAppPickerDropdown();
}

function closeAppPickerDropdown() {
    if (isAppPickerOpen) {
        isAppPickerOpen = false;
        renderAppPickerDropdown();
    }
}

function renderAppPickerDropdown() {
    const pickerBox = document.getElementById("sidebar-app-picker");
    const menu = document.getElementById("sidebar-app-dropdown-menu");
    const chevron = document.getElementById("app-picker-chevron");
    if (!pickerBox || !menu) return;

    if (isAppPickerOpen && currentApps.length > 0) {
        pickerBox.classList.add("open");
        if (chevron) chevron.className = "fa-solid fa-chevron-up";
        menu.classList.add("active");

        menu.innerHTML = currentApps.map(app => {
            const isActive = app.app_id === activeAppId;
            return `
                <div class="app-dropdown-item ${isActive ? 'active' : ''}" onclick="selectActiveApp('${escapeHtml(app.app_id)}', event)">
                    <span class="app-dropdown-name">${escapeHtml(app.name)}</span>
                    ${isActive ? '<span class="active-green-dot"></span>' : ''}
                </div>
            `;
        }).join("");
    } else {
        pickerBox.classList.remove("open");
        if (chevron) chevron.className = "fa-solid fa-chevron-down";
        menu.classList.remove("active");
        menu.innerHTML = "";
    }
}

function selectActiveApp(appId, e) {
    if (e) e.stopPropagation();
    if (appId === activeAppId) {
        closeAppPickerDropdown();
        return;
    }

    activeAppId = appId;
    localStorage.setItem("sumx_active_app", appId);
    syncActiveAppInfo();
    loadAppsTab();
    closeAppPickerDropdown();

    const selectedApp = currentApps.find(a => a.app_id === appId);
    if (selectedApp) {
        showToast(`Switched application to ${selectedApp.name}`);
    }
}

// Global click outside listener to close app picker dropdown
document.addEventListener("click", (e) => {
    const wrapper = document.getElementById("sidebar-app-picker-wrapper");
    if (wrapper && !wrapper.contains(e.target)) {
        closeAppPickerDropdown();
    }
});

// ==================== IMPLEMENTATION TAB HANDLERS ====================
function syncImplementationTab() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId) || {
        name: "PANEL",
        app_id: "32CUFGiBFU",
        version: "1.0",
        secret: activeAppSecret || "ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0"
    };

    const host = window.location.origin || "http://127.0.0.1:5000";
    const apiUrl = `${host}/api/v1`;

    // Update credential pills
    const nameEl = document.getElementById("impl-app-name");
    const idEl = document.getElementById("impl-app-id");
    const secEl = document.getElementById("impl-app-secret");
    const verEl = document.getElementById("impl-app-version");
    const urlEl = document.getElementById("impl-api-url");

    if (nameEl) nameEl.innerText = activeApp.name;
    if (idEl) idEl.innerText = activeApp.app_id;
    if (secEl) secEl.innerText = activeApp.secret ? "••••••••••••••••••••••••••••" : "N/A";
    if (verEl) verEl.innerText = activeApp.version;
    if (urlEl) urlEl.innerText = apiUrl;

    document.querySelectorAll(".impl-val-appid").forEach(el => el.innerText = activeApp.app_id);
}

window.switchImplLang = function(lang) {
    document.querySelectorAll(".impl-lang-btn").forEach(btn => btn.classList.remove("active"));
    const activeBtn = document.getElementById(`impl-btn-${lang}`);
    if (activeBtn) activeBtn.classList.add("active");

    document.querySelectorAll(".impl-lang-content").forEach(pane => pane.classList.remove("active"));
    const activePane = document.getElementById(`impl-content-${lang}`);
    if (activePane) activePane.classList.add("active");
};

window.copyImplAllConfig = function() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId) || {
        name: "PANEL",
        app_id: "32CUFGiBFU",
        version: "1.0",
        secret: activeAppSecret
    };
    const host = window.location.origin || "http://127.0.0.1:5000";
    const configStr = `// SUM X Credentials
Application Name: ${activeApp.name}
Application ID:   ${activeApp.app_id}
Application Secret: ${activeApp.secret || 'N/A'}
Application Version: ${activeApp.version}
API Base URL:        ${host}/api/v1`;

    copyText(configStr);
};

window.copyCodeElement = function(elementId) {
    const codeEl = document.getElementById(elementId);
    if (codeEl) {
        copyText(codeEl.innerText);
    }
};

// ==================== CODE SNIPPET TOGGLE & GENERATOR (13 LANGUAGES) ====================
function toggleCodeSnippetView() {
    const toggleEl = document.getElementById("code-snippet-toggle");
    const isChecked = toggleEl ? toggleEl.checked : false;
    const rawView = document.getElementById("credentials-raw-view");
    const snippetView = document.getElementById("credentials-snippet-view");

    if (isChecked) {
        if (rawView) rawView.style.display = "none";
        if (snippetView) snippetView.style.display = "flex";
        renderActiveSnippet();
    } else {
        if (rawView) rawView.style.display = "flex";
        if (snippetView) snippetView.style.display = "none";
    }
}

const multiLanguageSnippets = {
    csharp: (name, ownerid, ver, sec) => `<span class="kwd-red">public static</span> api SUM XApp = <span class="kwd-red">new</span> api(
    name: <span class="kwd-blue">"${name}"</span>,
    ownerid: <span class="kwd-blue">"${ownerid}"</span>,
    version: <span class="kwd-blue">"${ver}"</span>
    <span class="kwd-comment">//path: @"Your_Path_Here"</span>
);`,
    cpp: (name, ownerid, ver, sec) => `std::string name = <span class="kwd-orange">skCrypt</span>(<span class="kwd-blue">"${name}"</span>).decrypt();
std::string ownerid = <span class="kwd-orange">skCrypt</span>(<span class="kwd-blue">"${ownerid}"</span>).decrypt();
std::string version = <span class="kwd-orange">skCrypt</span>(<span class="kwd-blue">"${ver}"</span>).decrypt();
std::string url = <span class="kwd-orange">skCrypt</span>(<span class="kwd-blue">"http://127.0.0.1:5000/api/v1/"</span>).decrypt();
std::string path = <span class="kwd-orange">skCrypt</span>(<span class="kwd-blue">""</span>).decrypt();`,
    python: (name, ownerid, ver, sec) => `sumxauthapp = api(
    name = <span class="kwd-blue">"${name}"</span>,
    ownerid = <span class="kwd-blue">"${ownerid}"</span>,
    version = <span class="kwd-blue">"${ver}"</span>,
    hash_to_check = getchecksum()
)`,
    javascript: (name, ownerid, ver, sec) => `<span class="kwd-red">const</span> SUM XApp = <span class="kwd-red">new</span> SUM X({
    name: <span class="kwd-blue">"${name}"</span>,
    ownerid: <span class="kwd-blue">"${ownerid}"</span>,
    version: <span class="kwd-blue">"${ver}"</span>,
})`,
    typescript: (name, ownerid, ver, sec) => `<span class="kwd-red">const</span> SUM XApp = <span class="kwd-red">new</span> SUM X({
    name: <span class="kwd-blue">"${name}"</span>,
    ownerid: <span class="kwd-blue">"${ownerid}"</span>,
    version: <span class="kwd-blue">"${ver}"</span>,
});`,
    java: (name, ownerid, ver, sec) => `<span class="kwd-red">private static String</span> ownerid = <span class="kwd-blue">"${ownerid}"</span>,
<span class="kwd-red">private static String</span> appname = <span class="kwd-blue">"${name}"</span>,
<span class="kwd-red">private static String</span> version = <span class="kwd-blue">"${ver}"</span>`,
    vbnet: (name, ownerid, ver, sec) => `<span class="kwd-red">Private Shared</span> name <span class="kwd-red">As String</span> = <span class="kwd-blue">"${name}"</span>
<span class="kwd-red">Private Shared</span> ownerid <span class="kwd-red">As String</span> = <span class="kwd-blue">"${ownerid}"</span>
<span class="kwd-red">Private Shared</span> secret <span class="kwd-red">As String</span> = <span class="kwd-blue">"${sec || 'ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0'}"</span>
<span class="kwd-red">Private Shared</span> version <span class="kwd-red">As String</span> = <span class="kwd-blue">"${ver}"</span>`,
    rust: (name, ownerid, ver, sec) => `<span class="kwd-red">let mut</span> <span class="kwd-blue">sumxauthapp</span> = sumxauth::v1_2::sumxauthApi(
    <span class="kwd-blue">"${name}"</span>,
    <span class="kwd-blue">"${ownerid}"</span>,
    <span class="kwd-blue">"${sec || 'ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0'}"</span>,
    <span class="kwd-blue">"${ver}"</span>,
    <span class="kwd-blue">"http://127.0.0.1:5000/api/v1/"</span>,
);`,
    go: (name, ownerid, ver, sec) => `SUM XApp.Api(
    <span class="kwd-blue">"${name}"</span>,
    <span class="kwd-blue">"${ownerid}"</span>,
    <span class="kwd-blue">"${ver}"</span>,
    <span class="kwd-blue">""</span>,
)`,
    lua: (name, ownerid, ver, sec) => `<span class="kwd-red">local</span> name = <span class="kwd-blue">"${name}"</span>;
<span class="kwd-red">local</span> ownerid = <span class="kwd-blue">"${ownerid}"</span>;
<span class="kwd-red">local</span> version = <span class="kwd-blue">"${ver}"</span>;`,
    ruby: (name, ownerid, ver, sec) => `SUM X.new.Api(
    <span class="kwd-blue">"${name}"</span>,
    <span class="kwd-blue">"${ownerid}"</span>,
    <span class="kwd-blue">"${sec || 'ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0'}"</span>,
    <span class="kwd-blue">"${ver}"</span>
)`,
    perl: (name, ownerid, ver, sec) => `SUM X::Api(
    <span class="kwd-blue">"${name}"</span>,
    <span class="kwd-blue">"${ownerid}"</span>,
    <span class="kwd-blue">"${sec || 'ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0'}"</span>,
    <span class="kwd-blue">"${ver}"</span>
);`,
    php: (name, ownerid, ver, sec) => `$SUM XApp = <span class="kwd-red">new</span> SUM X(
    name: <span class="kwd-blue">"${name}"</span>,
    ownerid: <span class="kwd-blue">"${ownerid}"</span>,
    version: <span class="kwd-blue">"${ver}"</span>
);`
};

function renderActiveSnippet() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId) || { name: "PANEL", app_id: "32CUFGiBFU", version: "1.0", secret: activeAppSecret };
    const sec = activeApp.secret || "ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0";
    const langSelect = document.getElementById("snippet-lang-select");
    const lang = langSelect ? langSelect.value : "csharp";
    
    const generator = multiLanguageSnippets[lang] || multiLanguageSnippets.csharp;
    const htmlCode = generator(activeApp.name, activeApp.app_id, activeApp.version, sec);
    
    const codeBox = document.getElementById("inline-code-content");
    if (codeBox) codeBox.innerHTML = htmlCode;

    // Show View Tutorial button only for languages that have tutorials
    const tutorialBtn = document.getElementById("btn-snippet-tutorial");
    if (tutorialBtn) {
        if (["csharp", "cpp", "python"].includes(lang)) {
            tutorialBtn.style.display = "flex";
        } else {
            tutorialBtn.style.display = "none";
        }
    }
}

function copyInlineCode() {
    const codeBox = document.getElementById("inline-code-content");
    if (codeBox) {
        copyText(codeBox.innerText);
    }
}

async function refreshCurrentAppSecret() {
    if (!activeAppId) return;
    if (!confirm("Are you sure you want to generate a new secret key for this application?")) return;

    try {
        const res = await apiRequest(`/api/admin/apps/${activeAppId}/refresh-secret`, { method: "POST" });
        if (res.success) {
            showToast("Application secret refreshed!");
            await loadApps();
        }
    } catch (e) {
        showToast("Failed to refresh secret", "error");
    }
}

// ==================== TAB 1: MANAGE APPS ====================
async function loadAppsTab() {
    const tEl = document.getElementById("stat-total-apps");
    const aEl = document.getElementById("stat-active-apps");
    const pEl = document.getElementById("stat-paused-apps");
    const sEl = document.getElementById("stat-active-sessions");

    if (!activeAppId || currentApps.length === 0) {
        animateCounter(tEl, 0);
        animateCounter(aEl, 0);
        animateCounter(pEl, 0);
        animateCounter(sEl, 0);
        renderMyAppsList();
        return;
    }

    try {
        const statsRes = await apiRequest(`/api/admin/stats?app_id=${activeAppId}`);
        if (statsRes.success) {
            const stats = statsRes.stats;
            animateCounter(tEl, stats.total_apps);
            
            const activeCount = currentApps.filter(a => a.status === "ONLINE").length;
            const pausedCount = currentApps.filter(a => a.status !== "ONLINE").length;
            animateCounter(aEl, activeCount);
            animateCounter(pEl, pausedCount);
            animateCounter(sEl, stats.total_sessions);
        }

        renderMyAppsList();
    } catch (e) {
        console.error(e);
        renderMyAppsList();
    }
}

function renderMyAppsList() {
    const container = document.getElementById("apps-container-list");
    if (!container) return;

    const plan = getEffectivePlan();
    const isManager = plan === "manager";

    if (!currentApps || currentApps.length === 0) {
        container.innerHTML = `
            <div style="padding: 45px 20px; text-align: center; background: rgba(0,0,0,0.18); border-radius: 12px; border: 1px dashed rgba(255,255,255,0.08); margin-top: 10px;">
                <i class="fa-solid fa-layer-group" style="font-size: 36px; color: #475569; margin-bottom: 14px; display: block;"></i>
                <p style="color: #cbd5e1; font-size: 14px; font-weight: 600; margin: 0 0 6px 0;">No Applications Found</p>
                <p style="color: #64748b; font-size: 12.5px; margin: 0;">Click <strong>'+ Create Application'</strong> above to create your first application!</p>
            </div>
        `;
        return;
    }

    container.innerHTML = currentApps.map(app => {
        const isSelected = app.app_id === activeAppId;
        return `
            <div class="app-row-card">
                <div class="app-row-top">
                    <h4>${escapeHtml(app.name)}</h4>
                    <span class="${app.status === 'ONLINE' ? 'badge-active' : 'badge-paused'}">${app.status === 'ONLINE' ? 'ACTIVE' : app.status}</span>
                </div>

                <div class="app-row-metrics">
                    <div class="metric-col">
                        <span class="metric-label">App Version</span>
                        <span class="metric-val">${escapeHtml(app.version)}</span>
                    </div>
                    <div class="metric-col">
                        <span class="metric-label">Users</span>
                        <span class="metric-val" id="app-user-cnt-${app.app_id}">Active</span>
                    </div>
                    <div class="metric-col">
                        <span class="metric-label">Application Standing</span>
                        <span class="metric-val good">Good</span>
                    </div>
                </div>

                <div class="app-row-buttons">
                    ${isSelected ? 
                        `<button class="btn btn-green-solid btn-sm"><i class="fa-regular fa-file"></i> Selected</button>` : 
                        `<button class="btn btn-secondary btn-sm" onclick="selectApp('${app.app_id}')">Select</button>`
                    }
                    ${!isManager ? `
                        <button class="btn btn-purple btn-sm" onclick="openRenameModal('${app.app_id}', '${escapeHtml(app.name)}')"><i class="fa-solid fa-pen"></i> Rename</button>
                        <button class="btn btn-cyan-solid btn-sm" onclick="openDescModal('${app.app_id}')"><i class="fa-solid fa-pen"></i> Edit Description</button>
                        <button class="btn btn-orange btn-sm" onclick="openPauseModal('${app.app_id}', '${app.status === 'ONLINE' ? 'PAUSED' : 'ONLINE'}')">
                            <i class="fa-solid ${app.status === 'ONLINE' ? 'fa-pause' : 'fa-play'}"></i> ${app.status === 'ONLINE' ? 'Pause' : 'Resume'}
                        </button>
                        <button class="btn btn-danger btn-sm" onclick="openDeleteModal('${app.app_id}', '${escapeHtml(app.name)}')"><i class="fa-solid fa-trash"></i> Delete</button>
                    ` : ''}
                </div>
            </div>
        `;
    }).join("");
}

function selectApp(appId) {
    activeAppId = appId;
    localStorage.setItem("sumx_active_app", activeAppId);
    syncActiveAppInfo();
    loadAppsTab();
    loadKeys();
    loadUsers();
    showToast("Switched application successfully");
}

function openRenameModal(appId, currentName) {
    const idInput = document.getElementById("rename-app-id");
    const nameInput = document.getElementById("rename-app-name-input");
    if (idInput) idInput.value = appId;
    if (nameInput) nameInput.value = "";
    openModal("rename-app-modal");
}

const renameForm = document.getElementById("rename-app-form");
if (renameForm) {
    renameForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const appId = document.getElementById("rename-app-id").value;
        const name = document.getElementById("rename-app-name-input").value.trim();

        try {
            const res = await apiRequest(`/api/admin/apps/${appId}`, {
                method: "PUT",
                body: { name }
            });
            if (res.success) {
                showToast("Application renamed successfully!");
                closeModal("rename-app-modal");
                await loadApps();
            }
        } catch (e) {
            showToast("Failed to rename app", "error");
        }
    });
}

function openDescModal(appId) {
    const app = currentApps.find(a => a.app_id === appId);
    const idInput = document.getElementById("desc-app-id");
    const descInput = document.getElementById("desc-app-description-input");
    
    if (idInput) idInput.value = appId;
    if (descInput) descInput.value = (app && app.description) ? app.description : "";
    openModal("desc-app-modal");
}

const descForm = document.getElementById("desc-app-form");
if (descForm) {
    descForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const appId = document.getElementById("desc-app-id").value;
        const descInput = document.getElementById("desc-app-description-input");
        const description = descInput ? descInput.value.trim() : "";

        try {
            const res = await apiRequest(`/api/admin/apps/${appId}`, {
                method: "PUT",
                body: { description }
            });
            if (res.success) {
                showToast("Application description updated!");
                closeModal("desc-app-modal");
                await loadApps();
            }
        } catch (e) {
            showToast("Failed to update description", "error");
        }
    });
}

function openPauseModal(appId, targetStatus) {
    const idInput = document.getElementById("pause-app-id");
    const statusInput = document.getElementById("pause-app-target-status");
    const titleEl = document.getElementById("pause-modal-title");
    const descEl = document.getElementById("pause-modal-desc");
    const btnEl = document.getElementById("pause-modal-btn");

    if (idInput) idInput.value = appId;
    if (statusInput) statusInput.value = targetStatus;

    if (targetStatus === "PAUSED") {
        if (titleEl) titleEl.innerText = "Pause Application";
        if (descEl) descEl.innerText = "Are you sure you want to pause this application? This will temporarily disable access for all users.";
        if (btnEl) btnEl.innerText = "Pause";
    } else {
        if (titleEl) titleEl.innerText = "Resume Application";
        if (descEl) descEl.innerText = "Are you sure you want to resume this application? This will re-enable access for all users.";
        if (btnEl) btnEl.innerText = "Resume";
    }

    openModal("pause-app-modal");
}

const pauseForm = document.getElementById("pause-app-form");
if (pauseForm) {
    pauseForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const appId = document.getElementById("pause-app-id").value;
        const newStatus = document.getElementById("pause-app-target-status").value;

        try {
            const res = await apiRequest(`/api/admin/apps/${appId}`, {
                method: "PUT",
                body: { status: newStatus }
            });
            if (res.success) {
                showToast(`App status changed to ${newStatus}`);
                closeModal("pause-app-modal");
                await loadApps();
            }
        } catch (e) {
            showToast("Error updating app status", "error");
        }
    });
}

function openDeleteModal(appId, appName) {
    const idInput = document.getElementById("delete-app-id");
    const expNameInput = document.getElementById("delete-app-expected-name");
    const targetNameEl = document.getElementById("delete-app-target-name");
    const confirmInput = document.getElementById("delete-app-confirm-input");

    if (idInput) idInput.value = appId;
    if (expNameInput) expNameInput.value = appName;
    if (targetNameEl) targetNameEl.innerText = appName;
    if (confirmInput) confirmInput.value = "";

    openModal("delete-app-modal");
}

const deleteForm = document.getElementById("delete-app-form");
if (deleteForm) {
    deleteForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const appId = document.getElementById("delete-app-id").value;
        const expectedName = document.getElementById("delete-app-expected-name").value.trim();
        const enteredName = document.getElementById("delete-app-confirm-input").value.trim();

        if (enteredName !== expectedName) {
            showToast(`Please type '${expectedName}' correctly to confirm.`, "error");
            return;
        }

        try {
            const res = await apiRequest(`/api/admin/apps/${appId}`, { method: "DELETE" });
            if (res.success) {
                showToast("Application deleted successfully.");
                closeModal("delete-app-modal");
                await loadApps();
            }
        } catch (e) {
            showToast("Failed to delete app", "error");
        }
    });
}

async function toggleAppStatus(appId, newStatus) {
    openPauseModal(appId, newStatus);
}

async function deleteApp(appId) {
    const app = currentApps.find(a => a.app_id === appId);
    openDeleteModal(appId, app ? app.name : appId);
}

const createAppForm = document.getElementById("create-app-form");
if (createAppForm) {
    createAppForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const plan = getEffectivePlan();
        if (plan === "manager") {
            showToast("Manager accounts cannot create new applications.", "error");
            return;
        }
        const name = document.getElementById("app-name-input").value.trim();
        const descEl = document.getElementById("app-desc-input");
        const description = descEl ? descEl.value.trim() : "";

        if (!name) {
            showToast("Application name is required", "error");
            return;
        }

        try {
            const res = await apiRequest("/api/admin/apps", {
                method: "POST",
                body: { name, description }
            });
            if (res.success) {
                showToast("Application created successfully!");
                closeModal("create-app-modal");
                createAppForm.reset();
                await loadApps();
            } else {
                showToast(res.message || "Failed to create app", "error");
            }
        } catch (e) {
            showToast("Error: " + e.message, "error");
        }
    });
}

function filterMyApps() {
    const searchInput = document.getElementById("my-apps-search-input");
    const search = searchInput ? searchInput.value.toLowerCase().trim() : "";
    const filterSelect = document.getElementById("my-apps-filter-select");
    const statusFilter = filterSelect ? filterSelect.value : "";

    const cards = document.querySelectorAll(".app-row-card");
    cards.forEach(card => {
        const nameEl = card.querySelector("h4");
        const name = nameEl ? nameEl.innerText.toLowerCase() : "";
        const badgeEl = card.querySelector(".badge-active, .badge-paused");
        const badgeText = badgeEl ? badgeEl.innerText.toUpperCase() : "";

        const matchesSearch = !search || name.includes(search);
        let matchesStatus = true;
        if (statusFilter === "ONLINE") {
            matchesStatus = badgeText.includes("ACTIVE") || badgeText.includes("ONLINE");
        } else if (statusFilter === "PAUSED") {
            matchesStatus = badgeText.includes("PAUSE");
        } else if (statusFilter === "BANNED") {
            matchesStatus = badgeText.includes("BAN");
        }

        card.style.display = (matchesSearch && matchesStatus) ? "block" : "none";
    });
}

// ==================== TAB 2: LICENSES ====================
async function loadKeys() {
    if (!activeAppId) return;
    try {
        const res = await apiRequest(`/api/admin/keys?app_id=${activeAppId}`);
        if (res.success) {
            currentKeys = res.keys || [];
            renderKeysTable(currentKeys);
        }
    } catch (e) {
        showToast("Error loading license keys", "error");
    }
}

function renderKeysTable(keys) {
    const tbody = document.getElementById("licenses-table-body");
    const emptyState = document.getElementById("licenses-empty-state");
    const tableContainer = document.getElementById("licenses-table-container");
    if (!tbody) return;

    if (keys.length === 0) {
        if (tableContainer) tableContainer.style.display = "none";
        if (emptyState) emptyState.style.display = "flex";
        return;
    }

    if (tableContainer) tableContainer.style.display = "block";
    if (emptyState) emptyState.style.display = "none";

    tbody.innerHTML = keys.map(k => `
        <tr>
            <td><input type="checkbox" class="license-row-checkbox" value="${k.id}"></td>
            <td>
                <code>${escapeHtml(k.key_code)}</code>
                <button class="btn-copy-icon" onclick="copyText('${escapeHtml(k.key_code)}')"><i class="fa-regular fa-copy"></i></button>
            </td>
            <td><span class="badge badge-blue">Level ${k.level}</span></td>
            <td>${k.duration_days === -1 ? '<span class="badge badge-green">Lifetime</span>' : k.duration_days + ' Days'}</td>
            <td><span class="badge ${k.status === 'UNUSED' ? 'badge-green' : (k.status === 'USED' ? 'badge-blue' : 'badge-red')}">${k.status}</span></td>
            <td>${k.used_by ? '<code>' + escapeHtml(k.used_by) + '</code>' : '<span class="text-dim">—</span>'}</td>
            <td>${escapeHtml(k.formatted_created || '—')}</td>
            <td>${escapeHtml(k.notes || '—')}</td>
            <td>
                <div style="position: relative; display: inline-block;">
                    <button class="btn btn-secondary btn-sm row-actions-btn" onclick="toggleLicenseActionsMenu(event, ${k.id})" title="Actions" style="padding: 6px 10px;">
                        <i class="fa-solid fa-ellipsis-vertical"></i>
                    </button>
                    <div class="row-actions-menu" id="license-actions-${k.id}" style="display: none; position: absolute; right: 0; bottom: 100%; margin-bottom: 4px; background: #0d0d0d; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; min-width: 140px; box-shadow: 0 8px 24px rgba(0,0,0,0.6); z-index: 1000; overflow: hidden;">
                        <div class="row-action-item" onclick="openEditLicenseModal(${k.id}); closeAllLicenseMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(59,130,246,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-pen" style="width: 14px; color: #60a5fa;"></i>
                            <span>Edit</span>
                        </div>
                        <div class="row-action-item" onclick="toggleKeyStatus(${k.id}, '${k.status === 'BANNED' ? 'UNUSED' : 'BANNED'}'); closeAllLicenseMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(239,68,68,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${k.status === 'BANNED' ? 'fa-unlock' : 'fa-ban'}" style="width: 14px; color: #f87171;"></i>
                            <span>${k.status === 'BANNED' ? 'Unban' : 'Ban'}</span>
                        </div>
                        <div class="row-action-item" onclick="toggleKeyStatus(${k.id}, '${k.status === 'PAUSED' ? 'UNUSED' : 'PAUSED'}'); closeAllLicenseMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(245,158,11,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${k.status === 'PAUSED' ? 'fa-play' : 'fa-pause'}" style="width: 14px; color: #fbbf24;"></i>
                            <span>${k.status === 'PAUSED' ? 'Resume' : 'Pause'}</span>
                        </div>
                        <div class="row-action-item" onclick="copyText('${escapeHtml(k.key_code)}'); closeAllLicenseMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(168,85,247,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-copy" style="width: 14px; color: #c084fc;"></i>
                            <span>Copy Key</span>
                        </div>
                        <div class="row-action-item" onclick="deleteKey(${k.id}); closeAllLicenseMenus();" style="padding: 10px 14px; font-size: 13px; color: #f87171; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s;" onmouseover="this.style.background='rgba(220,31,38,0.2)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-trash" style="width: 14px; color: #dc1f26;"></i>
                            <span>Delete</span>
                        </div>
                    </div>
                </div>
            </td>
        </tr>
    `).join("");
}

function filterLicenses() {
    const searchInput = document.getElementById("licenses-search-input");
    const search = searchInput ? searchInput.value.toLowerCase().trim() : "";
    const filtered = currentKeys.filter(k => {
        return !search || k.key_code.toLowerCase().includes(search) || (k.used_by && k.used_by.toLowerCase().includes(search)) || (k.notes && k.notes.toLowerCase().includes(search));
    });
    renderKeysTable(filtered);
}

window.toggleLicenseFilterBar = function() {
    const bar = document.getElementById("licenses-filter-bar");
    const btn = document.getElementById("btn-toggle-lic-filter");
    if (bar) {
        const isHidden = bar.style.display === "none";
        bar.style.display = isHidden ? "block" : "none";
        if (btn) {
            btn.style.background = isHidden ? "rgba(59, 130, 246, 0.25)" : "";
            btn.style.borderColor = isHidden ? "#3b82f6" : "";
        }
    }
};

window.applyLicenseFilters = function() {
    if (!currentKeys) return;
    const sortBy = document.getElementById("lic-filter-sort-by") ? document.getElementById("lic-filter-sort-by").value : "created_at";
    const order = document.getElementById("lic-filter-order") ? document.getElementById("lic-filter-order").value : "desc";
    const status = document.getElementById("lic-filter-status") ? document.getElementById("lic-filter-status").value : "";
    const sub = document.getElementById("lic-filter-sub") ? document.getElementById("lic-filter-sub").value : "";
    const perPage = parseInt(document.getElementById("lic-filter-per-page") ? document.getElementById("lic-filter-per-page").value : 12);

    let filtered = [...currentKeys];

    if (status) {
        filtered = filtered.filter(k => (k.status || "").toUpperCase() === status.toUpperCase());
    }
    if (sub) {
        filtered = filtered.filter(k => String(k.level) === String(sub));
    }

    filtered.sort((a, b) => {
        let valA = a[sortBy];
        let valB = b[sortBy];
        if (typeof valA === "string") valA = valA.toLowerCase();
        if (typeof valB === "string") valB = valB.toLowerCase();
        if (valA < valB) return order === "asc" ? -1 : 1;
        if (valA > valB) return order === "asc" ? 1 : -1;
        return 0;
    });

    renderKeysTable(filtered.slice(0, perPage));
};

function toggleSelectAllLicenses(checked) {
    document.querySelectorAll(".license-row-checkbox").forEach(cb => cb.checked = checked);
}

async function bulkDeleteUnusedKeys() {
    if (!confirm("Delete all UNUSED keys for this application?")) return;
    try {
        const res = await apiRequest("/api/admin/keys/bulk-delete", {
            method: "POST",
            body: { app_id: activeAppId, status: "UNUSED" }
        });
        if (res.success) {
            showToast("Unused keys cleared.");
            loadKeys();
        }
    } catch (e) {
        showToast("Failed to delete keys", "error");
    }
}

// CREATE LICENSE FORM (Exact Match to Image 2)
const createLicenseForm = document.getElementById("create-license-form") || document.getElementById("generate-keys-form");
if (createLicenseForm) {
    createLicenseForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!activeAppId) {
            showToast("Please select an active app first", "error");
            return;
        }
        const count = parseInt(document.getElementById("lic-amount-input") ? document.getElementById("lic-amount-input").value : (document.getElementById("gen-count") ? document.getElementById("gen-count").value : 1));
        const mask = document.getElementById("lic-mask-input") ? document.getElementById("lic-mask-input").value.trim() : (document.getElementById("gen-prefix") ? document.getElementById("gen-prefix").value.trim() : "");
        const lowercase = document.getElementById("lic-lowercase-check") ? document.getElementById("lic-lowercase-check").checked : false;
        const uppercase = document.getElementById("lic-uppercase-check") ? document.getElementById("lic-uppercase-check").checked : true;
        const level = parseInt(document.getElementById("lic-level-input") ? document.getElementById("lic-level-input").value : (document.getElementById("gen-level") ? document.getElementById("gen-level").value : 1));
        const notes = document.getElementById("lic-note-input") ? document.getElementById("lic-note-input").value.trim() : (document.getElementById("gen-notes") ? document.getElementById("gen-notes").value.trim() : "");
        const unit = document.getElementById("lic-expiry-unit") ? document.getElementById("lic-expiry-unit").value : "days";
        const duration = parseFloat(document.getElementById("lic-duration-input") ? document.getElementById("lic-duration-input").value : (document.getElementById("gen-duration") ? document.getElementById("gen-duration").value : 30));

        try {
            const res = await apiRequest("/api/admin/keys/generate", {
                method: "POST",
                body: { app_id: activeAppId, mask, count, lowercase, uppercase, level, notes, unit, duration }
            });
            if (res.success) {
                closeModal("create-license-modal");
                closeModal("generate-keys-modal");
                const textarea = document.getElementById("generated-keys-textarea");
                if (textarea) textarea.value = res.keys.join("\n");
                openModal("keys-result-modal");
                showToast(`Generated ${res.keys.length} keys!`);
                loadKeys();
            } else {
                showToast(res.message || "Failed to generate keys", "error");
            }
        } catch (e) {
            showToast("Failed to generate keys: " + e.message, "error");
        }
    });
}

async function toggleKeyStatus(keyId, newStatus) {
    try {
        const res = await apiRequest(`/api/admin/keys/${keyId}/status`, {
            method: "PUT",
            body: { status: newStatus }
        });
        if (res.success) {
            showToast(`Key status changed to ${newStatus}`);
            loadKeys();
        }
    } catch (e) {
        showToast("Failed to update key", "error");
    }
}

async function deleteKey(keyId) {
    if (!confirm("Are you sure you want to delete this key?")) return;
    try {
        const res = await apiRequest(`/api/admin/keys/${keyId}`, { method: "DELETE" });
        if (res.success) {
            showToast("Key deleted.");
            loadKeys();
        }
    } catch (e) {
        showToast("Failed to delete key", "error");
    }
}

function exportKeysModal() {
    if (currentKeys.length === 0) {
        showToast("No keys to export", "error");
        return;
    }
    const unusedKeys = currentKeys.filter(k => k.status === "UNUSED").map(k => k.key_code);
    const textarea = document.getElementById("generated-keys-textarea");
    if (textarea) textarea.value = unusedKeys.join("\n");
    openModal("keys-result-modal");
}

function copyGeneratedKeys() {
    const textarea = document.getElementById("generated-keys-textarea");
    if (textarea) copyText(textarea.value);
}

function downloadKeysTxt() {
    const textarea = document.getElementById("generated-keys-textarea");
    if (!textarea) return;
    const text = textarea.value;
    const blob = new Blob([text], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sumxauth_keys_${activeAppId}.txt`;
    a.click();
    URL.revokeObjectURL(url);
}

// ==================== TAB 3: USERS ====================
async function loadUsers() {
    if (!activeAppId) return;
    try {
        const res = await apiRequest(`/api/admin/users?app_id=${activeAppId}`);
        if (res.success) {
            currentUsers = res.users || [];
            populateUserModalDropdowns(currentUsers);
            applyUserFilters();
        }
    } catch (e) {
        showToast("Error loading users", "error");
    }
}

function populateUserModalDropdowns(users) {
    const extendSelect = document.getElementById("extend-user-select");
    const subtractSelect = document.getElementById("subtract-user-select");
    const expInput = document.getElementById("manual-user-expiration");

    const defaultOptions = `<option value="all" selected>All users</option>` + 
        users.map(u => `<option value="${u.id}">${escapeHtml(u.username)}</option>`).join("");

    if (extendSelect) extendSelect.innerHTML = defaultOptions;
    if (subtractSelect) subtractSelect.innerHTML = defaultOptions;

    // Set default expiration date to 30 days ahead
    if (expInput && !expInput.value) {
        const future = new Date();
        future.setDate(future.getDate() + 30);
        const iso = future.toISOString().slice(0, 16);
        expInput.value = iso;
    }
}

window.toggleUserFilterBar = function() {
    const bar = document.getElementById("users-filter-bar");
    const btn = document.getElementById("btn-toggle-user-filter");
    if (!bar) return;

    if (bar.style.display === "none" || !bar.style.display) {
        bar.style.display = "block";
        if (btn) {
            btn.style.background = "#2563eb";
            btn.style.borderColor = "#3b82f6";
            const icon = btn.querySelector("i");
            if (icon) icon.style.color = "#ffffff";
        }
    } else {
        bar.style.display = "none";
        if (btn) {
            btn.style.background = "";
            btn.style.borderColor = "";
            const icon = btn.querySelector("i");
            if (icon) icon.style.color = "#3b82f6";
        }
    }
};

window.applyUserFilters = function() {
    const searchInput = document.getElementById("users-search-input");
    const search = searchInput ? searchInput.value.toLowerCase().trim() : "";
    const sortBy = document.getElementById("user-filter-sort-by") ? document.getElementById("user-filter-sort-by").value : "created_at";
    const order = document.getElementById("user-filter-order") ? document.getElementById("user-filter-order").value : "desc";
    const statusFilter = document.getElementById("user-filter-status") ? document.getElementById("user-filter-status").value : "";
    const subFilter = document.getElementById("user-filter-sub") ? document.getElementById("user-filter-sub").value : "";
    const perPage = parseInt(document.getElementById("user-filter-per-page") ? document.getElementById("user-filter-per-page").value : "12") || 12;

    let filtered = currentUsers.filter(u => {
        const matchesSearch = !search || u.username.toLowerCase().includes(search) || (u.hwid && u.hwid.toLowerCase().includes(search)) || (u.ip_address && u.ip_address.includes(search));
        const matchesStatus = !statusFilter || u.status === statusFilter;
        const matchesSub = !subFilter || String(u.level) === String(subFilter);
        return matchesSearch && matchesStatus && matchesSub;
    });

    filtered.sort((a, b) => {
        let valA = a[sortBy];
        let valB = b[sortBy];
        if (typeof valA === "string") valA = valA.toLowerCase();
        if (typeof valB === "string") valB = valB.toLowerCase();
        if (valA < valB) return order === "asc" ? -1 : 1;
        if (valA > valB) return order === "asc" ? 1 : -1;
        return 0;
    });

    renderUsersTable(filtered.slice(0, perPage));
};

function filterUsers() {
    applyUserFilters();
}

function renderUsersTable(users) {
    const tbody = document.getElementById("users-table-body");
    const emptyState = document.getElementById("users-empty-state");
    const tableContainer = document.getElementById("users-table-container");
    if (!tbody) return;

    if (!users || users.length === 0) {
        if (tableContainer) tableContainer.style.display = "none";
        if (emptyState) emptyState.style.display = "flex";
        return;
    }

    if (tableContainer) tableContainer.style.display = "block";
    if (emptyState) emptyState.style.display = "none";

    tbody.innerHTML = users.map(u => {
        let hwidHtml = '<span class="badge" style="background: rgba(34, 197, 94, 0.15); color: #4ade80; border: 1px solid rgba(34, 197, 94, 0.3); font-size: 11px; padding: 4px 8px;"><i class="fa-solid fa-lock-open"></i> Unlocked</span>';
        if (u.hwid && u.hwid.trim() !== '') {
            hwidHtml = `<code style="font-size: 11px; font-family: monospace; background: rgba(59,130,246,0.12); color: #93c5fd; padding: 3px 7px; border-radius: 4px; border: 1px solid rgba(59,130,246,0.25); word-break: break-all;" title="${escapeHtml(u.hwid)}">${escapeHtml(u.hwid.length > 22 ? u.hwid.substring(0, 20) + '...' : u.hwid)}</code>`;
        }

        let ipHtml = '<span class="text-dim">—</span>';
        if (u.ip_address) {
            ipHtml = `<code style="font-size: 11px;">${escapeHtml(u.ip_address)}</code>`;
        }

        let userHtml = `<span style="display: inline-flex; align-items: center; gap: 6px;">
            <i class="fa-solid fa-user" style="color: #60a5fa; font-size: 12px;"></i>
            <strong style="font-size: 13px; color: #f8fafc; font-weight: 600;">${escapeHtml(u.username)}</strong>
        </span>`;

        return `
        <tr>
            <td style="text-align: center;">
                <input type="checkbox" class="user-row-cb" data-id="${u.id}" style="accent-color: #3b82f6; cursor: pointer; width: 14px; height: 14px;">
            </td>
            <td>${userHtml}</td>
            <td><span class="badge badge-blue">Level ${u.level}</span></td>
            <td>${hwidHtml}</td>
            <td>${u.expiry_timestamp === -1 ? '<span class="badge badge-green">Lifetime</span>' : escapeHtml(u.expiry_formatted || '—')}</td>
            <td>${ipHtml}</td>
            <td><span class="badge ${u.status === 'ACTIVE' ? 'badge-green' : 'badge-red'}">${u.status}</span></td>
            <td>${escapeHtml(u.last_login_formatted || '—')}</td>
            <td>
                <div style="position: relative; display: inline-block;">
                    <button class="btn btn-secondary btn-sm row-actions-btn" onclick="toggleRowActionsMenu(event, ${u.id})" title="Actions" style="padding: 6px 10px;">
                        <i class="fa-solid fa-ellipsis-vertical"></i>
                    </button>
                    <div class="row-actions-menu" id="row-actions-${u.id}" style="display: none; position: fixed; background: #0d0d0d; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; min-width: 140px; box-shadow: 0 8px 24px rgba(0,0,0,0.6); z-index: 9999; overflow: hidden;">
                        <div class="row-action-item" onclick="openEditUserModal(${u.id}); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(59,130,246,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-pen" style="width: 14px; color: #60a5fa;"></i>
                            <span>Edit</span>
                        </div>
                        <div class="row-action-item" onclick="toggleUserStatus(${u.id}, '${u.status === 'BANNED' ? 'ACTIVE' : 'BANNED'}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(239,68,68,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${u.status === 'BANNED' ? 'fa-unlock' : 'fa-ban'}" style="width: 14px; color: #f87171;"></i>
                            <span>${u.status === 'BANNED' ? 'Unban' : 'Ban'}</span>
                        </div>
                        <div class="row-action-item" onclick="toggleUserStatus(${u.id}, '${u.status === 'PAUSED' ? 'ACTIVE' : 'PAUSED'}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(245,158,11,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${u.status === 'PAUSED' ? 'fa-play' : 'fa-pause'}" style="width: 14px; color: #fbbf24;"></i>
                            <span>${u.status === 'PAUSED' ? 'Resume' : 'Pause'}</span>
                        </div>
                        <div class="row-action-item" onclick="resetUserHwid(${u.id}, '${escapeHtml(u.username)}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(168,85,247,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-rotate" style="width: 14px; color: #c084fc;"></i>
                            <span>Reset HWID</span>
                        </div>
                        <div class="row-action-item" onclick="deleteUser(${u.id}); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #f87171; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s;" onmouseover="this.style.background='rgba(220,31,38,0.2)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-trash" style="width: 14px; color: #dc1f26;"></i>
                            <span>Delete</span>
                        </div>
                    </div>
                </div>
            </td>
        </tr>
    `;
    }).join("");
}

window.resetUserHwid = async function(userId, username) {
    if (!confirm(`Are you sure you want to reset HWID for user '${username || userId}'?`)) return;
    try {
        const res = await apiRequest(`/api/admin/users/${userId}/reset-hwid`, {
            method: "POST"
        });
        if (res.success) {
            showToast(`HWID for user '${username || userId}' reset successfully!`, "success");
            loadUsers();
        } else {
            showToast(res.message || "Failed to reset HWID", "error");
        }
    } catch (e) {
        showToast("Error resetting HWID: " + e.message, "error");
    }
};
window.resetHwid = window.resetUserHwid;

// Row Actions Menu Toggle
window.toggleRowActionsMenu = function(event, userId) {
    console.log('🔵 toggleRowActionsMenu called for userId:', userId);
    event.stopPropagation();
    event.preventDefault();
    
    const menu = document.getElementById(`row-actions-${userId}`);
    console.log('🔵 Menu element:', menu);
    
    if (!menu) {
        console.error('❌ Menu not found for user:', userId);
        return;
    }
    
    const allMenus = document.querySelectorAll('.row-actions-menu');
    console.log('🔵 Total menus found:', allMenus.length);
    
    // Close all other menus
    allMenus.forEach(m => {
        if (m !== menu) {
            m.style.display = 'none';
        }
    });
    
    // Toggle current menu
    const isVisible = menu.style.display === 'block';
    console.log('🔵 Menu currently visible:', isVisible);
    
    if (isVisible) {
        menu.style.display = 'none';
        console.log('🔵 Menu closed');
    } else {
        // CRITICAL FIX: Move menu to body to escape table overflow clipping
        if (menu.parentElement && menu.parentElement.tagName !== 'BODY') {
            document.body.appendChild(menu);
            console.log('🔧 Moved menu to body to escape overflow clipping');
        }
        
        // Get button position
        const button = event.currentTarget;
        const rect = button.getBoundingClientRect();
        console.log('🔵 Button position:', rect);
        
        // Show menu first to get its height
        menu.style.display = 'block';
        menu.style.visibility = 'hidden'; // Hidden but rendered to get dimensions
        
        const menuHeight = menu.offsetHeight;
        const menuWidth = 140; // Fixed width from CSS
        
        // Calculate if there's space below the button
        const spaceBelow = window.innerHeight - rect.bottom;
        const spaceAbove = rect.top;
        
        // Position menu - prefer BELOW button, but go ABOVE if not enough space
        menu.style.position = 'fixed';
        menu.style.left = (rect.right - menuWidth) + 'px'; // Right-align with button
        menu.style.right = 'auto';
        menu.style.zIndex = '999999';
        
        if (spaceBelow >= menuHeight + 8) {
            // Enough space below - show below button
            menu.style.top = (rect.bottom + 2) + 'px'; // Just 2px gap
            menu.style.bottom = 'auto';
            console.log('✅ Menu positioned BELOW button');
        } else {
            // Not enough space below - show above button
            menu.style.bottom = (window.innerHeight - rect.top + 2) + 'px'; // Just 2px gap
            menu.style.top = 'auto';
            console.log('✅ Menu positioned ABOVE button');
        }
        
        menu.style.visibility = 'visible'; // Now show it
        
        console.log('✅ Menu opened at:', {
            left: menu.style.left,
            top: menu.style.top,
            bottom: menu.style.bottom,
            display: menu.style.display,
            zIndex: menu.style.zIndex
        });
    }
};

window.closeAllRowMenus = function() {
    document.querySelectorAll('.row-actions-menu').forEach(m => m.style.display = 'none');
};

// Close menus when clicking outside
document.addEventListener('click', function(e) {
    if (!e.target.closest('.row-actions-btn') && !e.target.closest('.row-actions-menu')) {
        closeAllRowMenus();
        closeAllLicenseMenus();
    }
});

// License Actions Menu Toggle
window.toggleLicenseActionsMenu = function(event, licenseId) {
    event.stopPropagation();
    
    const menu = document.getElementById(`license-actions-${licenseId}`);
    if (!menu) {
        console.error('Menu not found for license:', licenseId);
        return;
    }
    
    const allMenus = document.querySelectorAll('.row-actions-menu');
    
    // Close all other menus
    allMenus.forEach(m => {
        if (m !== menu) {
            m.style.display = 'none';
        }
    });
    
    // Toggle current menu
    const isVisible = menu.style.display === 'block';
    
    if (isVisible) {
        menu.style.display = 'none';
    } else {
        // CRITICAL FIX: Move menu to body to escape table overflow clipping
        if (menu.parentElement && menu.parentElement.tagName !== 'BODY') {
            document.body.appendChild(menu);
        }
        
        // Get button position
        const button = event.currentTarget;
        const rect = button.getBoundingClientRect();
        
        // Show menu first to get its height
        menu.style.display = 'block';
        menu.style.visibility = 'hidden';
        
        const menuHeight = menu.offsetHeight;
        const menuWidth = 140;
        
        // Calculate available space
        const spaceBelow = window.innerHeight - rect.bottom;
        const spaceAbove = rect.top;
        
        // Position menu
        menu.style.position = 'fixed';
        menu.style.left = (rect.right - menuWidth) + 'px';
        menu.style.right = 'auto';
        menu.style.zIndex = '999999';
        
        if (spaceBelow >= menuHeight + 8) {
            // Show below button
            menu.style.top = (rect.bottom + 2) + 'px';
            menu.style.bottom = 'auto';
        } else {
            // Show above button
            menu.style.bottom = (window.innerHeight - rect.top + 2) + 'px';
            menu.style.top = 'auto';
        }
        
        menu.style.visibility = 'visible';
    }
};

window.closeAllLicenseMenus = function() {
    document.querySelectorAll('.row-actions-menu').forEach(m => {
        if (m.id.startsWith('license-actions-')) {
            m.style.display = 'none';
        }
    });
};

// Placeholder for Edit License Modal (if not exists)
window.openEditLicenseModal = function(licenseId) {
    const license = currentKeys.find(k => k.id === licenseId);
    if (!license) {
        showToast('License not found', 'error');
        return;
    }
    showToast('Edit license functionality - coming soon!', 'info');
};

// Placeholder for Edit User Modal (if not exists)
window.openEditUserModal = function(userId) {
    // Find user data
    const user = currentUsers.find(u => u.id === userId);
    if (!user) {
        showToast('User not found', 'error');
        return;
    }
    
    // For now, show extend modal as placeholder
    openExtendModal(userId, user.username);
    showToast('Edit user functionality - coming soon!', 'info');
};

// Toggle User View (Table <-> Grid/Card)
let userViewMode = 'table'; // 'table' or 'grid'
window.toggleUserView = function() {
    const tableContainer = document.getElementById('users-table-container');
    const gridContainer = document.getElementById('users-grid-container');
    const toggleBtn = document.getElementById('btn-toggle-user-view');
    const toggleIcon = toggleBtn ? toggleBtn.querySelector('i') : null;
    
    if (userViewMode === 'table') {
        // Switch to grid view
        userViewMode = 'grid';
        if (tableContainer) tableContainer.style.display = 'none';
        if (gridContainer) gridContainer.style.display = 'block';
        if (toggleIcon) {
            toggleIcon.className = 'fa-solid fa-table-list';
            toggleIcon.style.color = '#60a5fa';
        }
        renderUsersGrid(currentUsers);
    } else {
        // Switch to table view
        userViewMode = 'table';
        if (tableContainer) tableContainer.style.display = 'block';
        if (gridContainer) gridContainer.style.display = 'none';
        if (toggleIcon) {
            toggleIcon.className = 'fa-solid fa-table-cells-large';
            toggleIcon.style.color = '#cbd5e1';
        }
        renderUsersTable(currentUsers);
    }
};

// Render Users in Grid/Card View
function renderUsersGrid(users) {
    const gridBody = document.getElementById('users-grid-body');
    const emptyState = document.getElementById('users-empty-state');
    
    if (!gridBody) return;
    
    if (!users || users.length === 0) {
        if (gridBody.parentElement) gridBody.parentElement.style.display = 'none';
        if (emptyState) emptyState.style.display = 'flex';
        return;
    }
    
    if (gridBody.parentElement) gridBody.parentElement.style.display = 'block';
    if (emptyState) emptyState.style.display = 'none';
    
    gridBody.innerHTML = users.map(u => {
        const statusClass = u.status === 'ACTIVE' ? 'badge-green' : (u.status === 'BANNED' ? 'badge-red' : 'badge-yellow');
        const statusText = u.status || 'ACTIVE';
        const hwidLocked = (u.hwid && u.hwid.trim() !== '');
        
        return `
        <div style="background: rgba(0,0,0,0.5); border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 16px; position: relative; display: flex; flex-direction: column; gap: 12px;">
            <!-- Row 1: Status Badge + Username + 3-Dot Menu -->
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="display: flex; align-items: center; gap: 10px; flex: 1;">
                    <span class="badge ${statusClass}" style="font-size: 10px; padding: 4px 8px; font-weight: 700;">${statusText}</span>
                    <div style="display: flex; flex-direction: column;">
                        <span style="font-size: 14px; font-weight: 700; color: #f8fafc;">${escapeHtml(u.username)}</span>
                        <span style="font-size: 11px; color: #64748b;">ZFA: ${u.level || 1}</span>
                    </div>
                </div>
                <div style="position: relative; display: inline-block;">
                    <button class="btn btn-secondary btn-sm row-actions-btn" onclick="event.stopPropagation(); toggleRowActionsMenu(event, ${u.id})" title="Actions" style="padding: 6px 8px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 6px;">
                        <i class="fa-solid fa-ellipsis-vertical" style="font-size: 14px; color: #cbd5e1;"></i>
                    </button>
                    <div class="row-actions-menu" id="row-actions-${u.id}" style="display: none; position: fixed; background: #0d0d0d; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; min-width: 140px; box-shadow: 0 8px 24px rgba(0,0,0,0.6); z-index: 99999; overflow: hidden;">
                        <div class="row-action-item" onclick="event.stopPropagation(); openEditUserModal(${u.id}); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(59,130,246,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-pen" style="width: 14px; color: #60a5fa;"></i>
                            <span>Edit</span>
                        </div>
                        <div class="row-action-item" onclick="event.stopPropagation(); toggleUserStatus(${u.id}, '${u.status === 'BANNED' ? 'ACTIVE' : 'BANNED'}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(239,68,68,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${u.status === 'BANNED' ? 'fa-unlock' : 'fa-ban'}" style="width: 14px; color: #f87171;"></i>
                            <span>${u.status === 'BANNED' ? 'Unban' : 'Ban'}</span>
                        </div>
                        <div class="row-action-item" onclick="event.stopPropagation(); toggleUserStatus(${u.id}, '${u.status === 'PAUSED' ? 'ACTIVE' : 'PAUSED'}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(245,158,11,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid ${u.status === 'PAUSED' ? 'fa-play' : 'fa-pause'}" style="width: 14px; color: #fbbf24;"></i>
                            <span>${u.status === 'PAUSED' ? 'Resume' : 'Pause'}</span>
                        </div>
                        <div class="row-action-item" onclick="event.stopPropagation(); resetUserHwid(${u.id}, '${escapeHtml(u.username)}'); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #e2e8f0; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s; border-bottom: 1px solid rgba(255,255,255,0.05);" onmouseover="this.style.background='rgba(168,85,247,0.15)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-rotate" style="width: 14px; color: #c084fc;"></i>
                            <span>Reset HWID</span>
                        </div>
                        <div class="row-action-item" onclick="event.stopPropagation(); deleteUser(${u.id}); closeAllRowMenus();" style="padding: 10px 14px; font-size: 13px; color: #f87171; cursor: pointer; display: flex; align-items: center; gap: 10px; transition: all 0.15s;" onmouseover="this.style.background='rgba(220,31,38,0.2)'" onmouseout="this.style.background='transparent'">
                            <i class="fa-solid fa-trash" style="width: 14px; color: #dc1f26;"></i>
                            <span>Delete</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- Row 2: Created + Last Login -->
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 11px;">
                <div style="display: flex; flex-direction: column; gap: 3px;">
                    <span style="color: #64748b; text-transform: uppercase; font-weight: 600; font-size: 10px;">Created</span>
                    <span style="color: #94a3b8; font-weight: 500;">${escapeHtml(u.created_formatted || 'N/A')}</span>
                </div>
                <div style="display: flex; flex-direction: column; gap: 3px;">
                    <span style="color: #64748b; text-transform: uppercase; font-weight: 600; font-size: 10px;">Last Login</span>
                    <span style="color: #94a3b8; font-weight: 500;">${escapeHtml(u.last_login_formatted || 'Never')}</span>
                </div>
            </div>
            
            <!-- Row 3: IP + Cooldown -->
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 11px;">
                <div style="display: flex; flex-direction: column; gap: 3px;">
                    <span style="color: #64748b; text-transform: uppercase; font-weight: 600; font-size: 10px;">IP</span>
                    <code style="color: #93c5fd; font-size: 10px; background: rgba(59,130,246,0.1); padding: 2px 6px; border-radius: 4px;">${escapeHtml(u.ip_address || 'N/A')}</code>
                </div>
                <div style="display: flex; flex-direction: column; gap: 3px;">
                    <span style="color: #64748b; text-transform: uppercase; font-weight: 600; font-size: 10px;">Cooldown</span>
                    <span style="color: #94a3b8; font-weight: 500;">${escapeHtml(u.cooldown || 'N/A')}</span>
                </div>
            </div>
            
            <!-- Row 4: HWID Affected -->
            <div style="display: flex; justify-content: space-between; align-items: center; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.05);">
                <span style="color: #64748b; text-transform: uppercase; font-weight: 600; font-size: 10px;">HWID Affected</span>
                <span style="color: ${hwidLocked ? '#22c55e' : '#64748b'}; font-size: 11px; font-weight: 600;">${hwidLocked ? 'Yes' : 'No'}</span>
            </div>
        </div>
        `;
    }).join('');
}

window.toggleSelectAllUsers = function(checked) {
    document.querySelectorAll(".user-row-cb").forEach(cb => cb.checked = checked);
};

window.exportUsersModal = function() {
    if (!currentUsers || currentUsers.length === 0) {
        showToast("No users to export", "error");
        return;
    }
    const userNames = currentUsers.map(u => `Username: ${u.username} | Level: ${u.level} | HWID: ${u.hwid || 'None'} | Status: ${u.status}`);
    const textarea = document.getElementById("generated-keys-textarea");
    if (textarea) textarea.value = userNames.join("\n");
    openModal("keys-result-modal");
};

window.clearAllUsers = async function() {
    if (!currentUsers || currentUsers.length === 0) {
        showToast("No users to clear", "info");
        return;
    }
    if (!confirm("Are you sure you want to delete ALL users for this application?")) return;
    try {
        for (const u of currentUsers) {
            await apiRequest(`/api/admin/users/${u.id}`, { method: "DELETE" });
        }
        showToast("Users cleared.");
        loadUsers();
    } catch (e) {
        showToast("Failed to clear users: " + e.message, "error");
    }
};

window.changeUserPage = function(delta) {
    showToast("Page refreshed");
};

// CREATE USER FORM (Image 2)
const createUserForm = document.getElementById("create-user-form");
if (createUserForm) {
    createUserForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!activeAppId) {
            showToast("Please select an app first", "error");
            return;
        }
        const username = document.getElementById("manual-user-username").value.trim();
        const password = document.getElementById("manual-user-password").value.trim();
        const email = document.getElementById("manual-user-email") ? document.getElementById("manual-user-email").value.trim() : "";
        const level = parseInt(document.getElementById("manual-user-sub") ? document.getElementById("manual-user-sub").value : 1);
        const expiration = document.getElementById("manual-user-expiration") ? document.getElementById("manual-user-expiration").value : "";
        const hwid_affected = document.getElementById("manual-user-hwid-affected") ? document.getElementById("manual-user-hwid-affected").checked : true;

        try {
            const res = await apiRequest("/api/admin/users", {
                method: "POST",
                body: { app_id: activeAppId, username, password, email, level, expiration, hwid_affected }
            });
            if (res.success) {
                showToast("User created successfully!");
                closeModal("create-user-modal");
                createUserForm.reset();
                loadUsers();
            } else {
                showToast(res.message || "Failed to create user", "error");
            }
        } catch (e) {
            showToast("Error: " + e.message, "error");
        }
    });
}

// EXTEND USERS BULK FORM (Image 3)
const extendUsersForm = document.getElementById("extend-users-form");
if (extendUsersForm) {
    extendUsersForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!activeAppId) {
            showToast("Please select an app first", "error");
            return;
        }
        const user_id = document.getElementById("extend-user-select") ? document.getElementById("extend-user-select").value : "all";
        const unit = document.getElementById("extend-unit-select") ? document.getElementById("extend-unit-select").value : "days";
        const duration = parseFloat(document.getElementById("extend-duration-input") ? document.getElementById("extend-duration-input").value : 30) || 30;
        const active_only = document.getElementById("extend-active-only") ? document.getElementById("extend-active-only").checked : false;

        try {
            const res = await apiRequest("/api/admin/users/extend-bulk", {
                method: "POST",
                body: { app_id: activeAppId, user_id, unit, duration, active_only }
            });
            if (res.success) {
                showToast(res.message || "Subscription time extended!");
                closeModal("extend-users-modal");
                loadUsers();
            } else {
                showToast(res.message || "Failed to extend time", "error");
            }
        } catch (e) {
            showToast("Failed to extend time: " + e.message, "error");
        }
    });
}

// SUBTRACT USERS BULK FORM (Image 4)
const subtractUsersForm = document.getElementById("subtract-users-form");
if (subtractUsersForm) {
    subtractUsersForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!activeAppId) {
            showToast("Please select an app first", "error");
            return;
        }
        const user_id = document.getElementById("subtract-user-select") ? document.getElementById("subtract-user-select").value : "all";
        const unit = document.getElementById("subtract-unit-select") ? document.getElementById("subtract-unit-select").value : "days";
        const duration = parseFloat(document.getElementById("subtract-duration-input") ? document.getElementById("subtract-duration-input").value : 1) || 1;

        try {
            const res = await apiRequest("/api/admin/users/subtract-bulk", {
                method: "POST",
                body: { app_id: activeAppId, user_id, unit, duration }
            });
            if (res.success) {
                showToast(res.message || "Time subtracted from users!");
                closeModal("subtract-users-modal");
                loadUsers();
            } else {
                showToast(res.message || "Failed to subtract time", "error");
            }
        } catch (e) {
            showToast("Failed to subtract time: " + e.message, "error");
        }
    });
}

// RESET ALL HWID (Image 5)
window.confirmResetAllHwids = async function() {
    if (!activeAppId) {
        showToast("Please select an app first", "error");
        return;
    }
    try {
        const res = await apiRequest("/api/admin/users/reset-all-hwid", {
            method: "POST",
            body: { app_id: activeAppId }
        });
        if (res.success) {
            showToast(res.message || "All users' HWID reset successfully!");
            closeModal("reset-all-hwid-modal");
            loadUsers();
        } else {
            showToast(res.message || "Failed to reset HWIDs", "error");
        }
    } catch (e) {
        showToast("Error resetting HWIDs: " + e.message, "error");
    }
};

async function resetHwid(userId) {
    if (!confirm("Reset hardware ID binding for this user?")) return;
    try {
        const res = await apiRequest(`/api/admin/users/${userId}/reset-hwid`, { method: "POST" });
        if (res.success) {
            showToast("HWID reset successfully!");
            loadUsers();
        }
    } catch (e) {
        showToast("Failed to reset HWID", "error");
    }
}

function openExtendModal(userId, username) {
    const select = document.getElementById("extend-user-select");
    if (select) select.value = userId;
    openModal("extend-users-modal");
}

async function deleteUser(userId) {
    if (!confirm("Are you sure you want to permanently delete this user?")) return;
    try {
        const res = await apiRequest(`/api/admin/users/${userId}`, { method: "DELETE" });
        if (res.success) {
            showToast("User deleted.");
            loadUsers();
        }
    } catch (e) {
        showToast("Failed to delete user", "error");
    }
}

// ==================== TAB 4: SESSIONS & LOGS ====================
async function loadLogs() {
    if (!activeAppId) return;
    try {
        const res = await apiRequest(`/api/admin/logs?app_id=${activeAppId}`);
        if (res.success) {
            const tbody = document.getElementById("full-logs-table-body");
            if (!tbody) return;
            if (res.logs.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No security logs recorded.</td></tr>';
                return;
            }
            tbody.innerHTML = res.logs.map(log => `
                <tr>
                    <td><span class="badge ${log.action.includes('SUCCESS') ? 'badge-green' : (log.action.includes('FAIL') ? 'badge-red' : 'badge-blue')}">${escapeHtml(log.action)}</span></td>
                    <td><code>${escapeHtml(log.username || 'N/A')}</code></td>
                    <td><code>${escapeHtml(log.ip_address)}</code></td>
                    <td>${escapeHtml(log.details)}</td>
                    <td>${escapeHtml(log.formatted_time)}</td>
                </tr>
            `).join("");
        }
    } catch (e) {
        showToast("Error loading logs", "error");
    }
}

async function clearAllLogs() {
    if (!confirm("Clear all security logs for this application?")) return;
    try {
        const res = await apiRequest("/api/admin/logs/clear", {
            method: "POST",
            body: { app_id: activeAppId }
        });
        if (res.success) {
            showToast("Logs cleared.");
            loadLogs();
        }
    } catch (e) {
        showToast("Failed to clear logs", "error");
    }
}

// ==================== TAB 5: VARIABLES ====================
async function loadVariables() {
    if (!activeAppId) return;
    try {
        const res = await apiRequest(`/api/admin/variables?app_id=${activeAppId}`);
        if (res.success) {
            const tbody = document.getElementById("variables-table-body");
            if (!tbody) return;
            if (res.variables.length === 0) {
                tbody.innerHTML = '<tr><td colspan="4" class="empty-state">No remote variables configured.</td></tr>';
                return;
            }
            tbody.innerHTML = res.variables.map(v => `
                <tr>
                    <td><code>${escapeHtml(v.name)}</code></td>
                    <td><code>${escapeHtml(v.value)}</code></td>
                    <td><span class="badge badge-blue">Level ${v.protected_level}+</span></td>
                    <td>
                        <button class="btn btn-danger btn-sm" onclick="deleteVariable(${v.id})"><i class="fa-solid fa-trash"></i></button>
                    </td>
                </tr>
            `).join("");
        }
    } catch (e) {
        showToast("Error loading variables", "error");
    }
}

const createVarForm = document.getElementById("create-var-form");
if (createVarForm) {
    createVarForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = document.getElementById("var-name-input").value.trim();
        const value = document.getElementById("var-value-input").value.trim();
        const protected_level = parseInt(document.getElementById("var-level-input").value);

        try {
            const res = await apiRequest("/api/admin/variables", {
                method: "POST",
                body: { app_id: activeAppId, name, value, protected_level }
            });
            if (res.success) {
                showToast("Variable created!");
                closeModal("create-var-modal");
                createVarForm.reset();
                loadVariables();
            } else {
                showToast(res.message || "Failed to create variable", "error");
            }
        } catch (e) {
            showToast("Error: " + e.message, "error");
        }
    });
}

async function deleteVariable(varId) {
    if (!confirm("Delete this variable?")) return;
    try {
        const res = await apiRequest(`/api/admin/variables/${varId}`, { method: "DELETE" });
        if (res.success) {
            showToast("Variable deleted.");
            loadVariables();
        }
    } catch (e) {
        showToast("Failed to delete variable", "error");
    }
}

// ==================== TAB 6: FILES ====================
async function loadFiles() {
    if (!activeAppId) return;
    try {
        const res = await apiRequest(`/api/admin/files?app_id=${activeAppId}`);
        if (res.success) {
            const tbody = document.getElementById("files-table-body");
            if (!tbody) return;
            if (res.files.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No files uploaded.</td></tr>';
                return;
            }
            tbody.innerHTML = res.files.map(f => `
                <tr>
                    <td><code>${escapeHtml(f.file_id)}</code> <button class="btn-copy-icon" onclick="copyText('${escapeHtml(f.file_id)}')"><i class="fa-regular fa-copy"></i></button></td>
                    <td><strong>${escapeHtml(f.file_name)}</strong></td>
                    <td>${escapeHtml(f.formatted_size)}</td>
                    <td><span class="badge badge-blue">Level ${f.protected_level}+</span></td>
                    <td>
                        <button class="btn btn-danger btn-sm" onclick="deleteFile(${f.id})"><i class="fa-solid fa-trash"></i></button>
                    </td>
                </tr>
            `).join("");
        }
    } catch (e) {
        showToast("Error loading files", "error");
    }
}

const uploadFileForm = document.getElementById("upload-file-form");
if (uploadFileForm) {
    uploadFileForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fileInput = document.getElementById("cloud-file-input");
        const protected_level = document.getElementById("file-level-input").value;

        if (!fileInput.files || fileInput.files.length === 0) {
            showToast("Please select a file", "error");
            return;
        }

        const formData = new FormData();
        formData.append("app_id", activeAppId);
        formData.append("protected_level", protected_level);
        formData.append("file", fileInput.files[0]);

        try {
            const res = await apiRequest("/api/admin/files", {
                method: "POST",
                body: formData
            });
            if (res.success) {
                showToast("File uploaded!");
                closeModal("upload-file-modal");
                uploadFileForm.reset();
                loadFiles();
            } else {
                showToast(res.message || "Upload failed", "error");
            }
        } catch (e) {
            showToast("Upload error: " + e.message, "error");
        }
    });
}

async function deleteFile(fileId) {
    if (!confirm("Permanently delete this cloud file?")) return;
    try {
        const res = await apiRequest(`/api/admin/files/${fileId}`, { method: "DELETE" });
        if (res.success) {
            showToast("File deleted.");
            loadFiles();
        }
    } catch (e) {
        showToast("Failed to delete file", "error");
    }
}

// ==================== TAB 7: WEBHOOKS ====================
function loadWebhookTab() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId);
    if (activeApp) {
        const input = document.getElementById("webhook-url-input");
        if (input) input.value = activeApp.webhook_url || "";
    }
}

async function saveWebhookUrl() {
    const input = document.getElementById("webhook-url-input");
    const webhook_url = input ? input.value.trim() : "";
    try {
        const res = await apiRequest(`/api/admin/apps/${activeAppId}`, {
            method: "PUT",
            body: { webhook_url }
        });
        if (res.success) {
            showToast("Webhook URL saved successfully!");
            await loadApps();
        }
    } catch (e) {
        showToast("Failed to save webhook", "error");
    }
}

// ==================== TAB 8: CODE SNIPPETS ====================
function updateSdkSnippet() {
    const activeApp = currentApps.find(a => a.app_id === activeAppId) || { name: "PANEL", app_id: "32CUFGiBFU", version: "1.0", secret: activeAppSecret };
    const generator = multiLanguageSnippets[currentLang] || multiLanguageSnippets.csharp;
    const code = generator(activeApp.name, activeApp.app_id, activeApp.version, activeApp.secret);
    
    const block = document.getElementById("sdk-code-block");
    if (block) block.innerText = code;
    
    const filenames = {
        csharp: "Program.cs",
        cpp: "main.cpp",
        python: "client_example.py",
        php: "index.php",
        javascript: "app.js",
        typescript: "index.ts",
        java: "Main.java",
        vbnet: "Module1.vb",
        rust: "main.rs",
        go: "main.go",
        lua: "script.lua",
        ruby: "app.rb",
        perl: "script.pl"
    };
    const fnLabel = document.getElementById("code-filename");
    if (fnLabel) fnLabel.innerText = filenames[currentLang] || "example.txt";
}

document.querySelectorAll(".lang-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".lang-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentLang = btn.getAttribute("data-lang");
        updateSdkSnippet();
    });
});

function copySdkCode() {
    const codeEl = document.getElementById("sdk-code-block");
    if (codeEl) copyText(codeEl.innerText);
}

// ==================== TAB 9: SETTINGS ====================
const changePassForm = document.getElementById("change-password-form");
if (changePassForm) {
    changePassForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const isMasterOwner = currentAdmin && (currentAdmin.role || "").toLowerCase() === "owner";
        if (!isMasterOwner) {
            showToast("Security Policy: Password modifications are strictly locked. Please GO TO OWNER.", "error");
            return;
        }
        const old_password = document.getElementById("settings-old-pass").value;
        const new_password = document.getElementById("settings-new-pass").value;

        try {
            const res = await apiRequest("/api/admin/change-password", {
                method: "POST",
                body: { old_password, new_password }
            });
            if (res.success) {
                showToast("Master Owner password updated successfully!");
                changePassForm.reset();
            } else {
                showToast(res.message || "Failed to change password", "error");
            }
        } catch (e) {
            showToast("Error: " + e.message, "error");
        }
    });
}

// Helpers
function escapeHtml(str) {
    if (!str) return "";
    return String(str).replace(/[&<>"']/g, m => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[m]));
}

function copyText(text) {
    if (!text) return;
    navigator.clipboard.writeText(text).then(() => {
        showToast("Copied to clipboard!");
    }).catch(() => {
        showToast("Failed to copy", "error");
    });
}

function copyAppSecret() {
    copyText(activeAppSecret);
}

function openModal(id) {
    if (id === "generate-keys-modal" && !document.getElementById("generate-keys-modal")) {
        id = "create-license-modal";
    }
    const m = document.getElementById(id);
    if (m) {
        if (id === "create-user-modal") {
            const uInput = document.getElementById("manual-user-username");
            const pInput = document.getElementById("manual-user-password");
            const eInput = document.getElementById("manual-user-email");
            if (uInput) uInput.value = "";
            if (pInput) pInput.value = "";
            if (eInput) eInput.value = "";
            const expInput = document.getElementById("manual-user-expiration");
            if (expInput) {
                const future = new Date();
                future.setDate(future.getDate() + 30);
                expInput.value = future.toISOString().slice(0, 16);
            }
        } else if (id === "create-license-modal" || id === "generate-keys-modal") {
            const countInput = document.getElementById("lic-amount-input");
            const maskInput = document.getElementById("lic-mask-input");
            const noteInput = document.getElementById("lic-note-input");
            const durInput = document.getElementById("lic-duration-input");
            const unitInput = document.getElementById("lic-expiry-unit");
            if (countInput) countInput.value = "1";
            if (maskInput) maskInput.value = "******-******-******-******-******-******";
            if (noteInput) noteInput.value = "";
            if (durInput) durInput.value = "30";
            if (unitInput) unitInput.value = "days";
        }
        m.classList.add("active");
        m.style.display = "flex";
    }
}
window.openModal = openModal;

function closeModal(id) {
    const m = document.getElementById(id);
    if (m) {
        m.classList.remove("active");
        m.style.display = "none";
    }
}
window.closeModal = closeModal;

// Close modal on Escape
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay").forEach(m => {
            m.classList.remove("active");
            m.style.display = "none";
        });
    }
});

// Start checking auth on boot
checkAuth();

// Initialize custom scrollbar controls (Arrow clicks, Track click, Thumb Dragging)
document.addEventListener("DOMContentLoaded", initSecretScrollbarControls);
setTimeout(initSecretScrollbarControls, 100);
setTimeout(initSecretScrollbarControls, 500);

// ==================== MANAGE ACCOUNTS CONTROLLER ====================
let allManagedAccounts = [];

window.openAddAccountModal = function() {
    const plan = getEffectivePlan();
    if (plan === "manager") {
        showToast("Manager accounts cannot create managed accounts.", "error");
        return;
    }

    try {
        // 1. Populate the Application dropdown
        const appSelect = document.getElementById("acc-app-input");
        if (appSelect) {
            let opts = `<option value="">All Applications</option>`;
            if (Array.isArray(currentApps) && currentApps.length > 0) {
                currentApps.forEach(a => {
                    const isSel = (activeAppId && activeAppId === a.app_id) ? "selected" : "";
                    opts += `<option value="${a.app_id}" ${isSel}>${escapeHtml(a.name || a.app_id)}</option>`;
                });
            }
            appSelect.innerHTML = opts;
        }

        // 2. Populate Role select based on caller plan:
        // - Reseller: ONLY Manager
        // - Developer: Reseller and Manager
        // - Owner / Master Admin: Manager, Reseller, Developer
        const roleSelect = document.getElementById("acc-role-input");
        if (roleSelect) {
            if (plan === "reseller") {
                roleSelect.innerHTML = `
                    <option value="manager" selected>🛡️ Manager Plan</option>
                `;
            } else if (plan === "developer") {
                roleSelect.innerHTML = `
                    <option value="reseller" selected>💜 Reseller Plan</option>
                    <option value="manager">🛡️ Manager Plan</option>
                `;
            } else {
                roleSelect.innerHTML = `
                    <option value="manager" selected>🛡️ Manager Plan</option>
                    <option value="reseller">💜 Reseller Plan</option>
                    <option value="developer">💻 Developer Plan</option>
                `;
            }
        }

        // Clear inputs
        const uInput = document.getElementById("acc-username-input");
        const eInput = document.getElementById("acc-email-input");
        const pInput = document.getElementById("acc-password-input");
        if (uInput) uInput.value = "";
        if (eInput) eInput.value = "";
        if (pInput) pInput.value = "";

        openModal("add-account-modal");
    } catch (err) {
        console.error("openAddAccountModal error:", err);
        openModal("add-account-modal");
    }
};

window.openCreateAccountModal = function() {
    try {
        const roleSelect = document.getElementById("create-acc-role-input");
        if (roleSelect) {
            roleSelect.innerHTML = `
                <option value="manager" selected>🛡️ Manager Plan</option>
                <option value="reseller">💜 Reseller Plan</option>
                <option value="developer">💻 Developer Plan</option>
            `;
        }

        const uInput = document.getElementById("create-acc-username-input");
        const eInput = document.getElementById("create-acc-email-input");
        const pInput = document.getElementById("create-acc-password-input");
        if (uInput) uInput.value = "";
        if (eInput) eInput.value = "";
        if (pInput) pInput.value = "";

        // NEW: Populate Application Selection Dropdown (Only owned apps)
        const appSelect = document.getElementById("create-acc-app-select");
        if (appSelect && Array.isArray(currentApps) && currentApps.length > 0) {
            let opts = `<option value="">-- Select Application (Required) --</option>`;
            currentApps.forEach(app => {
                // Only show apps that the current user owns or has created
                opts += `<option value="${escapeHtml(app.app_id)}">📱 ${escapeHtml(app.name || app.app_id)}</option>`;
            });
            appSelect.innerHTML = opts;
        }

        // Show/hide app selection based on role
        toggleAppSelectionVisibility();

        openModal("create-account-modal");
    } catch (err) {
        console.error("openCreateAccountModal error:", err);
        openModal("create-account-modal");
    }
};

window.loadAccounts = async function() {
    const roleLower = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase();
    const isMasterOwner = roleLower === "owner";
    const canManageAccounts = roleLower === "owner" || roleLower === "developer";
    if (!canManageAccounts) {
        const tbody = document.getElementById("accounts-table-body");
        if (tbody) {
            tbody.innerHTML = `<tr><td colspan="9" class="text-center" style="padding: 24px; color: #ef4444;"><i class="fa-solid fa-lock"></i> Access Restricted: Managed Accounts are reserved for Master Owner (role="owner") and Developer (role="developer") accounts only.</td></tr>`;
        }
        return;
    }

    const roleFilter = document.getElementById("accounts-filter-role")?.value || "";
    const appFilter = document.getElementById("accounts-filter-app")?.value || "";

    const ownerBtn = document.getElementById("btn-owner-create-account");
    if (ownerBtn) ownerBtn.style.display = isMasterOwner ? "inline-flex" : "none";

    const addBtn = document.getElementById("btn-add-account-action");
    if (addBtn) {
        const showAddBtn = (roleLower === "developer" || roleLower === "reseller");
        addBtn.style.display = showAddBtn ? "inline-flex" : "none";
    }

    const ownerPwdBtn = document.getElementById("btn-owner-change-user-pwd");
    if (ownerPwdBtn) ownerPwdBtn.style.display = isMasterOwner ? "inline-flex" : "none";

    // Also populate accounts-filter-app dropdown if not filled
    const appFilterSelect = document.getElementById("accounts-filter-app");
    if (appFilterSelect && currentApps && currentApps.length > 0) {
        let opts = `<option value="">All Applications</option>`;
        currentApps.forEach(a => {
            const isSel = (appFilter === a.app_id) ? "selected" : "";
            opts += `<option value="${a.app_id}" ${isSel}>${escapeHtml(a.name)}</option>`;
        });
        appFilterSelect.innerHTML = opts;
    }

    try {
        let url = `/api/admin/accounts?role=${encodeURIComponent(roleFilter)}&app_id=${encodeURIComponent(appFilter)}`;
        const res = await apiRequest(url);
        if (res.success) {
            allManagedAccounts = res.accounts || [];
            renderAccountsTable(allManagedAccounts);
        } else {
            showToast(res.message || "Failed to load accounts", "error");
        }
    } catch (e) {
        showToast("Error loading accounts: " + e.message, "error");
    }
};

function renderAccountsTable(accounts) {
    const tbody = document.getElementById("accounts-table-body");
    const emptyState = document.getElementById("accounts-empty-state");
    if (!tbody) return;

    if (!accounts || accounts.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center" style="padding: 24px; color: #8c9bb0;">No accounts found.</td></tr>`;
        if (emptyState) emptyState.style.display = "block";
        return;
    }

    if (emptyState) emptyState.style.display = "none";

    tbody.innerHTML = accounts.map(acc => {
        let roleBadge = "";
        const rLower = (acc.role || acc.plan || "").toLowerCase();
        if (rLower === "reseller") {
            roleBadge = `<span class="badge" style="background: rgba(168,85,247,0.18); color: #c084fc; border: 1px solid rgba(168,85,247,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-store"></i> Reseller</span>`;
        } else if (rLower === "manager") {
            roleBadge = `<span class="badge" style="background: rgba(56,189,248,0.18); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-user-shield"></i> Manager</span>`;
        } else if (rLower === "owner") {
            roleBadge = `<span class="badge" style="background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-crown"></i> Master Owner</span>`;
        } else {
            roleBadge = `<span class="badge" style="background: rgba(59,130,246,0.18); color: #60a5fa; border: 1px solid rgba(59,130,246,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;"><i class="fa-solid fa-code"></i> Developer</span>`;
        }

        const isOwnerAcc = (acc.role || acc.plan || "").toLowerCase() === "owner";
        const delBtn = isOwnerAcc 
            ? `<span style="color: #64748b; font-size: 11px; font-weight: 600;">System Protected</span>`
            : `<button class="btn btn-sm btn-danger" onclick="deleteManagedAccount(${acc.id}, '${escapeHtml(acc.username)}')" title="Delete Account" style="padding: 4px 10px; font-size: 11px;"><i class="fa-solid fa-trash"></i> Delete</button>`;

        const isMaster = currentAdmin && (currentAdmin.role || currentAdmin.plan || "").toLowerCase() === "owner";
        const pwdBtn = isMaster 
            ? `<button class="btn btn-sm" onclick="openOwnerChangeAccountPasswordModal(${acc.id})" title="Change Password" style="padding: 4px 10px; font-size: 11px; background: rgba(139, 92, 246, 0.2); color: #c084fc; border: 1px solid rgba(139, 92, 246, 0.4); border-radius: 6px; font-weight: 600; cursor: pointer;"><i class="fa-solid fa-key"></i> Pass</button>` 
            : "";

        let passDisplay = `<span style="color: #64748b; font-size: 11px;"><i class="fa-solid fa-shield-halved" style="color: #3b82f6;"></i> Protected (Salted Hash)</span>`;

        return `
            <tr>
                <td style="font-weight: 700; color: #ffffff;">
                    <div style="display: flex; align-items: center; gap: 8px;">
                        <div style="width: 28px; height: 28px; border-radius: 50%; background: #1e2638; display: flex; align-items: center; justify-content: center; font-size: 12px; color: #38bdf8; font-weight: 800;">
                            ${acc.username.charAt(0).toUpperCase()}
                        </div>
                        <span>${escapeHtml(acc.username)}</span>
                    </div>
                </td>
                <td>${passDisplay}</td>
                <td>${roleBadge}</td>
                <td><span style="color: #94a3b8; font-size: 12.5px; font-weight: 600;"><i class="fa-solid fa-layer-group text-blue"></i> ${escapeHtml(acc.app_name)}</span></td>
                <td><span style="color: #94a3b8; font-size: 12px;">${escapeHtml(acc.email)}</span></td>
                <td><code style="background: #151c2d; padding: 2px 7px; border-radius: 5px; color: #38bdf8; font-size: 11px;">${escapeHtml(acc.allowed_levels)}</code></td>
                <td><span style="color: #22c55e; font-weight: 700; font-size: 12.5px;">$${Number(acc.balance || 0).toFixed(2)}</span></td>
                <td><span style="color: #64748b; font-size: 11.5px;">${acc.formatted_date || 'Recent'}</span></td>
                <td><div style="display: flex; align-items: center; gap: 6px;">${pwdBtn}${delBtn}</div></td>
            </tr>
        `;
    }).join("");
}

window.filterAccountsTable = function() {
    const term = document.getElementById("accounts-search-input")?.value.toLowerCase().trim() || "";
    if (!term) {
        renderAccountsTable(allManagedAccounts);
        return;
    }
    const filtered = allManagedAccounts.filter(a => 
        a.username.toLowerCase().includes(term) ||
        (a.email && a.email.toLowerCase().includes(term)) ||
        (a.role && a.role.toLowerCase().includes(term)) ||
        (a.app_name && a.app_name.toLowerCase().includes(term))
    );
    renderAccountsTable(filtered);
};

window.deleteManagedAccount = async function(accountId, username) {
    if (!confirm(`Are you sure you want to delete account '${username}'?`)) return;
    try {
        const res = await apiRequest(`/api/admin/accounts/${accountId}`, { method: "DELETE" });
        if (res.success) {
            showToast(res.message);
            loadAccounts();
        } else {
            showToast(res.message || "Failed to delete account", "error");
        }
    } catch (e) {
        showToast("Error: " + e.message, "error");
    }
};

window.syncStorageNow = async function() {
    try {
        const res = await apiRequest("/api/admin/storage/sync", { method: "POST" });
        if (res.success) {
            showToast("All data synchronized to storage/ folder successfully!");
            if (typeof loadAccounts === "function") loadAccounts();
        } else {
            showToast(res.message || "Failed to sync storage", "error");
        }
    } catch (e) {
        showToast("Error syncing storage: " + e.message, "error");
    }
};

window.copyToClipboard = function(text, successMsg = "Copied to clipboard!") {
    if (!text) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => {
            showToast(successMsg);
        }).catch(() => {
            fallbackCopyText(text, successMsg);
        });
    } else {
        fallbackCopyText(text, successMsg);
    }
};

function fallbackCopyText(text, successMsg) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.top = "0";
    ta.style.left = "0";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    try {
        document.execCommand("copy");
        showToast(successMsg);
    } catch (err) {
        showToast("Failed to copy text", "error");
    }
    document.body.removeChild(ta);
}

// Form submit event for adding accounts (with Application)
const addAccountForm = document.getElementById("add-account-form");
if (addAccountForm) {
    addAccountForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const role = document.getElementById("acc-role-input")?.value || "manager";
        const app_id = document.getElementById("acc-app-input")?.value || "";
        const username = document.getElementById("acc-username-input")?.value.trim();
        const email = document.getElementById("acc-email-input")?.value.trim();
        const password = document.getElementById("acc-password-input")?.value.trim();
        const allowed_levels = "All Levels";

        if (!username || !password) {
            showToast("Username and password are required", "error");
            return;
        }

        try {
            const res = await apiRequest("/api/admin/accounts", {
                method: "POST",
                body: { role, app_id, username, email, password, allowed_levels }
            });
            if (res.success) {
                showToast(res.message);
                closeModal("add-account-modal");
                loadAccounts();
            } else {
                showToast(res.message || "Failed to add account", "error");
            }
        } catch (err) {
            showToast("Error adding account: " + err.message, "error");
        }
    });
}

// Toggle Application Selection visibility based on role
window.toggleAppSelectionVisibility = function() {
    const roleSelect = document.getElementById("create-acc-role-input");
    const appGroup = document.getElementById("app-selection-group");
    const appSelect = document.getElementById("create-acc-app-select");
    
    if (!roleSelect || !appGroup || !appSelect) return;
    
    const selectedRole = roleSelect.value;
    
    // Show app selection ONLY for Manager and Reseller
    if (selectedRole === "manager" || selectedRole === "reseller") {
        appGroup.style.display = "block";
        appSelect.setAttribute("required", "required");
    } else {
        // Hide for Developer
        appGroup.style.display = "none";
        appSelect.removeAttribute("required");
        appSelect.value = ""; // Clear selection
    }
};

// Form submit event for creating accounts (Owner fast creation - no app required)
const createAccountForm = document.getElementById("create-account-form");
if (createAccountForm) {
    createAccountForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const role = document.getElementById("create-acc-role-input")?.value || "manager";
        
        // NEW: Get selected application from dropdown (required for Manager/Reseller)
        let app_id = "";
        if (role === "manager" || role === "reseller") {
            app_id = document.getElementById("create-acc-app-select")?.value || "";
            if (!app_id) {
                showToast("Please select an application for " + role.charAt(0).toUpperCase() + role.slice(1), "error");
                return;
            }
        }
        
        const username = document.getElementById("create-acc-username-input")?.value.trim();
        const email = document.getElementById("create-acc-email-input")?.value.trim();
        const password = document.getElementById("create-acc-password-input")?.value.trim();
        const allowed_levels = "All Levels";

        if (!username || !password) {
            showToast("Username and password are required", "error");
            return;
        }

        try {
            const res = await apiRequest("/api/admin/accounts", {
                method: "POST",
                body: { role, app_id, username, email, password, allowed_levels }
            });
            if (res.success) {
                showToast(res.message);
                closeModal("create-account-modal");
                loadAccounts();
            } else {
                showToast(res.message || "Failed to create account", "error");
            }
        } catch (err) {
            showToast("Error creating account: " + err.message, "error");
        }
    });
}

// ==================== FOOTER EXAMPLES MODAL SNIPPET HANDLER ====================
window.showExampleSnippet = function(lang) {
    const codeEl = document.getElementById("example-modal-code");
    if (!codeEl) return;

    const snippets = {
        csharp: `// C# .NET Authentication Example
using SUM XSDK;

SUM XApp.init();
if (SUM XApp.login("username", "password")) {
    Console.WriteLine("Logged in! Expiry: " + SUM XApp.user_data.expiry);
} else {
    Console.WriteLine("Login failed: " + SUM XApp.response.message);
}`,
        cpp: `// C++ Native WinINet Example
#include <iostream>
#include "SUM X.hpp"

int main() {
    SUM XApp.init();
    if (SUM XApp.login("username", "password")) {
        std::cout << "Logged in successfully! Expiry: " << SUM XApp.data.expiry << std::endl;
    }
    return 0;
}`,
        python: `# Python 3 Authentication Example
from sdk.python.sumx_auth import SUM X

sumxauthapp = SUM X(name="PANEL", app_id="32CUFGiBFU", secret="YOUR_SECRET", version="1.0")
sumxauthapp.init()
if sumxauthapp.login("username", "password"):
    print("Welcome! Expiry:", sumxauthapp.user_data.expires)
else:
    print("Login error:", sumxauthapp.response.message)`,
        java: `// Java Zero-Dependency Example
public class Main {
    public static void main(String[] args) {
        SUM XApp.init();
        if (SUM XApp.login("username", "password")) {
            System.out.println("Java Client Authenticated! Status: Active");
        }
    }
}`
    };

    codeEl.innerText = snippets[lang] || snippets.csharp;

    // Update active button state
    const btnIds = { csharp: 'btn-ex-csharp', cpp: 'btn-ex-cpp', python: 'btn-ex-python', java: 'btn-ex-java' };
    Object.keys(btnIds).forEach(k => {
        const b = document.getElementById(btnIds[k]);
        if (b) {
            if (k === lang) {
                b.className = "btn btn-sm btn-blue-solid";
            } else {
                b.className = "btn btn-sm btn-secondary";
            }
        }
    });
};

// ==================== ADVANCED JAVASCRIPT ANIMATIONS & INTERACTIONS ====================

// Smooth Number Counter Animation
function animateCounter(element, targetVal, duration = 350) {
    if (!element) return;
    const target = parseInt(targetVal, 10) || 0;
    const start = parseInt((element.innerText || "0").replace(/[^0-9]/g, ""), 10) || 0;
    if (start === target) {
        element.innerText = target;
        return;
    }
    const startTime = performance.now();
    function update(now) {
        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const ease = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
        const current = Math.round(start + (target - start) * ease);
        element.innerText = current;
        if (progress < 1) {
            requestAnimationFrame(update);
        } else {
            element.innerText = target;
        }
    }
    requestAnimationFrame(update);
}

// Global Keyboard Shortcuts (Esc to close modals, Ctrl+K or / to search)
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.active").forEach(m => m.classList.remove("active"));
        closeProfileDropdown();
    }
    if ((e.ctrlKey && e.key.toLowerCase() === "k") || (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName))) {
        e.preventDefault();
        const globalSearch = document.getElementById("my-apps-search-input") || document.getElementById("licenses-search-input");
        if (globalSearch) {
            globalSearch.focus();
            globalSearch.select();
        }
    }
});

// ==================== OWNER CHANGE USER PASSWORD FEATURE ====================

window.togglePasswordVisibility = function(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    if (input.type === "password") {
        input.type = "text";
        if (btn) btn.innerHTML = '<i class="fa-solid fa-eye-slash"></i>';
    } else {
        input.type = "password";
        if (btn) btn.innerHTML = '<i class="fa-solid fa-eye"></i>';
    }
};

window.openOwnerChangeUserPasswordModal = async function(preselectedAccId = null) {
    const isMasterOwner = currentAdmin && (currentAdmin.role || "").toLowerCase() === "owner";
    if (!isMasterOwner) {
        showToast("Access Restricted: Only Master Owner can change account passwords.", "error");
        return;
    }

    const accSelect = document.getElementById("owner-pwd-account-select");
    const pInput = document.getElementById("owner-pwd-newpassword-input");
    const previewBox = document.getElementById("owner-pwd-account-preview");

    if (pInput) pInput.value = "";
    if (previewBox) previewBox.style.display = "none";

    // Fetch managed accounts list if not already cached
    let accountsList = allManagedAccounts || [];
    if (!accountsList || accountsList.length === 0) {
        try {
            const res = await apiRequest("/api/admin/accounts");
            if (res.success && res.accounts) {
                allManagedAccounts = res.accounts;
                accountsList = allManagedAccounts;
            }
        } catch (err) {
            console.error("Error fetching accounts for password change modal:", err);
        }
    }

    if (accSelect) {
        let opts = `<option value="">-- Select Target Account (Manager / Reseller / Developer) --</option>`;
        accountsList.forEach(acc => {
            const role = (acc.role || acc.plan || "Developer").toUpperCase();
            const app = acc.app_name && acc.app_name !== "All Applications" ? ` (App: ${acc.app_name})` : "";
            const isSel = (preselectedAccId && String(acc.id) === String(preselectedAccId)) ? "selected" : "";
            opts += `<option value="${acc.id}" data-username="${escapeHtml(acc.username)}" data-role="${role}" data-app="${escapeHtml(acc.app_name || 'All Applications')}" data-email="${escapeHtml(acc.email || 'N/A')}" ${isSel}>👤 ${escapeHtml(acc.username)} [${role}]${escapeHtml(app)}</option>`;
        });
        accSelect.innerHTML = opts;
    }

    if (preselectedAccId) {
        onOwnerPwdAccountSelectChange();
    }

    openModal("owner-change-user-password-modal");
};

window.openOwnerChangeAccountPasswordModal = function(accId) {
    openOwnerChangeUserPasswordModal(accId);
};

window.onOwnerPwdAccountSelectChange = function() {
    const accSelect = document.getElementById("owner-pwd-account-select");
    const accIdInput = document.getElementById("owner-pwd-account-id");
    const uInput = document.getElementById("owner-pwd-username-input");
    const previewBox = document.getElementById("owner-pwd-account-preview");
    const previewUser = document.getElementById("owner-pwd-preview-username");
    const previewBadge = document.getElementById("owner-pwd-preview-role-badge");
    const previewApp = document.getElementById("owner-pwd-preview-app");
    const previewEmail = document.getElementById("owner-pwd-preview-email");

    if (!accSelect) return;
    const selectedOpt = accSelect.options[accSelect.selectedIndex];
    const accId = accSelect.value;

    if (!accId || !selectedOpt) {
        if (accIdInput) accIdInput.value = "";
        if (uInput) uInput.value = "";
        if (previewBox) previewBox.style.display = "none";
        return;
    }

    const username = selectedOpt.getAttribute("data-username") || "";
    const role = (selectedOpt.getAttribute("data-role") || "DEVELOPER").toUpperCase();
    const app = selectedOpt.getAttribute("data-app") || "All Applications";
    const email = selectedOpt.getAttribute("data-email") || "N/A";

    if (accIdInput) accIdInput.value = accId;
    if (uInput) uInput.value = username;

    if (previewBox) {
        previewBox.style.display = "block";
        if (previewUser) previewUser.innerText = username;
        if (previewApp) previewApp.innerText = app;
        if (previewEmail) previewEmail.innerText = email;
        if (previewBadge) {
            previewBadge.innerText = role;
            if (role === "MANAGER") {
                previewBadge.style.cssText = "background: rgba(56,189,248,0.18); color: #38bdf8; border: 1px solid rgba(56,189,248,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;";
            } else if (role === "RESELLER") {
                previewBadge.style.cssText = "background: rgba(168,85,247,0.18); color: #c084fc; border: 1px solid rgba(168,85,247,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;";
            } else if (role === "OWNER") {
                previewBadge.style.cssText = "background: rgba(245,158,11,0.18); color: #fbbf24; border: 1px solid rgba(245,158,11,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;";
            } else {
                previewBadge.style.cssText = "background: rgba(59,130,246,0.18); color: #60a5fa; border: 1px solid rgba(59,130,246,0.35); padding: 3px 9px; border-radius: 6px; font-weight: 700; font-size: 11px;";
            }
        }
    }
};

const ownerChangeUserPwdForm = document.getElementById("owner-change-user-pwd-form");
if (ownerChangeUserPwdForm) {
    ownerChangeUserPwdForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const accId = document.getElementById("owner-pwd-account-select")?.value || document.getElementById("owner-pwd-account-id")?.value || "";
        const username = document.getElementById("owner-pwd-username-input")?.value.trim() || "";
        const newPassword = document.getElementById("owner-pwd-newpassword-input")?.value || "";

        if (!accId || !newPassword) {
            showToast("Please select an account and enter a new password.", "error");
            return;
        }

        if (newPassword.length < 4) {
            showToast("Password must be at least 4 characters long.", "error");
            return;
        }

        const submitBtn = document.getElementById("btn-submit-owner-user-pwd");
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Updating...';
        }

        try {
            const res = await apiRequest(`/api/admin/accounts/${accId}/reset-password`, {
                method: "POST",
                body: { new_password: newPassword, username: username }
            });

            if (res.success) {
                showToast(res.message || "Password updated successfully!", "success");
                closeModal("owner-change-user-password-modal");
                if (typeof loadAccounts === "function") {
                    loadAccounts();
                }
            } else {
                showToast(res.message || "Failed to update password", "error");
            }
        } catch (err) {
            showToast("Error updating password: " + err.message, "error");
        } finally {
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fa-solid fa-check"></i> Update Password';
            }
        }
    });
}

