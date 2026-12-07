"""Home Assistant's REST API from inside an add-on (homeassistant_api: true gives SUPERVISOR_TOKEN).
Standard library only."""
import json
import os
import urllib.error
import urllib.request

API = os.environ.get("ATLAS_HA_API", "http://supervisor/core/api")


class Hass:
    def __init__(self, api=API, token=None, timeout=10):
        self.api, self.timeout = api.rstrip("/"), timeout
        self.token = token or os.environ.get("SUPERVISOR_TOKEN", "")

    def _call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(f"{self.api}{path}", data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode() or "null")

    def state(self, entity_id):
        """The entity's state object, or None if it does not exist."""
        try:
            return self._call("GET", f"/states/{entity_id}")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def set_state(self, entity_id, state, attributes=None):
        """Show a value in Home Assistant (a status entity owned by the add-on)."""
        return self._call("POST", f"/states/{entity_id}", {"state": state, "attributes": attributes or {}})

    def fire_event(self, event_type, data=None):
        """Fire an event on Home Assistant's bus, for automations to pick up."""
        return self._call("POST", f"/events/{event_type}", data or {})

    def config(self):
        """Home Assistant's configuration: latitude, longitude, location_name, time_zone, ..."""
        return self._call("GET", "/config")

    def location(self):
        """(lat, lon) of the home set in Home Assistant."""
        c = self.config()
        return float(c["latitude"]), float(c["longitude"])


# --- the dashboard card's resource: Home Assistant's websocket API (lovelace/resources has no REST form) ---------------
WS = os.environ.get("ATLAS_HA_WS", "ws://supervisor/core/websocket")


class _Socket:
    """The few websocket frames the card's resource needs: text in and out, masked out (RFC 6455). Standard library."""

    def __init__(self, url, timeout=10):
        import base64
        import socket
        from urllib.parse import urlparse
        u = urlparse(url)
        self.s = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\n"
                        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.s.recv(1024)
            if not chunk:
                raise OSError("websocket: closed during the handshake")
            head += chunk
        head, self.buf = head.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise OSError(f"websocket: {head.split(chr(13).encode())[0].decode(errors='replace')}")

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(65536)
            if not chunk:
                raise OSError("websocket: closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj):
        import struct
        data = json.dumps(obj).encode()
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                                bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else
                                bytes([0x80 | 127]) + struct.pack(">Q", n))
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        import struct
        text = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b1 & 0x80 else None
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b0 & 0x0F
            if op == 8:
                raise OSError("websocket: closed by Home Assistant")
            if op in (0, 1):
                text += data
                if b0 & 0x80:
                    return json.loads(text.decode())
            # ping, pong, binary: not used here

    def close(self):
        try:
            self.s.sendall(bytes([0x88, 0x82, 0, 0, 0, 0, 0x03, 0xE8]))     # close (1000), zero mask
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass


def card_resource(card, version, url=WS, token=None, timeout=10):
    """Point the dashboard's resource for the card (any URL ending in /<card>, query or not) at
    /…/<card>?v=<version>, so browsers and the phone app load the card again after an update, not their cached copy.
    Only that resource is touched. Returns a line for the log; never raises (a dashboard in YAML mode, or no such
    resource, is left alone)."""
    token = token or os.environ.get("SUPERVISOR_TOKEN", "")
    try:
        ws = _Socket(url, timeout)
    except OSError as e:
        return f"dashboard card resource: no websocket ({e})"
    try:
        if ws.recv().get("type") != "auth_required":
            return "dashboard card resource: unexpected greeting"
        ws.send({"type": "auth", "access_token": token})
        if ws.recv().get("type") != "auth_ok":
            return "dashboard card resource: not allowed"
        ws.send({"id": 1, "type": "lovelace/resources"})
        got = ws.recv()
        if not got.get("success"):
            return "dashboard card resource: none listed (dashboards in YAML mode: add ?v= by hand)"
        want_end = "/" + card
        mine = [r for r in got.get("result") or [] if r.get("url", "").split("?")[0].endswith(want_end)]
        if not mine:
            return f"dashboard card resource: none for {card} yet (add it once, DOCS)"
        done, failed = [], []
        for i, r in enumerate(mine, 2):
            new = r["url"].split("?")[0] + f"?v={version}"
            if r["url"] == new:
                continue
            ws.send({"id": i, "type": "lovelace/resources/update", "resource_id": r["id"], "res_type": "module",
                     "url": new})
            reply = ws.recv()
            if reply.get("success"):
                done.append(new)
            else:
                failed.append((reply.get("error") or {}).get("message", "refused"))
        if failed:
            return (f"dashboard card resource: could not set ?v={version} ({'; '.join(failed)}): after an update, "
                    "raise ?v= on the resource by hand (DOCS)")
        return (f"dashboard card resource: now {', '.join(done)} (browsers load the new card)" if done
                else f"dashboard card resource: up to date (?v={version})")
    except (OSError, ValueError) as e:
        return f"dashboard card resource: {e.__class__.__name__}: {e}"
    finally:
        ws.close()
