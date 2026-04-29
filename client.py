import socket
import rsa
import threading
import os
from datetime import datetime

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

LOG_FILE = "chat_log.txt"

def log(line):
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

def timestamp():
    return datetime.now().strftime("%H:%M:%S")

# ─── Display helpers ──────────────────────────────────────────────────────────

def print_banner():
    print("=" * 55)
    print("       ENCRYPTED CHAT — CLIENT")
    print("=" * 55)

def print_msg(sender, plain, cipher, mode):
    ts = timestamp()
    print(f"\n[{ts}] {sender}:")
    print(f"  Encrypted ({mode}) : {cipher}")
    print(f"  Decrypted          : {plain}")
    log(f"[{ts}] {sender} | {mode} | cipher: {cipher} | plain: {plain}")

# ─── Receive thread ───────────────────────────────────────────────────────────

def receive_messages(sock, mode, priv_key, caesar_shift):
    while True:
        try:
            data = sock.recv(4096)
            if not data:
                print("\n[!] Server disconnected.")
                break

            cipher_text = data.decode() if mode == "Caesar" else data.hex()[:40] + "..."

            if mode == "RSA":
                plain = rsa.decrypt(data, priv_key).decode()
            else:
                plain = caesar_decrypt(data.decode(), caesar_shift)

            print_msg("Server", plain, cipher_text, mode)
            print("You: ", end="", flush=True)

        except Exception as e:
            print(f"\n[!] Receive error: {e}")
            break

# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    print_banner()

    host = "127.0.0.1"
    port = 9999

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print(f"\n[+] Connecting to server at {host}:{port}...")
    sock.connect((host, port))
    print("[+] Connected!")

    # RSA key exchange (if server chose RSA)
    # First receive server's public key attempt or mode string
    # We need to figure out mode before key exchange
    # Server sends pub key first if RSA, so try to detect

    # Receive mode info — but RSA key exchange happens before this
    # So: server sends pub key (if RSA), client sends pub key back, then mode string

    # Strategy: receive first packet — if it starts with b'-----' it's an RSA key
    first_packet = sock.recv(4096)

    pub_key = priv_key = None
    server_pub_key = None
    mode = "Caesar"
    caesar_shift = 0

    if first_packet.startswith(b"-----"):
        # RSA mode — this is server's public key
        mode = "RSA"
        server_pub_key = rsa.PublicKey.load_pkcs1(first_packet)

        # Generate our own RSA keys
        print("[+] Generating RSA keys (1024-bit)... ", end="", flush=True)
        pub_key, priv_key = rsa.newkeys(1024)
        print("Done.")

        # Send our public key to server
        sock.send(pub_key.save_pkcs1())
        print("[+] RSA key exchange complete.")

        # Now receive mode string
        mode_data = sock.recv(1024).decode()
        # mode_data will be "RSA:0"
    else:
        # Caesar mode — first packet is mode string directly
        mode_data = first_packet.decode()

    # Parse mode string "Caesar:13" or "RSA:0"
    parts = mode_data.split(":")
    mode = parts[0]
    caesar_shift = int(parts[1]) if len(parts) > 1 else 0

    print(f"[+] Encryption mode: {mode}")
    if mode == "Caesar":
        print(f"[+] Caesar shift key: {caesar_shift}")

    print("\n" + "=" * 55)
    print(" Chat started. Type your message and press Enter.")
    print(" Type 'quit' to exit.")
    print("=" * 55 + "\n")

    log(f"\n{'='*50}")
    log(f"Session started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Mode: {mode}")
    log(f"{'='*50}")

    # Start receive thread
    t = threading.Thread(target=receive_messages, args=(sock, mode, priv_key, caesar_shift), daemon=True)
    t.start()

    # Send loop
    while True:
        try:
            msg = input("You: ").strip()
            if not msg:
                continue
            if msg.lower() == "quit":
                sock.close()
                print("[+] Disconnected.")
                break

            ts = timestamp()

            if mode == "RSA":
                encrypted = rsa.encrypt(msg.encode(), server_pub_key)
                cipher_display = encrypted.hex()[:40] + "..."
                sock.send(encrypted)
            else:
                cipher_text = caesar_encrypt(msg, caesar_shift)
                cipher_display = cipher_text
                sock.send(cipher_text.encode())

            print(f"  Sent encrypted ({mode}): {cipher_display}")
            log(f"[{ts}] Client | {mode} | cipher: {cipher_display} | plain: {msg}")

        except KeyboardInterrupt:
            print("\n[+] Exiting.")
            break
        except Exception as e:
            print(f"[!] Send error: {e}")
            break

    sock.close()
    print(f"\n[+] Chat log saved to: {os.path.abspath(LOG_FILE)}")

if __name__ == "__main__":
    main()
