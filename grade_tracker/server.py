"""HTTP web server and REST API for the Student Grade Tracker."""
from __future__ import annotations

import argparse
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from . import storage
from .core import Student

STATIC_DIR = Path(__file__).parent / "static"


def _student_to_dict(student: Student) -> dict[str, Any]:
    return {
        "roll_no": student.roll_no,
        "name": student.name,
        "marks": dict(student.marks),
        "average": round(student.average(), 2),
        "grade": student.grade(),
    }


def create_handler(data_path: Path, lock: threading.Lock | None = None):
    """Create a request handler class bound to a specific gradebook file."""
    file_lock = lock or threading.Lock()
    resolved_path = Path(data_path)

    class GradeTrackerHandler(BaseHTTPRequestHandler):
        server_version = "StudentGradeTracker/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            # Keep default stderr logging concise
            super().log_message(format, *args)

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, status: int, html_bytes: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)

        def _send_csv(self, status: int, csv_text: str, filename: str = "gradebook.csv") -> None:
            body = csv_text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            length_header = self.headers.get("Content-Length")
            if not length_header:
                raise ValueError("Request body is required.")
            try:
                length = int(length_header)
            except ValueError as exc:
                raise ValueError("Invalid Content-Length header.") from exc
            if length <= 0 or length > 1_048_576:
                raise ValueError("Invalid request body size.")
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("Invalid JSON payload.") from exc
            if not isinstance(data, dict):
                raise ValueError("JSON payload must be an object.")
            return data

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path in ("/", "/index.html"):
                index_file = STATIC_DIR / "index.html"
                if not index_file.exists():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "UI not found."})
                    return
                self._send_html(HTTPStatus.OK, index_file.read_bytes())
                return

            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {"status": "ok"})
                return

            if path == "/api/students":
                with file_lock:
                    book = storage.load(resolved_path)
                students = [_student_to_dict(s) for s in book.students.values()]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "students": students,
                        "count": len(students),
                        "class_average": round(book.class_average(), 2),
                    },
                )
                return

            if path == "/api/ranking":
                with file_lock:
                    book = storage.load(resolved_path)
                ranked = [_student_to_dict(s) for s in book.ranking()]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ranking": ranked,
                        "class_average": round(book.class_average(), 2),
                    },
                )
                return

            if path == "/api/subjects":
                with file_lock:
                    book = storage.load(resolved_path)
                averages = book.subject_averages()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "subjects": [
                            {"subject": subj, "average": avg}
                            for subj, avg in averages.items()
                        ]
                    },
                )
                return

            if path == "/api/export.csv":
                with file_lock:
                    book = storage.load(resolved_path)
                self._send_csv(HTTPStatus.OK, book.to_csv())
                return

            if path.startswith("/api/students/"):
                roll_no = unquote(path[len("/api/students/") :]).strip("/")
                if not roll_no or "/" in roll_no:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
                    return
                with file_lock:
                    book = storage.load(resolved_path)
                try:
                    student = book.get(roll_no)
                except KeyError as exc:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": exc.args[0]})
                    return
                self._send_json(HTTPStatus.OK, _student_to_dict(student))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/students":
                try:
                    data = self._read_json_body()
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return

                roll_no = str(data.get("roll_no", "")).strip()
                name = str(data.get("name", "")).strip()
                if not roll_no or not name:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Both 'roll_no' and 'name' are required."},
                    )
                    return

                with file_lock:
                    book = storage.load(resolved_path)
                    try:
                        student = book.add_student(name, roll_no)
                    except ValueError as exc:
                        self._send_json(HTTPStatus.CONFLICT, {"error": exc.args[0]})
                        return
                    storage.save(book, resolved_path)

                self._send_json(HTTPStatus.CREATED, _student_to_dict(student))
                return

            if path.startswith("/api/students/") and path.endswith("/marks"):
                inner = path[len("/api/students/") : -len("/marks")].strip("/")
                roll_no = unquote(inner)
                if not roll_no or "/" in roll_no:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
                    return

                try:
                    data = self._read_json_body()
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return

                subject = str(data.get("subject", "")).strip()
                raw_mark = data.get("mark")
                if not subject or raw_mark is None:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Both 'subject' and 'mark' are required."},
                    )
                    return
                try:
                    mark = float(raw_mark)
                except (TypeError, ValueError):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Mark must be a valid number."},
                    )
                    return

                with file_lock:
                    book = storage.load(resolved_path)
                    try:
                        book.record_mark(roll_no, subject, mark)
                    except KeyError as exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": exc.args[0]})
                        return
                    except ValueError as exc:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": exc.args[0]})
                        return
                    storage.save(book, resolved_path)
                    student = book.get(roll_no)

                self._send_json(HTTPStatus.OK, _student_to_dict(student))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

        def do_DELETE(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path.startswith("/api/students/") and "/marks/" in path:
                rest = path[len("/api/students/") :]
                roll_part, _, subj_part = rest.partition("/marks/")
                roll_no = unquote(roll_part).strip("/")
                subject = unquote(subj_part).strip("/")
                if not roll_no or not subject or "/" in roll_no or "/" in subject:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
                    return

                with file_lock:
                    book = storage.load(resolved_path)
                    try:
                        book.remove_mark(roll_no, subject)
                    except KeyError as exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": exc.args[0]})
                        return
                    storage.save(book, resolved_path)
                    student = book.get(roll_no)

                self._send_json(HTTPStatus.OK, _student_to_dict(student))
                return

            if path.startswith("/api/students/"):
                roll_no = unquote(path[len("/api/students/") :]).strip("/")
                if not roll_no or "/" in roll_no:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
                    return

                with file_lock:
                    book = storage.load(resolved_path)
                    try:
                        removed = book.remove_student(roll_no)
                    except KeyError as exc:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": exc.args[0]})
                        return
                    storage.save(book, resolved_path)

                self._send_json(
                    HTTPStatus.OK,
                    {"deleted": removed.roll_no, "name": removed.name},
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})

    return GradeTrackerHandler


def create_server(
    data_path: Path = storage.DEFAULT_PATH,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> ThreadingHTTPServer:
    """Create a ThreadingHTTPServer for the Student Grade Tracker."""
    handler_cls = create_handler(data_path)
    return ThreadingHTTPServer((host, port), handler_cls)


def run_server(
    data_path: Path = storage.DEFAULT_PATH,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> None:
    """Start the HTTP server and block until interrupted."""
    server = create_server(data_path=data_path, host=host, port=port)
    actual_host, actual_port = server.server_address
    print(f"Student Grade Tracker server running at http://{actual_host}:{actual_port}")
    print(f"Using gradebook file: {Path(data_path).resolve()}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Student Grade Tracker web server")
    parser.add_argument("--file", default="gradebook.json", help="data file (default: gradebook.json)")
    parser.add_argument("--host", default="127.0.0.1", help="bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="bind port (default: 8000)")
    args = parser.parse_args(argv)
    run_server(data_path=Path(args.file), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
