import socket
import threading
from datetime import datetime

HOST = "0.0.0.0"
PORT = 5050

clients = {}        
name_to_conn = {}     
lock = threading.Lock()

def now():
    return datetime.now().strftime("%H:%M:%S")

def safe_send(conn, text: str):
    try:
        conn.sendall(text.encode("utf-8"))
        return True
    except:
        return False

def broadcast(text: str, sender_conn=None):
    with lock:
        dead = []
        for conn in list(clients.keys()):
            if conn == sender_conn:
                continue
            if not safe_send(conn, text):
                dead.append(conn)
        for d in dead:
            remove_client(d)

def remove_client(conn):
    name = clients.get(conn)
    if name:
        name_to_conn.pop(name, None)
    clients.pop(conn, None)
    try:
        conn.close()
    except:
        pass

def list_users():
    with lock:
        return ", ".join(sorted(name_to_conn.keys())) if name_to_conn else "(no users)"

def handle_client(conn, addr):
    name = None
    try:
        # ✅ Keep asking until non-empty name is provided
        safe_send(conn, "Enter your name: ")
        while True:
            raw = conn.recv(1024)
            if not raw:
                conn.close()
                return
            name_try = raw.decode("utf-8").strip()
            if name_try:
                name = name_try
                break
            safe_send(conn, "Name cannot be empty. Enter your name: ")

        #  unique name
        with lock:
            base = name
            i = 1
            while name in name_to_conn:
                i += 1
                name = f"{base}_{i}"
            clients[conn] = name
            name_to_conn[name] = conn

        safe_send(conn, f"[{now()}][SERVER] Welcome, {name}!\n")
        safe_send(conn, "[SERVER] Commands: /users, /pm <name> <msg>, /quit\n\n")

        join_msg = f"[{now()}][SERVER] {name} joined the chat.\n"
        print(join_msg.strip())
        broadcast(join_msg, sender_conn=conn)

        while True:
            data = conn.recv(4096)
            if not data:
                break

            msg = data.decode("utf-8").rstrip()
            if not msg:
                continue

            if msg.lower() == "/quit":
                safe_send(conn, f"[{now()}][SERVER] Bye!\n")
                break

            if msg.lower() == "/users":
                safe_send(conn, f"[{now()}][SERVER] Online: {list_users()}\n")
                continue

            if msg.lower().startswith("/pm "):
                parts = msg.split(" ", 2)
                if len(parts) < 3:
                    safe_send(conn, f"[{now()}][SERVER] Usage: /pm <name> <message>\n")
                    continue
                target_name = parts[1].strip()
                private_msg = parts[2].strip()

                with lock:
                    target_conn = name_to_conn.get(target_name)

                if not target_conn:
                    safe_send(conn, f"[{now()}][SERVER] User '{target_name}' not found.\n")
                    continue

                safe_send(target_conn, f"[{now()}][PM] {name}: {private_msg}\n")
                safe_send(conn, f"[{now()}][PM to {target_name}] {private_msg}\n")
                continue

            out = f"[{now()}] {name}: {msg}\n"
            print(out.strip())
            broadcast(out, sender_conn=conn)

    except Exception as e:
        print(f"[ERROR] {addr} -> {e}")
    finally:
        with lock:
            remove_client(conn)

        if name:
            left_msg = f"[{now()}][SERVER] {name} left the chat.\n"
            print(left_msg.strip())
            broadcast(left_msg)

def main():
    print(f"[SERVER] TCP Chat Server running on {HOST}:{PORT}")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(50)

    try:
        while True:
            conn, addr = s.accept()
            print(f"[SERVER] Connection from {addr}")
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
    finally:
        s.close()

if __name__ == "__main__":
    main()