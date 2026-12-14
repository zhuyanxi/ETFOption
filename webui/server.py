# -*- coding: utf-8 -*-
"""本地回测服务: 打开 http://127.0.0.1:8899 即可调参回测."""
import datetime as dt
import json
import os
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import core

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8899
_lock = threading.Lock()
STARTED = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _health():
    db = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "510050_options.sqlite")
    info = {"ok": True, "port": PORT, "started": STARTED, "db": os.path.basename(db)}
    try:
        con = sqlite3.connect(db)
        r = con.execute("SELECT MAX(trade_date) FROM etf_daily").fetchone()[0]
        info["data_end"] = r
        info["contracts"] = con.execute("SELECT COUNT(*) FROM option_contract").fetchone()[0]
        info["bars"] = con.execute("SELECT COUNT(*) FROM option_daily").fetchone()[0]
        con.close()
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)
    return info


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/api/health":
            self._send(200, json.dumps(_health(), ensure_ascii=False))
        elif path == "/favicon.ico":
            self._send(204, b"")
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/api/backtest":
            self._send(404, json.dumps({"error": "not found"}))
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            pb = float(body.get("pb_pct", 60)) / 100
            cr = float(body.get("credit", 30)) / 100
            fr = float(body.get("frac", 50)) / 100
            ml = body.get("max_lots")
            ml = int(ml) if ml not in (None, "", 0, "0") else None
            slip = float(body.get("slip", 0) or 0)
            width = float(body.get("width", 0.1) or 0.1)
            pb = min(max(pb, 0.2), 0.95)
            cr = min(max(cr, 0.05), 0.9)
            fr = min(max(fr, 0.05), 0.95)
            t0 = time.time()
            slip = min(max(slip, 0), 200)
            width = min(max(width, 0.01), 1.0)
            strategy = body.get("strategy") or "spread"
            with _lock:
                if strategy == "butterfly":
                    res = core.run_butterfly(pb, cr, fr, ml, slip)
                else:
                    res = core.run(pb, cr, fr, ml, slip, width)
            res["elapsed"] = round(time.time() - t0, 2)
            self._send(200, json.dumps(res, ensure_ascii=False))
        except Exception as e:  # noqa: BLE001
            self._send(500, json.dumps({"error": str(e)}, ensure_ascii=False))


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("回测系统已启动: http://127.0.0.1:%d" % PORT)
    srv.serve_forever()


if __name__ == "__main__":
    main()
