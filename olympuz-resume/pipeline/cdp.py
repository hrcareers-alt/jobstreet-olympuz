import json, urllib.request, threading, time
from websockets.sync.client import connect

def page_ws():
    tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json"))
    for t in tabs:
        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
            return t["webSocketDebuggerUrl"], t.get("url",""), t.get("title","")
    raise SystemExit("no page")

class CDP:
    def __init__(self, url):
        self.ws = connect(url, max_size=64*1024*1024)
        self._id = 0
        self._lock = threading.Lock()
    def call(self, method, params=None, timeout=30):
        with self._lock:
            self._id += 1
            mid = self._id
            self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            deadline = time.time() + timeout
            while time.time() < deadline:
                raw = self.ws.recv(timeout=max(0.1, deadline-time.time()))
                msg = json.loads(raw)
                if msg.get("id") == mid:
                    if "error" in msg:
                        raise RuntimeError(f"{method} {msg['error']}")
                    return msg.get("result", {})
    def eval(self, expression, timeout=30):
        r = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True}, timeout=timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(str(r["exceptionDetails"])[:500])
        return r.get("result", {}).get("value")
