"""The labelling page. Runs only on this computer and saves after every key press.

usage: python -m packages.evaluation.label
"""
import csv
import json
import os
import threading
import webbrowser
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
PAIRS, LABELS = HERE / "test-set" / "pairs.csv", HERE / "test-set" / "labels.csv"
CHOICES = {"repeats", "reports-neutrally", "questions-or-debunks", "unrelated", "unclear"}
FIELDS = ["id", "claim_id", "claim", "title", "lang", "url", "publisher", "seen", "translation"]


def read_pairs(path: Path = PAIRS) -> list[dict]:
    with path.open(newline="", encoding="utf8") as f:
        return [{k: r[k] for k in FIELDS} for r in csv.DictReader(f)]


def _rows(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def read_labels(path: Path = LABELS) -> dict[str, str]:
    return {i: r["label"] for i, r in _rows(path).items()}


def save_label(path: Path, pair_id: str, choice: str | None) -> None:
    rows = _rows(path)
    if choice is None:
        rows.pop(pair_id, None)
    else:
        rows[pair_id] = {"id": pair_id, "label": choice, "labelled_at": datetime.now(UTC).isoformat(timespec="seconds")}
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, ["id", "label", "labelled_at"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows.values())
    os.replace(tmp, path)  # a crash can never leave half a file


def make_server(pairs_path: Path, labels_path: Path, port: int) -> ThreadingHTTPServer:
    pairs, lock = read_pairs(pairs_path), threading.Lock()
    known = {p["id"] for p in pairs}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, kind: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _local(self) -> bool:
            """Refuse other websites: they could otherwise reach this server through the reader's browser."""
            hosts = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (origin is None or origin.removeprefix("http://") in hosts)

        def do_GET(self):
            if not self._local():
                return self._send(403, b"{}")
            if self.path == "/":
                return self._send(200, (HERE / "label.html").read_bytes(), "text/html")
            if self.path == "/data":
                with lock:
                    return self._send(200, json.dumps({"pairs": pairs, "labels": read_labels(labels_path)}).encode())
            self._send(404, b"{}")

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if self.path != "/label" or not self._local() or self.headers.get("Content-Type") != "application/json" or size > 1000:
                return self._send(403, b"{}")
            try:
                body = json.loads(self.rfile.read(size))
                pair_id, choice = body["id"], body["label"]
            except (ValueError, KeyError, TypeError):
                return self._send(400, b"{}")
            if pair_id not in known or (choice is not None and choice not in CHOICES):
                return self._send(400, b"{}")
            with lock:
                save_label(labels_path, pair_id, choice)
            self._send(200, b"{}")

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    server = make_server(PAIRS, LABELS, 8765)
    url = f"http://localhost:{server.server_port}"
    print(f"Labelling page: {url}\nEvery label is saved to {LABELS}. Press Ctrl+C to stop.")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Your labels are saved.")


if __name__ == "__main__":
    main()
