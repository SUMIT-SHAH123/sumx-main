import os
import sys
import time

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from sdk.python.sumx_auth import SUM X

# Color codes for terminal
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
ORANGE = "\033[38;5;208m"
BOLD = "\033[1m"
RESET = "\033[0m"

def print_banner():
    os.system('cls' if os.name == 'nt' else 'clear')
    print(f"""{ORANGE}{BOLD}
    ████████╗ ██████╗ ██╗   ██╗██╗ ██████╗     █████╗ ██╗   ██╗████████╗██╗  ██╗
    ╚══██╔══╝██╔═══██╗██║   ██║██║██╔════╝    ██╔══██╗██║   ██║╚══██╔══╝██║  ██║
       ██║   ██║   ██║██║   ██║██║██║         ███████║██║   ██║   ██║   ███████║
       ██║   ██║   ██║╚██╗ ██╔╝██║██║         ██╔══██║██║   ██║   ██║   ██╔══██║
       ██║   ╚██████╔╝ ╚████╔╝ ██║╚██████╗    ██║  ██║╚██████╔╝   ██║   ██║  ██║
       ╚═╝    ╚═════╝   ╚═══╝  ╚═╝ ╚═════╝    ╚═╝  ╚═╝ ╚═════╝    ╚═╝   ╚═╝  ╚═╝
                {CYAN}☣️ Next-Gen Software Licensing & Protection Client ☣️{RESET}
    """)

def main():
    print_banner()

    # Configure client matching demo app
    app = SUM X(
        name="PANEL",
        app_id="32CUFGiBFU",
        secret="",  # Optional if client public handshake is used
        version="1.0",
        api_url="http://127.0.0.1:5000/api/v1"
    )

    print(f"{CYAN}[*] Connecting to SUM X Xiter Auth Server (127.0.0.1:5000)...{RESET}")
    init_res = app.init()

    if not init_res.get("success"):
        print(f"{RED}[-] Init Error: {init_res.get('message')}{RESET}")
        input("\nPress Enter to exit...")
        return

    print(f"{GREEN}[+] Connected to {init_res.get('app_name')} (v{init_res.get('app_version')}){RESET}")
    print(f"{YELLOW}[*] Hardware ID (HWID): {app.hwid[:24]}...{RESET}\n")

    while True:
        print(f"{BOLD}Choose Authentication Method:{RESET}")
        print(f" {ORANGE}1.{RESET} Login (Username & Password)")
        print(f" {ORANGE}2.{RESET} Register (Username, Password & License Key)")
        print(f" {ORANGE}3.{RESET} License Key Only (Direct Key Login)")
        print(f" {ORANGE}4.{RESET} Exit")
        
        choice = input(f"\n{BOLD}Select option (1-4): {RESET}").strip()

        if choice == "1":
            user = input("Username: ").strip()
            pwd = input("Password: ").strip()
            res = app.login(user, pwd)
            if res.get("success"):
                authenticated_menu(app)
                break
            else:
                print(f"{RED}[-] Login Failed: {res.get('message')}{RESET}\n")

        elif choice == "2":
            user = input("Choose Username: ").strip()
            pwd = input("Choose Password: ").strip()
            key = input("Enter License Key: ").strip()
            res = app.register(user, pwd, key)
            if res.get("success"):
                print(f"{GREEN}[+] Registration Successful!{RESET}")
                authenticated_menu(app)
                break
            else:
                print(f"{RED}[-] Registration Failed: {res.get('message')}{RESET}\n")

        elif choice == "3":
            key = input("Enter License Key: ").strip()
            res = app.license(key)
            if res.get("success"):
                authenticated_menu(app)
                break
            else:
                print(f"{RED}[-] License Failed: {res.get('message')}{RESET}\n")

        elif choice == "4":
            print(f"{CYAN}Exiting SUM X Xiter Auth client. Goodbye!{RESET}")
            break
        else:
            print(f"{RED}Invalid option selected.{RESET}\n")


def authenticated_menu(app: SUM X):  # SUM X is the SDK class (alias for SumXAuth)
    print_banner()
    user = app.user_data
    print(f"{GREEN}{BOLD}══════════════════════════════════════════════════════════{RESET}")
    print(f"  {GREEN}✔ AUTHENTICATED SUCCESSFULLY{RESET}")
    print(f"  {BOLD}Username:{RESET} {user.get('username')}")
    print(f"  {BOLD}Subscription Level:{RESET} Level {user.get('level')}")
    print(f"  {BOLD}Expiry Date:{RESET} {user.get('expiry')}")
    print(f"{GREEN}{BOLD}══════════════════════════════════════════════════════════{RESET}\n")

    # Send an audit log
    app.log("User opened authenticated dashboard menu.")

    while True:
        print(f"{BOLD}Protected Member Actions:{RESET}")
        print(f" {ORANGE}1.{RESET} Fetch Remote Variable 'welcome_message'")
        print(f" {ORANGE}2.{RESET} Fetch Remote Game Offset 'game_offset_viewmatrix'")
        print(f" {ORANGE}3.{RESET} Check Heartbeat / Session Status")
        print(f" {ORANGE}4.{RESET} Upgrade Subscription with Key")
        print(f" {ORANGE}5.{RESET} Logout & Exit")

        choice = input(f"\n{BOLD}Select action (1-5): {RESET}").strip()

        if choice == "1":
            val = app.var("welcome_message")
            print(f"\n{CYAN}[Server Var 'welcome_message']:{RESET} {val}\n")
        elif choice == "2":
            val = app.var("game_offset_viewmatrix")
            print(f"\n{CYAN}[Server Var 'game_offset_viewmatrix']:{RESET} {val}\n")
        elif choice == "3":
            check_res = app.check()
            print(f"\n{GREEN}[Heartbeat Check]:{RESET} {check_res}\n")
        elif choice == "4":
            new_key = input("Enter Upgrade License Key: ").strip()
            up_res = app.upgrade(user.get("username"), new_key)
            if up_res.get("success"):
                print(f"{GREEN}[+] Upgraded! New Expiry: {up_res['info']['expiry']}{RESET}\n")
            else:
                print(f"{RED}[-] Upgrade Failed: {up_res.get('message')}{RESET}\n")
        elif choice == "5":
            print(f"\n{CYAN}Session ended. Exiting...{RESET}")
            break

if __name__ == "__main__":
    main()
