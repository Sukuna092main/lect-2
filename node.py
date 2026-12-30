import hashlib
import json
import socket
import sys
import threading

M = 6
RING = 1 << M


def hash_id(name: str) -> int:
    return hashlib.sha1(str(name).encode()).digest()[0] % RING


def in_range(x: int, a: int, b: int, inc_end: bool = False) -> bool:
    if a == b:
        return True
    if a < b:
        return (a < x <= b) if inc_end else (a < x < b)
    return (x > a or x <= b) if inc_end else (x > a or x < b)


def rpc(host: str, port: int, msg: dict, timeout: float = 3.0) -> dict:
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.sendall((json.dumps(msg) + "\n").encode())
        line = sock.makefile("r", encoding="utf-8").readline()
        return json.loads(line)


class ChordNode:
    def __init__(self, node_id: int, port: int, host: str = "127.0.0.1", seed=None):
        self.id = node_id % RING
        self.host = host
        self.port = port
        self.self_info = {"id": self.id, "host": host, "port": port}
        # Note: full peer list is synced via seed (O(N) membership); large rings use periodic Chord stabilization.
        self.peers = {self.id: self.self_info}
        self.fingers = []
        self.store = {}  # flatName -> {"host": ..., "port": ...}
        self.received = []
        self.lock = threading.Lock()
        self._stop = threading.Event()
        self._rebuild_fingers()

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.listen()
        self.sock.settimeout(0.2)
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

        if seed:
            res = rpc(seed[0], seed[1], {"type": "JOIN", "node": self.self_info})
            self._merge_peers(res.get("peers", []))

    def _sorted_peers(self):
        return sorted(self.peers.values(), key=lambda p: p["id"])

    def _successor_of(self, target_id: int, plist):
        return next((p for p in plist if p["id"] >= target_id), plist[0])

    def _predecessor_of(self, node_id: int, plist):
        idx = next(i for i, p in enumerate(plist) if p["id"] == node_id)
        return plist[(idx - 1) % len(plist)]

    def _rebuild_fingers(self):
        plist = self._sorted_peers()
        self.fingers = [
            self._successor_of((self.id + (1 << i)) % RING, plist) for i in range(M)
        ]

    def _merge_peers(self, plist):
        with self.lock:
            changed = False
            for p in plist:
                if p["id"] not in self.peers:
                    self.peers[p["id"]] = p
                    changed = True
            if changed:
                self._rebuild_fingers()

    def _next_hop_for(self, key_id: int):
        for i in range(M - 1, -1, -1):
            f = self.fingers[i]
            if f["id"] != self.id and in_range(f["id"], self.id, key_id, False):
                return f
        plist = self._sorted_peers()
        idx = next(i for i, p in enumerate(plist) if p["id"] == self.id)
        return plist[(idx + 1) % len(plist)]

    def _route(self, msg: dict) -> dict:
        hops = list(msg.get("hops", [])) + [self.id]
        dead = list(msg.get("dead", []))
        if len(hops) > RING:
            return {"ok": False, "error": "ROUTING_LOOP", "hops": hops}

        if dead:
            with self.lock:
                if any(self.peers.pop(d, None) for d in dead):
                    self._rebuild_fingers()

        key_id = msg["keyId"]
        while True:
            replica_target = None
            with self.lock:
                plist = self._sorted_peers()
                pred = self._predecessor_of(self.id, plist)
                is_owner = len(plist) == 1 or in_range(key_id, pred["id"], self.id, True)
                if is_owner:
                    if msg["type"] == "REGISTER":
                        self.store[msg["name"]] = msg["addr"]
                        idx = next(i for i, p in enumerate(plist) if p["id"] == self.id)
                        succ = plist[(idx + 1) % len(plist)]
                        if succ["id"] != self.id:
                            replica_target = succ
                    else:
                        return {"ok": True, "addr": self.store.get(msg["name"]), "owner": self.id, "hops": hops}
                else:
                    nxt = self._next_hop_for(key_id)

            if is_owner:
                if replica_target:
                    try:
                        rpc(replica_target["host"], replica_target["port"],
                            {"type": "REPLICA", "name": msg["name"], "addr": msg["addr"]})
                    except OSError:
                        pass
                return {"ok": True, "owner": self.id, "hops": hops}

            if nxt["id"] == self.id:
                with self.lock:
                    return {"ok": True, "addr": self.store.get(msg["name"]), "owner": self.id, "hops": hops}

            try:
                return rpc(nxt["host"], nxt["port"], {**msg, "hops": hops, "dead": dead}, timeout=0.3)
            except OSError:
                # Fault tolerance: peer chết -> xóa, dựng lại finger table và thử lại
                dead.append(nxt["id"])
                with self.lock:
                    self.peers.pop(nxt["id"], None)
                    self._rebuild_fingers()

    def _handle(self, msg: dict) -> dict:
        t = msg.get("type")
        if t == "JOIN":
            self._merge_peers([msg["node"]])
            with self.lock:
                all_peers = self._sorted_peers()
            for p in all_peers:
                if p["id"] not in (self.id, msg["node"]["id"]):
                    try:
                        rpc(p["host"], p["port"], {"type": "SYNC_PEERS", "peers": all_peers})
                    except OSError:
                        pass
            return {"ok": True, "peers": all_peers}
        if t == "SYNC_PEERS":
            self._merge_peers(msg["peers"])
            return {"ok": True}
        if t == "REPLICA":
            with self.lock:
                self.store[msg["name"]] = msg["addr"]
            return {"ok": True}
        if t in ("REGISTER", "LOOKUP"):
            msg["keyId"] = msg.get("keyId", hash_id(msg["name"]))
            return self._route(msg)
        if t == "MSG":
            self.received.append(msg)
            print(f'[Node {self.id} :{self.port}] MSG from "{msg["from"]}": {msg["text"]}')
            return {"ok": True, "deliveredTo": self.id}
        if t == "FINGERS":
            with self.lock:
                ft = [{"i": i, "start": (self.id + (1 << i)) % RING, "node": f["id"]}
                      for i, f in enumerate(self.fingers)]
            return {"ok": True, "id": self.id, "fingers": ft}
        return {"ok": False, "error": "UNKNOWN_TYPE"}

    def _handle_conn(self, conn: socket.socket):
        with conn:
            line = conn.makefile("r", encoding="utf-8").readline()
            if not line:
                return
            res = self._handle(json.loads(line))
            conn.sendall((json.dumps(res) + "\n").encode())

    def _serve(self):
        while not self._stop.is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle_conn, args=(conn,), daemon=True).start()

    def close(self):
        self._stop.set()
        self.sock.close()
        self._thread.join(timeout=1.0)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python node.py <id 0..63> <port> [seedPort]")
        sys.exit(1)
    nid, port = int(sys.argv[1]), int(sys.argv[2])
    seed = ("127.0.0.1", int(sys.argv[3])) if len(sys.argv) > 3 else None
    node = ChordNode(nid, port, seed=seed)
    print(f"DHT Node {nid} listening on 127.0.0.1:{port}" + (f" (joined via :{seed[1]})" if seed else ""))
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        node.close()