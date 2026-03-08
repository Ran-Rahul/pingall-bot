from mininet.topo import Topo
from mininet.net import Mininet
from mininet.cli import CLI
from mininet.clean import cleanup
from mininet.node import OVSBridge
import time
import os

AGENT_DIR = os.path.dirname(os.path.abspath(__file__))
AGENT_PORT = 9999

class SimpleTopo(Topo):
    def build(self):
        h1 = self.addHost('h1')
        h2 = self.addHost('h2')
        h3 = self.addHost('h3')
        s1 = self.addSwitch('s1', cls=OVSBridge)
        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(h3, s1)

if __name__ == '__main__':
    cleanup()
    topo = SimpleTopo()
    net = Mininet(topo, controller=None, switch=OVSBridge)
    net.start()

    # Get all hosts and their IPs
    hosts = net.hosts
    print(f"\n*** Hosts: {[h.name for h in hosts]}")
    print(f"*** IPs: {[h.IP() for h in hosts]}")

    # Verify connectivity first
    print("\n*** Testing connectivity...")
    net.pingAll()

    # Build backup host list: all hosts except h1 (primary)
    primary = net.get('h1')
    backups = [h for h in hosts if h != primary]

    # Start backup listeners on all backup hosts
    print(f"\n*** Starting backup listeners on {[h.name for h in backups]}...")
    for h in backups:
        cmd = f'cd {AGENT_DIR} && python3 -u agent_backup.py {AGENT_PORT} > /tmp/{h.name}_backup.log 2>&1 &'
        h.cmd(cmd)
        print(f"    {h.name} ({h.IP()}) listening on port {AGENT_PORT}")

    time.sleep(1)  # Let listeners bind

    # Build backup targets string for primary
    backup_args = ' '.join(f'{h.IP()}:{AGENT_PORT}' for h in backups)

    # Start primary agent on h1
    print(f"\n*** Starting primary agent on {primary.name} ({primary.IP()})...")
    print(f"    Backup targets: {backup_args}")
    primary_cmd = f'cd {AGENT_DIR} && python3 -u agent_primary.py {backup_args} > /tmp/{primary.name}_primary.log 2>&1 &'
    primary.cmd(primary_cmd)

    print("\n*** Agent migration demo running!")
    print("*** View logs with:")
    for h in hosts:
        if h == primary:
            print(f"    {h.name}> cat /tmp/{h.name}_primary.log")
        else:
            print(f"    {h.name}> cat /tmp/{h.name}_backup.log")
    print("*** Or use: <host> tail -f /tmp/<host>_<role>.log")
    print()

    CLI(net)
    net.stop()