import socket
import rsa
import threading
import os
import sys
import time
from datetime import datetime

# ─── ANSI Color Codes ─────────────────────────────────────────────────────────

class C:
    RESET     = "\033[0m"
    BOLD      = "\033[1m"
    DIM       = "\033[2m"

    # Greens (matrix style)
    GREEN     = "\033[38;5;46m"
    GREEN2    = "\033[38;5;82m"
    DKGREEN   = "\033[38;5;22m"

    # Cyans
    CYAN      = "\033[38;5;51m"
    CYAN2     = "\033[38;5;87m"

    # Reds
    RED       = "\033[38;5;196m"
    DKRED     = "\033[38;5;124m"

    # Yellows
    YELLOW    = "\033[38;5;226m"
    AMBER     = "\033[38;5;214m"

    # Purples
    PURPLE    = "\033[38;5;135m"
    MAGENTA   = "\033[38;5;201m"

    # Grays
    GRAY      = "\033[38;5;244m"
    DKGRAY    = "\033[38;5;236m"
    WHITE     = "\033[38;5;255m"

    # Backgrounds
    BG_BLACK  = "\033[40m"
    BG_GREEN  = "\033[48;5;22m"
    BG_RED    = "\033[48;5;52m"
    BG_BLUE   = "\033[48;5;17m"
    BG_PURPLE = "\033[48;5;53m"

# ─── Utilities ────────────────────────────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def typewrite(text, delay=0.018, color=""):
    for ch in text:
        sys.stdout.write(color + ch + C.RESET)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def blink_text(text, color, times=3):
    for _ in range(times):
        sys.stdout.write(f"\r{color}{text}{C.RESET}")
        sys.stdout.flush()
        time.sleep(0.3)
        sys.stdout.write(f"\r{' ' * len(text)}")
        sys.stdout.flush()
        time.sleep(0.2)
    sys.stdout.write(f"\r{color}{text}{C.RESET}\n")
    sys.stdout.flush()

def divider(char="─", width=58, color=C.DKGREEN):
    print(f"{color}{char * width}{C.RESET}")

def timestamp():
    return datetime.now().strftime("%H:%M:%S")

def datestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ─── ASCII Banner ─────────────────────────────────────────────────────────────

BANNER = r"""
  ██████╗██╗██████╗ ██╗  ██╗███████╗██████╗
 ██╔════╝██║██╔══██╗██║  ██║██╔════╝██╔══██╗
 ██║     ██║██████╔╝███████║█████╗  ██████╔╝
 ██║     ██║██╔═══╝ ██╔══██║██╔══╝  ██╔══██╗
 ╚██████╗██║██║     ██║  ██║███████╗██║  ██║
  ╚═════╝╚═╝╚═╝     ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
"""

SUBTITLE = "  [ ENCRYPTED TERMINAL COMMUNICATION SYSTEM v2.0 ]"
NODE_TAG  = "  [ NODE: SERVER | PROTOCOL: TCP/IP | PORT: 9999  ]"

def print_banner(role="SERVER"):
    clear()
    print(f"{C.GREEN}{C.BOLD}{BANNER}{C.RESET}")
    typewrite(SUBTITLE, delay=0.012, color=C.CYAN)
    tag = f"  [ NODE: {role} | PROTOCOL: TCP/IP | PORT: 9999  ]"
    typewrite(tag, delay=0.012, color=C.GRAY)
    divider("═", 58, C.DKGREEN)
    print()

# ─── Caesar Cipher ───────────────────────────────────────────────────────────

def caesar_encrypt(text, shift):
    result = ""
    for ch in text:
        if ch.isalpha():
            base = ord('A') if ch.isupper() else ord('a')
            result += chr((ord(ch) - base + shift) % 26 + base)
        else:
            result += ch
    return result

def caesar_decrypt(text, shift):
    return caesar_encrypt(text, -shift)

# ─── Logging ─────────────────────────────────────────────────────────────────

LOG_FILE = "cipher_log.txt"

def log(line):
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

# ─── Styled message printer ───────────────────────────────────────────────────

def print_incoming(sender, plain, cipher, mode):
    ts = timestamp()
    print()
    divider("┄", 58, C.DKGRAY)
    print(f"  {C.AMBER}▼ INCOMING{C.RESET}  {C.GRAY}[{ts}]{C.RESET}  {C.PURPLE}FROM: {sender}{C.RESET}")
    print(f"  {C.GRAY}CIPHER  {C.RESET}{C.DKRED}[{mode}]{C.RESET}  {C.RED}{cipher}{C.RESET}")
    print(f"  {C.GRAY}PLAIN   {C.RESET}{C.GREEN}{C.BOLD}{plain}{C.RESET}")
    divider("┄", 58, C.DKGRAY)
    log(f"[{ts}] RECV | {mode} | FROM:{sender} | cipher: {cipher} | plain: {plain}")
    print(f"\n{C.CYAN}YOU ▶{C.RESET} ", end="", flush=True)

def print_sent(plain, cipher, mode):
    ts = timestamp()
    print(f"  {C.GRAY}CIPHER  {C.RESET}{C.DKRED}[{mode}]{C.RESET}  {C.RED}{cipher[:60]}{'...' if len(cipher)>60 else ''}{C.RESET}")
    log(f"[{ts}] SENT | {mode} | cipher: {cipher[:60]} | plain: {plain}")

def status(msg, color=C.CYAN):
    print(f"  {color}◈  {msg}{C.RESET}")

def success(msg):
    print(f"  {C.GREEN}✔  {msg}{C.RESET}")

def warn(msg):
    print(f"  {C.AMBER}⚠  {msg}{C.RESET}")

def error(msg):
    print(f"  {C.RED}✘  {msg}{C.RESET}")

# ─── Receive thread ───────────────────────────────────────────────────────────

def receive_messages(conn, mode, priv_key, caesar_shift):
    while True:
        try:
            data = conn.recv(4096)
            if not data:
                print(f"\n  {C.AMBER}⚡ Client disconnected from the grid.{C.RESET}")
                break

            if mode == "RSA":
                plain = rsa.decrypt(data, priv_key).decode()
                cipher_display = data.hex()[:48] + "..."
            else:
                cipher_display = data.decode()
                plain = caesar_decrypt(cipher_display, caesar_shift)

            print_incoming("CLIENT", plain, cipher_display, mode)

        except Exception as e:
            print(f"\n  {C.RED}✘ Link error: {e}{C.RESET}")
            break

# ─── Boot sequence ────────────────────────────────────────────────────────────

def boot_sequence():
    steps = [
        "Initializing secure socket layer...",
        "Loading cryptographic modules...",
        "Generating entropy pool...",
        "Configuring network interface...",
        "System ready.",
    ]
    for step in steps:
        sys.stdout.write(f"  {C.DKGREEN}>{C.RESET} {C.GRAY}{step}{C.RESET}")
        sys.stdout.flush()
        time.sleep(0.3)
        sys.stdout.write(f"  {C.GREEN} [OK]{C.RESET}\n")
        sys.stdout.flush()
    print()

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print_banner("SERVER")
    boot_sequence()

    divider("─", 58, C.DKGREEN)
    print(f"  {C.CYAN}{C.BOLD}SELECT ENCRYPTION PROTOCOL{C.RESET}")
    divider("─", 58, C.DKGREEN)
    print(f"  {C.YELLOW}[1]{C.RESET}  Caesar Cipher  {C.GRAY}(shift-based, classical){C.RESET}")
    print(f"  {C.YELLOW}[2]{C.RESET}  RSA Encryption {C.GRAY}(asymmetric, 1024-bit){C.RESET}")
    print()
    choice = input(f"  {C.CYAN}PROTOCOL ▶{C.RESET} ").strip()
    mode = "RSA" if choice == "2" else "Caesar"

    caesar_shift = 0
    pub_key = priv_key = None

    print()
    if mode == "Caesar":
        caesar_shift = int(input(f"  {C.CYAN}SHIFT KEY (1-25) ▶{C.RESET} ").strip())
        success(f"Caesar cipher armed | shift = {caesar_shift}")
    else:
        status("Generating RSA-1024 keypair...", C.PURPLE)
        pub_key, priv_key = rsa.newkeys(1024)
        success("RSA keypair generated.")

    print()
    divider("─", 58, C.DKGREEN)

    host = "0.0.0.0"
    port = 9999
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(1)

    blink_text("  ◈  AWAITING INCOMING CONNECTION ON PORT 9999...", C.AMBER)

    conn, addr = server.accept()
    success(f"Node connected: {C.CYAN}{addr[0]}:{addr[1]}{C.RESET}")

    if mode == "RSA":
        conn.send(pub_key.save_pkcs1())
        client_pub_data = conn.recv(4096)
        client_pub_key = rsa.PublicKey.load_pkcs1(client_pub_data)
        success("RSA key exchange complete.")
    else:
        client_pub_key = None

    conn.send(f"{mode}:{caesar_shift}".encode())

    print()
    divider("═", 58, C.GREEN)
    print(f"  {C.GREEN}{C.BOLD}◈  SECURE CHANNEL ESTABLISHED{C.RESET}")
    print(f"  {C.GRAY}Mode: {C.RESET}{C.PURPLE}{mode}{C.RESET}   {C.GRAY}Session: {C.RESET}{C.CYAN}{datestamp()}{C.RESET}")
    divider("═", 58, C.GREEN)
    print(f"\n  {C.GRAY}Type your message and press Enter.{C.RESET}")
    print(f"  {C.GRAY}Type {C.RESET}{C.RED}quit{C.RESET}{C.GRAY} to terminate the link.{C.RESET}\n")

    log(f"\n{'='*55}")
    log(f"SESSION | {datestamp()} | Mode: {mode} | Node: SERVER")
    log(f"{'='*55}")

    t = threading.Thread(
        target=receive_messages,
        args=(conn, mode, priv_key, caesar_shift),
        daemon=True
    )
    t.start()

    while True:
        try:
            print(f"{C.CYAN}YOU ▶{C.RESET} ", end="", flush=True)
            msg = input().strip()
            if not msg:
                continue
            if msg.lower() == "quit":
                conn.close()
                print()
                warn("Link terminated by local node.")
                break

            if mode == "RSA":
                encrypted = rsa.encrypt(msg.encode(), client_pub_key)
                cipher_display = encrypted.hex()[:48] + "..."
                conn.send(encrypted)
            else:
                cipher_text = caesar_encrypt(msg, caesar_shift)
                cipher_display = cipher_text
                conn.send(cipher_text.encode())

            print_sent(msg, cipher_display, mode)

        except KeyboardInterrupt:
            print()
            warn("Session interrupted.")
            break
        except Exception as e:
            error(f"Transmission error: {e}")
            break

    server.close()
    print()
    divider("═", 58, C.DKGREEN)
    log_path = os.path.abspath(LOG_FILE)
    success(f"Cipher log saved → {C.CYAN}{log_path}{C.RESET}")
    print(f"  {C.DKGREEN}Connection closed. Stay encrypted.{C.RESET}")
    divider("═", 58, C.DKGREEN)
    print()

if __name__ == "__main__":
    main()