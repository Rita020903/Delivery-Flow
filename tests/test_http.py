"""Exercise the actual local HTTP server with an empty, temporary SQLite file."""
import csv
import http.client
import io
import json
import tempfile
import threading
import unittest
from urllib.parse import urlencode

from flow.server import Server


class LoopbackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        try:
            server = Server(0, temp.name, empty=True)
        except PermissionError:
            self.skipTest("Loopback sockets are disabled")
        self.port = server.server_port
        self.addCleanup(server.server_close)
        worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.shutdown)

    def request(self, path, payload=None, status=200, **headers):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=8)
        body = payload
        if payload is not None:
            headers.setdefault("Content-Type", "application/json")
            headers.setdefault("X-Flow", "1")
            if not isinstance(payload, bytes):
                body = json.dumps(payload, ensure_ascii=False).encode()
        try:
            conn.request("POST" if body is not None else "GET", path, body=body, headers=headers)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.status, status, data[:240])
            self.assertEqual(len(data), int(response.getheader("Content-Length")))
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            kind = response.getheader("Content-Type").split(";")[0]
            if kind == "text/csv":
                self.assertTrue(response.getheader("Content-Disposition").startswith("attachment;"))
                self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
                return data.decode("utf-8-sig")
            self.assertEqual(kind, "application/json")
            result = json.loads(data)
            if status >= 400:
                self.assertTrue(result["error"])
            return result
        finally:
            conn.close()

    def test_import_transition_reload_and_export(self):
        initial = self.request("/api/view")
        self.assertEqual(initial["total"], 0)
        self.assertEqual(initial["allowed"]["plan"], ["capture"])
        template = self.request("/api/export?kind=template")
        row, = csv.DictReader(io.StringIO(template))
        body = {"csv": template}
        self.assertEqual(self.request("/api/import", body, 201), {"count": 1})
        self.request("/api/import", body, 409)
        query = urlencode({"scene": row["scene"], "vendor": row["vendor"], "offset": 2})
        view = self.request("/api/view?" + query)
        self.assertEqual((view["total"], view["offset"]), (1, 2))
        self.assertEqual(view["records"][0]["id"], row["id"])
        transition = {"action": "capture", "clip": "SIM-02", "items": [{"id": row["id"], "rev": 0}]}
        self.assertEqual(self.request("/api/transition", transition)["count"], 1)
        self.request("/api/transition", transition, 409)
        detail = self.request("/api/case?" + urlencode({"id": row["id"]}))
        self.assertEqual(detail["case"]["clip"], "SIM-02")
        self.assertEqual([e["action"] for e in detail["events"]], ["capture", "create"])
        progress = self.request("/api/export?kind=progress&" + query)
        result, = csv.DictReader(io.StringIO(progress))
        self.assertEqual((result["场景"], result["总视频"]), (row["scene"], "1"))
        for kind in ("ledger", "delivery"):
            self.assertEqual(len(self.request("/api/export?kind=" + kind).splitlines()), 1)

    def test_portfolio_navigation_allows_only_static_home(self):
        headers = {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"}
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=8)
        try:
            conn.request("GET", "/", headers=headers)
            response = conn.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn(b"Delivery Flow", response.read())
        finally:
            conn.close()
        self.request("/api/view", status=403, **headers)
        self.request("/api/import", {"csv": "invalid"}, 403, **headers)

    def test_request_contract_and_invalid_inputs(self):
        for headers in ({"Host": "unexpected.invalid"}, {"Origin": "https://example.org"},
                        {"Sec-Fetch-Site": "cross-site"}):
            self.request("/api/view", status=403, **headers)
        for headers in ({"X-Flow": ""}, {"Content-Type": "text/plain"}):
            self.request("/api/import", {"csv": "invalid"}, 403, **headers)
        self.request("/api/import", b"", 413)
        for bad in (b"{", b"\xff", [], {"csv": ""}):
            self.request("/api/import", bad, 400)
        self.request("/api/transition", {"items": []}, 400)
        self.request("/api/view?offset=31", status=400)
        self.request("/api/export?kind=missing", status=400)
        self.request("/api/case?id=no-such-case", status=404)
        self.request("/api/missing", status=404)
        self.assertEqual(self.request("/api/view")["total"], 0)


if __name__ == "__main__":
    unittest.main()
