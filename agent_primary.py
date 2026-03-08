import socket
import pickle
import time
import threading
import sys
import os

class Agent:
    def __init__(self, state=0, backup_hosts=None):
        self.state = state  # Persistent state (e.g., counter)
        self.backup_hosts = backup_hosts or [('127.0.0.1', 9998), ('127.0.0.1', 9997)]  # Localhost backup ports
        self.current_backup_index = 0
        self.running = True
        self.lock = threading.Lock()

    def __getstate__(self):
        """Exclude lock from pickling."""
        state = self.__dict__.copy()
        del state['lock']
        return state

    def __setstate__(self, state):
        """Recreate lock after unpickling."""
        self.__dict__.update(state)
        self.lock = threading.Lock()

    def run(self):
        while self.running:
            with self.lock:
                print(f"Agent alive on {socket.gethostname()} with state: {self.state}")
                self.state += 1
            time.sleep(2)  # Simulate work; reduce for faster demo

def detect_failure_and_migrate(agent):
    # Simulate failure after 5 seconds for demo; in real: check network with socket.connect_ex
    time.sleep(5)
    print("Simulated failure detected! Migrating...")

    # Stop the agent loop before serializing
    agent.running = False
    time.sleep(0.5)  # Let the run loop exit cleanly

    # Try each backup with retries
    with agent.lock:
        serialized = pickle.dumps(agent)

    while agent.current_backup_index < len(agent.backup_hosts):
        backup_host, backup_port = agent.backup_hosts[agent.current_backup_index]
        for attempt in range(3):  # Retry up to 3 times per backup
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(5)
                    s.connect((backup_host, backup_port))
                    s.sendall(serialized)
                print(f"Migrated to {backup_host}:{backup_port}!")
                os._exit(0)
            except Exception as e:
                print(f"Attempt {attempt+1}/3 failed for {backup_host}:{backup_port}: {e}")
                time.sleep(2)
        print(f"Giving up on {backup_host}:{backup_port}. Trying next...")
        agent.current_backup_index += 1
    print("No backups available! Agent stopping.")
    os._exit(1)

if __name__ == "__main__":
    # Usage: python3 agent_primary.py [host1:port1 host2:port2 ...]
    # Default: localhost with ports 9998,9997
    # Mininet: python3 agent_primary.py 10.0.0.2:9999 10.0.0.3:9999
    if len(sys.argv) > 1:
        backup_hosts = []
        for arg in sys.argv[1:]:
            host, port = arg.rsplit(':', 1)
            backup_hosts.append((host, int(port)))
    else:
        backup_hosts = [('127.0.0.1', 9998), ('127.0.0.1', 9997)]

    agent = Agent(backup_hosts=backup_hosts)
    migration_thread = threading.Thread(target=detect_failure_and_migrate, args=(agent,))
    migration_thread.start()
    agent.run()
    # After run() exits (running=False), wait for migration to complete
    migration_thread.join()
    migration_thread.join()