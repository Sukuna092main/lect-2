"""
Lecture 02 Lab:
  - RPC Client-Server Marshaling Stub over TCP Sockets (rpc-server / rpc-client)
  - Hierarchical DNS Zone Configuration (A, NS, CNAME) & Iterative/Recursive Resolver (dns-query)
"""

import argparse
import json
import socket
import socketserver
import struct
import sys

HOST = "127.0.0.1"
DEFAULT_PORT = 4500

# ============================================================================
# PART A: RPC CLIENT-SERVER MARSHALING STUB (LENGTH-PREFIXED JSON-RPC OVER TCP)
# ============================================================================

RPC_IDL = {
    "add": {"params": (int, int), "return": int},
    "multiply": {"params": (int, int), "return": int},
    "divide": {"params": ((int, float), (int, float)), "return": float},
}


def marshal_frame(message: dict) -> bytes:
    """Serialize a dict to a 4-byte big-endian length-prefixed UTF-8 JSON wire frame."""
    body = json.dumps(message, separators=(",", ":")).encode("utf-8")
    return struct.pack("!I", len(body)) + body


def unmarshal_frame(sock: socket.socket) -> dict:
    """Read a length-prefixed wire frame from a TCP socket and deserialize it."""
    header = _recv_exact(sock, 4)
    (length,) = struct.unpack("!I", header)
    body = _recv_exact(sock, length)
    return json.loads(body.decode("utf-8"))


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Unexpected EOF on RPC socket")
        buf.extend(chunk)
    return bytes(buf)


class CalculatorServiceImpl:
    """Remote service implementation hosted on the RPC server."""

    def add(self, a: int, b: int) -> int:
        return a + b

    def multiply(self, a: int, b: int) -> int:
        return a * b

    def divide(self, a: float, b: float) -> float:
        if b == 0:
            raise ZeroDivisionError("Division by zero is not allowed")
        return a / b


class CalculatorServerSkeleton:
    """Server stub (skeleton): unmarshals calls, validates IDL types, dispatches, marshals replies."""

    def __init__(self, impl: CalculatorServiceImpl):
        self.impl = impl

    def dispatch(self, request: dict) -> dict:
        call_id = request.get("call_id")
        proc = request.get("procedure")
        args = request.get("args", [])
        print(f"[RPC_SERVER_STUB] Unmarshaled call_id={call_id} -> {proc}{tuple(args)}", flush=True)

        if proc not in RPC_IDL:
            return {"call_id": call_id, "ok": False, "error": f"Unknown procedure '{proc}'"}

        expected_types = RPC_IDL[proc]["params"]
        if len(args) != len(expected_types):
            return {"call_id": call_id, "ok": False, "error": f"{proc} expects {len(expected_types)} args, got {len(args)}"}
        for idx, (val, typ) in enumerate(zip(args, expected_types)):
            if isinstance(val, bool) or not isinstance(val, typ):
                return {"call_id": call_id, "ok": False, "error": f"Arg {idx} type mismatch for {proc}"}

        try:
            result = getattr(self.impl, proc)(*args)
            print(f"[RPC_SERVER_STUB] Executed {proc}{tuple(args)} = {result} -> Marshaling response", flush=True)
            return {"call_id": call_id, "ok": True, "result": result}
        except Exception as exc:
            print(f"[RPC_SERVER_STUB] Error in {proc}{tuple(args)}: {exc}", flush=True)
            return {"call_id": call_id, "ok": False, "error": str(exc)}


class RpcTcpServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


class CalculatorClientStub:
    """Client stub: hides TCP socket transport and wire marshaling behind local Python methods."""

    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self._call_id = 0

    def invoke(self, procedure: str, *args):
        self._call_id += 1
        req = {"call_id": self._call_id, "procedure": procedure, "args": list(args)}
        frame = marshal_frame(req)
        print(f"[RPC_CLIENT_STUB] Marshaled {procedure}{args} ({len(frame)}B frame) -> {self.host}:{self.port}")
        with socket.create_connection((self.host, self.port), timeout=3.0) as sock:
            sock.sendall(frame)
            resp = unmarshal_frame(sock)
        if not resp.get("ok"):
            raise RuntimeError(f"RPC Error (call_id={resp.get('call_id')}): {resp.get('error')}")
        print(f"[RPC_CLIENT_STUB] Unmarshaled reply call_id={resp['call_id']} -> {resp['result']}")
        return resp["result"]


def run_rpc_server(port: int):
    skeleton = CalculatorServerSkeleton(CalculatorServiceImpl())

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            req = unmarshal_frame(self.request)
            resp = skeleton.dispatch(req)
            self.request.sendall(marshal_frame(resp))

    with RpcTcpServer((HOST, port), Handler) as srv:
        print(f"[RPC_SERVER] Listening on {HOST}:{port} (procedures: {list(RPC_IDL)})", flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


# ============================================================================
# PART B: HIERARCHICAL DNS ZONE CONFIG (A, NS, CNAME) & RESOLUTION TRACE
# ============================================================================

DNS_ZONES = {
    "root-ns (.)": {
        "zone": ".",
        "records": [
            {"name": "vn.", "type": "NS", "value": "tld-vn-ns (.vn)", "ttl": 86400},
            {"name": "com.", "type": "NS", "value": "tld-com-ns (.com)", "ttl": 86400},
        ],
    },
    "tld-vn-ns (.vn)": {
        "zone": "vn.",
        "records": [
            {"name": "ptithcm.edu.vn.", "type": "NS", "value": "auth-ptithcm-ns (ptithcm.edu.vn)", "ttl": 3600},
        ],
    },
    "auth-ptithcm-ns (ptithcm.edu.vn)": {
        "zone": "ptithcm.edu.vn.",
        "records": [
            {"name": "www.ptithcm.edu.vn.", "type": "CNAME", "value": "web01.ptithcm.edu.vn.", "ttl": 300},
            {"name": "web01.ptithcm.edu.vn.", "type": "A", "value": "103.200.23.10", "ttl": 300},
            {"name": "api.ptithcm.edu.vn.", "type": "A", "value": "103.200.23.25", "ttl": 300},
        ],
    },
}


def query_nameserver(server_name: str, qname: str) -> tuple[str, dict | None]:
    records = DNS_ZONES[server_name]["records"]
    for rec in records:
        if rec["name"] == qname and rec["type"] == "A":
            return "ANSWER", rec
    for rec in records:
        if rec["name"] == qname and rec["type"] == "CNAME":
            return "CNAME", rec
    best_ns = None
    for rec in records:
        if rec["type"] == "NS" and qname.endswith(rec["name"]):
            if best_ns is None or len(rec["name"]) > len(best_ns["name"]):
                best_ns = rec
    if best_ns:
        return "REFERRAL", best_ns
    return "NXDOMAIN", None


def resolve_iterative(qname: str, start_ns: str = "root-ns (.)") -> str:
    print(f"--- Iterative DNS Query: {qname} ---")
    current_ns = start_ns
    target = qname
    step = 1
    while True:
        status, rec = query_nameserver(current_ns, target)
        if status == "REFERRAL":
            print(f"  [Step {step}] LocalResolver -> {current_ns}: query '{target}' => REFERRAL (NS {rec['name']} -> {rec['value']})")
            current_ns = rec["value"]
        elif status == "CNAME":
            print(f"  [Step {step}] LocalResolver -> {current_ns}: query '{target}' => CNAME ({target} -> {rec['value']}, TTL={rec['ttl']})")
            target = rec["value"]
        elif status == "ANSWER":
            print(f"  [Step {step}] LocalResolver -> {current_ns}: query '{target}' => ANSWER (A {rec['value']}, TTL={rec['ttl']})")
            return rec["value"]
        else:
            raise LookupError(f"NXDOMAIN for {target} at {current_ns}")
        step += 1


def resolve_recursive(qname: str, current_ns: str = "root-ns (.)", depth: int = 0) -> str:
    indent = "  " * (depth + 1)
    status, rec = query_nameserver(current_ns, qname)
    if status == "ANSWER":
        print(f"{indent}[{current_ns}] ANSWER for '{qname}' -> A {rec['value']}")
        return rec["value"]
    if status == "CNAME":
        print(f"{indent}[{current_ns}] CNAME '{qname}' -> '{rec['value']}' (recursing)")
        return resolve_recursive(rec["value"], current_ns, depth + 1)
    if status == "REFERRAL":
        next_ns = rec["value"]
        print(f"{indent}[{current_ns}] Delegating '{qname}' -> {next_ns} (NS {rec['name']})")
        answer = resolve_recursive(qname, next_ns, depth + 1)
        print(f"{indent}[{current_ns}] Returning upstream answer '{answer}' for '{qname}'")
        return answer
    raise LookupError(f"NXDOMAIN for {qname} at {current_ns}")


def _parse_arg(val: str):
    try:
        return int(val)
    except ValueError:
        try:
            return float(val)
        except ValueError:
            return val


def main():
    parser = argparse.ArgumentParser(description="Lect 02: RPC Marshaling Stub & Hierarchical DNS Resolver")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_srv = sub.add_parser("rpc-server", help="Start TCP RPC server skeleton")
    p_srv.add_argument("--port", type=int, default=DEFAULT_PORT)

    p_cli = sub.add_parser("rpc-client", help="Invoke a remote procedure via RPC client stub")
    p_cli.add_argument("procedure", help="Procedure name: add | multiply | divide")
    p_cli.add_argument("args", nargs="*", help="Procedure arguments")
    p_cli.add_argument("--port", type=int, default=DEFAULT_PORT)

    p_dns = sub.add_parser("dns-query", help="Resolve a domain name against hierarchical DNS zones")
    p_dns.add_argument("domain", help="Domain name (e.g. www.ptithcm.edu.vn.)")
    p_dns.add_argument("--mode", choices=("iterative", "recursive"), default="iterative")

    args = parser.parse_args()
    if args.cmd == "rpc-server":
        run_rpc_server(args.port)
    elif args.cmd == "rpc-client":
        stub = CalculatorClientStub(HOST, args.port)
        parsed = [_parse_arg(x) for x in args.args]
        try:
            stub.invoke(args.procedure, *parsed)
        except Exception as exc:
            print(f"[RPC_CLIENT_STUB] {exc}")
            sys.exit(1)
    elif args.cmd == "dns-query":
        qname = args.domain if args.domain.endswith(".") else args.domain + "."
        try:
            if args.mode == "iterative":
                resolve_iterative(qname)
            else:
                print(f"--- Recursive DNS Query: {qname} ---")
                resolve_recursive(qname)
        except LookupError as exc:
            print(f"[DNS] {exc}")
            sys.exit(1)


if __name__ == "__main__":
    main()
