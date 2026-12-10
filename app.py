import io
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from crud_operations import (
    load_inventory,
    create_loopback,
    create_vlan,
    create_static_route,
    create_local_user,
    read_interfaces,
    read_routes_and_vlans,
    backup_running_config,
    update_interface_ip,
    update_interface_description,
    update_interface_state,
    delete_loopback,
    delete_vlan,
    delete_static_route,
    delete_local_user,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class CrudWebHandler(BaseHTTPRequestHandler):
    def _send_file(self, filename, content_type):
        filepath = os.path.join(BASE_DIR, filename)
        with open(filepath, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self._send_file("index.html", "text/html; charset=utf-8")
        elif self.path == "/style.css":
            self._send_file("style.css", "text/css; charset=utf-8")
        elif self.path == "/api/devices":
            devices = load_inventory("devices.yaml")
            safe_list = [{"name": d["name"], "host": d["host"]} for d in devices]
            self._send_json(safe_list)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/execute":
            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))

        all_devices = load_inventory("devices.yaml")
        target_names = set(payload.get("targets", []))
        targets = [d for d in all_devices if d["name"] in target_names]

        cat = payload.get("category")
        act = payload.get("action")
        p = payload.get("params", {})

        buf = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = buf
        try:
            for dev in targets:
                if cat == "create":
                    if act == "loopback":
                        create_loopback(dev, p["id"], p["ip"], p["mask"])
                    elif act == "vlan":
                        create_vlan(dev, p["vid"], p["vname"])
                    elif act == "route":
                        create_static_route(dev, p["net"], p["mask"], p["nh"])
                    elif act == "user":
                        create_local_user(dev, p["user"], p["pwd"])
                elif cat == "read":
                    if act == "interfaces":
                        read_interfaces(dev)
                    elif act == "routes_vlans":
                        read_routes_and_vlans(dev)
                    elif act == "backup":
                        backup_running_config(dev)
                elif cat == "update":
                    if act == "ip":
                        update_interface_ip(dev, p["iface"], p["ip"], p["mask"])
                    elif act == "desc":
                        update_interface_description(dev, p["iface"], p["desc"])
                    elif act == "state":
                        update_interface_state(dev, p["iface"], admin_up=(p["state"] == "up"))
                elif cat == "delete":
                    if act == "loopback":
                        delete_loopback(dev, p["id"])
                    elif act == "vlan":
                        delete_vlan(dev, p["vid"])
                    elif act == "route":
                        delete_static_route(dev, p["net"], p["mask"], p["nh"])
                    elif act == "user":
                        if p["user"].lower() == "admin":
                            print("[ERROR] Refusing to delete primary management user 'admin'.")
                        else:
                            delete_local_user(dev, p["user"])
        except Exception as exc:
            print(f"[ERROR] {exc}")
        finally:
            sys.stdout = old_stdout

        self._send_json({"output": buf.getvalue() or "Done."})

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), CrudWebHandler)
    print("Web UI running at http://127.0.0.1:8000 (Press Ctrl+C to stop)")
    webbrowser.open("http://127.0.0.1:8000")
    server.serve_forever()