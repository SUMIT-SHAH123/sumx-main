import os
import sys
import threading
import customtkinter as ctk

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sdk.python.sumx_auth import SUM X

# Configure Theme - Dark Void with Crimson Red
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

class SumXAuthApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("SUM X Xiter Auth — Client Portal")
        self.geometry("450x580")
        self.resizable(False, False)

        # Initialize SUM X Xiter Auth SDK
        self.auth = SUM X(
            name="PANEL",
            app_id="32CUFGiBFU",
            secret="",
            version="1.0",
            api_url="http://127.0.0.1:5000/api/v1"
        )

        # Deep Black Body Background
        self.configure(fg_color="#050508")
        self._build_ui()
        self._async_init()

    def _build_ui(self):
        # Header Banner
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(pady=(26, 8), padx=20, fill="x")

        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="⚡ SUM X XITER AUTH",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#ff1744"
        )
        self.title_label.pack()

        self.subtitle_label = ctk.CTkLabel(
            self.header_frame,
            text="Next-Gen SUM X Xiter Auth Protection Engine",
            font=ctk.CTkFont(size=12),
            text_color="#7b8296"
        )
        self.subtitle_label.pack(pady=(2, 0))

        # Status Pill
        self.status_label = ctk.CTkLabel(
            self,
            text="Connecting to server...",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#ff5252",
            fg_color="#14080b",
            corner_radius=12,
            padx=14,
            pady=5
        )
        self.status_label.pack(pady=(4, 14))

        # Main Translucent Container Box (KeyAuth Dark Card)
        self.container = ctk.CTkFrame(
            self,
            fg_color="#11141c",
            corner_radius=18,
            border_width=1,
            border_color="#1f2433"
        )
        self.container.pack(padx=24, pady=8, fill="both", expand=True)

        self._show_tabs()

    def _show_tabs(self):
        # Clear container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Plan Selector Row (Manager, Reseller, Developer)
        self.plan_frame = ctk.CTkFrame(self.container, fg_color="#0e111a", corner_radius=10)
        self.plan_frame.pack(padx=16, pady=(12, 4), fill="x")

        self.plan_label = ctk.CTkLabel(
            self.plan_frame, text="Plan:",
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#94a3b8"
        )
        self.plan_label.pack(side="left", padx=(10, 6), pady=6)

        self.plan_seg = ctk.CTkSegmentedButton(
            self.plan_frame,
            values=["Manager", "Reseller", "Developer"],
            selected_color="#3b82f6",
            selected_hover_color="#2563eb",
            unselected_color="#161922",
            unselected_hover_color="#1f2433",
            font=ctk.CTkFont(size=11, weight="bold")
        )
        self.plan_seg.set("Developer")
        self.plan_seg.pack(side="right", padx=(0, 6), pady=6, fill="x", expand=True)

        self.tabview = ctk.CTkTabview(
            self.container,
            fg_color="#11141c",
            segmented_button_fg_color="#161922",
            segmented_button_selected_color="#3b82f6",
            segmented_button_selected_hover_color="#2563eb",
            corner_radius=12
        )
        self.tabview.pack(padx=16, pady=(4, 8), fill="both", expand=True)

        self.tab_login = self.tabview.add("Login")
        self.tab_register = self.tabview.add("Register")
        self.tab_license = self.tabview.add("Key Only")

        # 1. LOGIN TAB
        self.login_user = ctk.CTkEntry(
            self.tab_login, placeholder_text="Username", height=46, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.login_user.pack(pady=(18, 10), padx=16, fill="x")

        self.login_pass = ctk.CTkEntry(
            self.tab_login, placeholder_text="Password", show="•", height=46, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.login_pass.pack(pady=10, padx=16, fill="x")

        self.btn_login = ctk.CTkButton(
            self.tab_login, text="Log In →", height=48, 
            fg_color="#141722", hover_color="#1c2130", border_color="#242938", border_width=1,
            text_color="#ffffff", font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=12,
            command=self._handle_login
        )
        self.btn_login.pack(pady=(22, 10), padx=16, fill="x")

        # 2. REGISTER TAB
        self.reg_user = ctk.CTkEntry(
            self.tab_register, placeholder_text="Choose Username", height=42, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.reg_user.pack(pady=(10, 8), padx=16, fill="x")

        self.reg_pass = ctk.CTkEntry(
            self.tab_register, placeholder_text="Choose Password", show="•", height=42, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.reg_pass.pack(pady=8, padx=16, fill="x")

        self.reg_key = ctk.CTkEntry(
            self.tab_register, placeholder_text="License Key (sumx-XXXX)", height=42, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.reg_key.pack(pady=8, padx=16, fill="x")

        self.btn_reg = ctk.CTkButton(
            self.tab_register, text="Register Account →", height=46, 
            fg_color="#141722", hover_color="#1c2130", border_color="#242938", border_width=1,
            text_color="#ffffff", font=ctk.CTkFont(size=13, weight="bold"),
            corner_radius=12,
            command=self._handle_register
        )
        self.btn_reg.pack(pady=(14, 10), padx=16, fill="x")

        # 3. LICENSE ONLY TAB
        self.lic_key = ctk.CTkEntry(
            self.tab_license, placeholder_text="Enter License Key", height=46, 
            fg_color="#e9effc", text_color="#0f172a", placeholder_text_color="#64748b",
            border_color="#3b82f6", border_width=1, corner_radius=12,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.lic_key.pack(pady=(32, 18), padx=16, fill="x")

        self.btn_lic = ctk.CTkButton(
            self.tab_license, text="Verify Key & Login →", height=48, 
            fg_color="#141722", hover_color="#1c2130", border_color="#242938", border_width=1,
            text_color="#ffffff", font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=12,
            command=self._handle_license
        )
        self.btn_lic.pack(pady=10, padx=16, fill="x")

    def _async_init(self):
        def task():
            res = self.auth.init()
            if res.get("success"):
                self.after(0, lambda: self.status_label.configure(
                    text=f"Online • {res.get('app_name')} v{res.get('app_version')}",
                    text_color="#00e676",
                    fg_color="#091b10"
                ))
            else:
                self.after(0, lambda: self.status_label.configure(
                    text=f"Offline: {res.get('message')}",
                    text_color="#ff1744",
                    fg_color="#1a080c"
                ))
        threading.Thread(target=task, daemon=True).start()

    def _handle_login(self):
        user = self.login_user.get().strip()
        pwd = self.login_pass.get().strip()
        if not user or not pwd:
            self._set_status("Please fill in username and password", "#ff1744")
            return

        self.btn_login.configure(state="disabled", text="Authenticating...")
        def task():
            res = self.auth.login(user, pwd)
            self.after(0, lambda: self._on_auth_result(res, self.btn_login, "Sign In"))
        threading.Thread(target=task, daemon=True).start()

    def _handle_register(self):
        user = self.reg_user.get().strip()
        pwd = self.reg_pass.get().strip()
        key = self.reg_key.get().strip()
        if not user or not pwd or not key:
            self._set_status("All registration fields required", "#ff1744")
            return

        self.btn_reg.configure(state="disabled", text="Registering...")
        def task():
            res = self.auth.register(user, pwd, key)
            self.after(0, lambda: self._on_auth_result(res, self.btn_reg, "Register Account"))
        threading.Thread(target=task, daemon=True).start()

    def _handle_license(self):
        key = self.lic_key.get().strip()
        if not key:
            self._set_status("Please enter license key", "#ff1744")
            return

        self.btn_lic.configure(state="disabled", text="Verifying...")
        def task():
            res = self.auth.license(key)
            self.after(0, lambda: self._on_auth_result(res, self.btn_lic, "Verify Key & Login"))
        threading.Thread(target=task, daemon=True).start()

    def _on_auth_result(self, res, btn, btn_text):
        btn.configure(state="normal", text=btn_text)
        if res.get("success"):
            self._show_authenticated_view()
        else:
            self._set_status(res.get("message", "Authentication Failed"), "#ff1744")

    def _set_status(self, text, color):
        self.status_label.configure(text=text, text_color=color, fg_color="#18090d")

    def _show_authenticated_view(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        self.status_label.configure(text="Authentication Verified", text_color="#00e676", fg_color="#091b10")

        u = self.auth.user_data
        
        # User details card (Translucent Black & Crimson)
        info_frame = ctk.CTkFrame(self.container, fg_color="#131520", corner_radius=14, border_width=1, border_color="#380e15")
        info_frame.pack(padx=16, pady=12, fill="x")

        ctk.CTkLabel(info_frame, text=f"Welcome, {u.get('username')}", font=ctk.CTkFont(size=18, weight="bold"), text_color="#ff1744").pack(pady=(14, 4))
        ctk.CTkLabel(info_frame, text=f"Subscription: Level {u.get('level')} • Expiry: {u.get('expiry')}", font=ctk.CTkFont(size=11), text_color="#8a90a2").pack(pady=(0, 14))

        # Remote variable demo box
        var_frame = ctk.CTkFrame(self.container, fg_color="#131520", corner_radius=14, border_width=1, border_color="#380e15")
        var_frame.pack(padx=16, pady=6, fill="both", expand=True)

        ctk.CTkLabel(var_frame, text="Protected Cloud Assets", font=ctk.CTkFont(size=13, weight="bold"), text_color="#ffffff").pack(pady=(12, 4))
        
        self.var_output = ctk.CTkLabel(
            var_frame, text="Click below to fetch secure cloud variable...", 
            font=ctk.CTkFont(size=11), text_color="#ff5252", wraplength=320
        )
        self.var_output.pack(pady=12, padx=10)

        btn_fetch = ctk.CTkButton(
            var_frame, text="Fetch 'welcome_message'", height=36, 
            fg_color="#1f2230", hover_color="#2b2f42", corner_radius=8,
            command=self._fetch_var
        )
        btn_fetch.pack(pady=6)

        btn_logout = ctk.CTkButton(
            self.container, text="Sign Out", height=38, 
            fg_color="#d50000", hover_color="#9b0000", corner_radius=10,
            command=self._logout
        )
        btn_logout.pack(pady=(12, 14), padx=16, fill="x")

    def _fetch_var(self):
        val = self.auth.var("welcome_message")
        self.var_output.configure(text=f"Server Value:\n{val}", text_color="#00e676")

    def _logout(self):
        self.auth.session_id = None
        self.auth.user_data = None
        self.status_label.configure(text="Logged Out", text_color="#ff5252", fg_color="#14080b")
        self._show_tabs()
        self._async_init()

if __name__ == "__main__":
    app = SumXAuthApp()
    app.mainloop()
