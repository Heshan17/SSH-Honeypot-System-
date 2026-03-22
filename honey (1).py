import socket
import threading
import paramiko
from datetime import datetime
import tempfile
import os

# ================= CONFIGURATION =================
HOST = "0.0.0.0"
PORT = 2222
VALID_USER = "admin"
VALID_PASS = "kali123"
PROMPT = "$ "

# ================= HOST KEY =================
HOST_KEY = paramiko.RSAKey.generate(2048)

# ================= TEMP LOGGING =================
TEMP_LOG_DIR = tempfile.mkdtemp()
LOG_FILE_PATH = os.path.join(TEMP_LOG_DIR, "honeypot_logs.txt")

print(f"[+] Temporary log directory created at: {TEMP_LOG_DIR}")
print(f"[+] Log file will be written to: {LOG_FILE_PATH}")

# ================= SSH SERVER =================
class SSHHoneypotHandler(paramiko.ServerInterface):

    def __init__(self, client_ip):
        self.event = threading.Event()
        self.client_ip = client_ip

    def check_channel_request(self, kind, chanid):
        if kind == 'session':
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        return True

    def check_channel_shell_request(self, channel):
        return True

    def check_auth_password(self, username, password):

        log_entry = (
            f"\n🔐 Login Attempt\n"
            f"👤 Username: {username}\n"
            f"🔑 Password: {password}\n"
            f"🌐 IP: {self.client_ip}\n"
            f"⏱ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        )

        print(log_entry.strip())

        with open(LOG_FILE_PATH, 'a') as f:
            f.write(log_entry)

        if username == VALID_USER and password == VALID_PASS:
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED


# ================= SERVER =================
def start_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind((HOST, PORT))
    sock.listen(100)

    print(f"[+] Listening on {HOST}:{PORT}")

    while True:
        client, addr = sock.accept()
        print(f"[+] Connection from {addr[0]}")

        transport = paramiko.Transport(client)
        transport.add_server_key(HOST_KEY)

        server = SSHHoneypotHandler(addr[0])

        try:
            transport.start_server(server=server)
            chan = transport.accept(20)

            if chan is None:
                continue

            chan.send("Welcome to fake SSH server\n")
            chan.send(PROMPT)

            # 🔥 COMMAND CAPTURE LOOP
            while True:
                command = chan.recv(1024).decode('utf-8').strip()

                if not command:
                    continue

                print(f"[ATTACKER CMD] {command}")

                with open(LOG_FILE_PATH, 'a') as f:
                    f.write(f"[CMD] {command}\n")

                if command.lower() in ['exit', 'quit']:
                    chan.send("Bye!\n")
                    break

                # Fake responses
                if command == "ls":
                    chan.send("Documents  Downloads  secrets.txt\n")
                elif command == "pwd":
                    chan.send("/home/admin\n")
                elif command == "whoami":
                    chan.send("admin\n")
                elif command.startswith("cd"):
                    chan.send("Directory changed\n")
                else:
                    chan.send(f"{command}: command not found\n")

                chan.send(PROMPT)

        except Exception as e:
            print(f"[!] Error: {e}")
        finally:
            transport.close()


if __name__ == "__main__":
    start_server()
