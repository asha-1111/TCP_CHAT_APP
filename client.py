import socket
import threading
import sys

PORT = 5050

def recv_loop(sock):
    while True:
        try:
            data = sock.recv(4096)
            if not data:
                print("\n[CLIENT] Disconnected from server.")
                break
            print(data.decode("utf-8"), end="", flush=True)
        except:
            break

def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <SERVER_IP>")
        print("Example: python client.py 127.0.0.1")
        return

    server_ip = sys.argv[1]

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((server_ip, PORT))

    #  First, read the server prompt for name (blocking read)
    try:
        prompt = sock.recv(4096).decode("utf-8")
        print(prompt, end="", flush=True)   # should print: Enter your name:
    except:
        print("[CLIENT] Could not receive prompt from server.")
        sock.close()
        return

    #  Send name
    name = input().strip()
    while not name:
        print("Name cannot be empty. Enter your name: ", end="", flush=True)
        name = input().strip()

    sock.sendall((name + "\n").encode("utf-8"))

    #  Start receiver thread for rest messages (welcome, commands, chat)
    t = threading.Thread(target=recv_loop, args=(sock,), daemon=True)
    t.start()

    #  Chat input loop
    try:
        while True:
            msg = input()
            sock.sendall((msg + "\n").encode("utf-8"))
            if msg.lower() == "/quit":
                break
    except KeyboardInterrupt:
        try:
            sock.sendall(b"/quit\n")
        except:
            pass
    finally:
        sock.close()

if __name__ == "__main__":
    main()