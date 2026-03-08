import socket
import pickle
import sys
import threading
import time
import os
from agent_primary import Agent

def detect_failure_and_migrate(agent):
    """Same migration logic so backup can chain-migrate to the next backup."""
    time.sleep(5)
    print("Simulated failure on backup! Migrating to next backup...")

    agent.running = False
    time.sleep(0.5)

    while agent.current_backup_index < len(agent.backup_hosts):
        backup_host, backup_port = agent.backup_hosts[agent.current_backup_index]
        try:
            with agent.lock:
                serialized = pickle.dumps(agent)
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((backup_host, backup_port))
                s.sendall(serialized)
            print(f"Migrated to {backup_host}:{backup_port}!")
            os._exit(0)
        except Exception as e:
            print(f"Failed to migrate to {backup_host}: {e}. Trying next...")
            agent.current_backup_index += 1
    print("No more backups available! Agent stopping.")
    os._exit(1)

def start_listener(port=9998):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(('', port))
        s.listen()
        print(f"Backup listener started on port {port}")
        conn, addr = s.accept()
        with conn:
            data = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
        agent = pickle.loads(data)
        print(f"Received migration from {addr}. Resuming agent with state: {agent.state}")

        # Prepare agent for running on this backup
        agent.running = True
        if agent.current_backup_index < len(agent.backup_hosts) - 1:
            agent.current_backup_index += 1

        # Start chain-migration thread so this backup can also migrate
        migration_thread = threading.Thread(target=detect_failure_and_migrate, args=(agent,), daemon=True)
        migration_thread.start()
        agent.run()

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9998
    start_listener(port)