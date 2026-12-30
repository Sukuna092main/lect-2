import sys
from node import hash_id, rpc

if len(sys.argv) < 3:
    print("Commands:\n  register <bootPort> <name> <host> <port>\n  lookup <bootPort> <name>\n  send <bootPort> <name> <from> <text>\n  fingers <port>")
    sys.exit(1)

cmd, boot_port = sys.argv[1], int(sys.argv[2])

if cmd == "register":
    name, host, port = sys.argv[3], sys.argv[4], int(sys.argv[5])
    res = rpc("127.0.0.1", boot_port, {"type": "REGISTER", "name": name, "addr": {"host": host, "port": port}})
    print(f'Registered "{name}" (key={hash_id(name)}) -> {host}:{port}', res)
elif cmd == "lookup":
    name = sys.argv[3]
    res = rpc("127.0.0.1", boot_port, {"type": "LOOKUP", "name": name})
    print(f'Lookup "{name}" (key={hash_id(name)}):', res)
elif cmd == "send":
    name, sender, text = sys.argv[3], sys.argv[4], sys.argv[5]
    found = rpc("127.0.0.1", boot_port, {"type": "LOOKUP", "name": name})
    if not found.get("addr"):
        sys.exit(f'"{name}" not found in DHT')
    addr = found["addr"]
    res = rpc(addr["host"], addr["port"], {"type": "MSG", "from": sender, "text": text})
    hops = " -> ".join(map(str, found["hops"]))
    print(f"Resolved via hops [{hops}] -> {addr['host']}:{addr['port']}", res)
elif cmd == "fingers":
    for row in rpc("127.0.0.1", boot_port, {"type": "FINGERS"})["fingers"]:
        print(f"finger[{row['i']}] start={row['start']:2d} -> Node {row['node']}")