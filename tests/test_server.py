import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from grade_tracker.server import create_server


class TestGradeTrackerServer(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self.tmp_dir.name) / "gradebook.json"
        self.server = create_server(data_path=self.data_path, host="127.0.0.1", port=0)
        port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.tmp_dir.cleanup()

    def _request(self, method: str, path: str, body: dict | None = None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_health_and_ui(self):
        status, payload = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"status": "ok"})

        with urlopen(f"{self.base_url}/") as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("Student Grade Tracker", html)

    def test_student_and_marks_lifecycle(self):
        status, s1 = self._request("POST", "/api/students", {"roll_no": "S101", "name": "Asha Rao"})
        self.assertEqual(status, 201)
        self.assertEqual(s1["roll_no"], "S101")

        # Duplicate roll number returns 409
        status, err = self._request("POST", "/api/students", {"roll_no": "S101", "name": "Dup"})
        self.assertEqual(status, 409)
        self.assertIn("already exists", err["error"])

        # Record marks
        status, updated = self._request("POST", "/api/students/S101/marks", {"subject": "Math", "mark": 95})
        self.assertEqual(status, 200)
        self.assertEqual(updated["average"], 95.0)
        self.assertEqual(updated["grade"], "A+")

        # Invalid mark returns 400
        status, _ = self._request("POST", "/api/students/S101/marks", {"subject": "Math", "mark": 120})
        self.assertEqual(status, 400)

        # Unknown student returns 404
        status, _ = self._request("GET", "/api/students/NOPE")
        self.assertEqual(status, 404)

        # Ranking endpoint
        status, ranking = self._request("GET", "/api/ranking")
        self.assertEqual(status, 200)
        self.assertEqual(len(ranking["ranking"]), 1)
        self.assertEqual(ranking["class_average"], 95.0)

        # Subject averages endpoint
        status, subjects = self._request("GET", "/api/subjects")
        self.assertEqual(status, 200)
        self.assertEqual(subjects["subjects"], [{"subject": "Math", "average": 95.0}])

        # CSV export endpoint
        with urlopen(f"{self.base_url}/api/export.csv") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/csv", resp.headers.get("Content-Type", ""))
            csv_body = resp.read().decode("utf-8")
            self.assertIn("roll_no,name,Math,average,grade", csv_body)
            self.assertIn("S101,Asha Rao,95.00,95.00,A+", csv_body)

        # Delete mark
        status, after_del_mark = self._request("DELETE", "/api/students/S101/marks/Math")
        self.assertEqual(status, 200)
        self.assertEqual(after_del_mark["marks"], {})

        # Delete missing mark returns 404
        status, _ = self._request("DELETE", "/api/students/S101/marks/Math")
        self.assertEqual(status, 404)

        # Delete student
        status, deleted = self._request("DELETE", "/api/students/S101")
        self.assertEqual(status, 200)
        self.assertEqual(deleted["deleted"], "S101")

        # Delete missing student returns 404
        status, _ = self._request("DELETE", "/api/students/S101")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
