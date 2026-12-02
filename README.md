# 🎓 Student Grade Tracker

A lightweight command-line and web application for recording student marks, calculating averages and letter grades, and ranking a class. Built as a small academic project to demonstrate clean modular design, persistence, a zero-dependency web server, and unit testing in Python.

## 📖 Project Description

Teachers and students often need a quick way to track marks without a heavy spreadsheet. Student Grade Tracker lets you register students, record subject marks (0–100), generate individual report cards and view a class ranking—either from the terminal or through a built-in web dashboard. All data is saved to a local JSON file, so it persists between runs.

## 🛠 Technologies Used

| Technology | Purpose |
|------------|---------|
| Python 3.9+ | Core language |
| `argparse` | Command-line interface |
| `http.server` | Multi-threaded HTTP web server & REST API |
| `dataclasses` | Student data model |
| `json` | File-based persistence |
| `unittest` | Automated testing (core & HTTP server) |
| HTML / CSS / JS | Built-in web dashboard UI |
| Git & GitHub | Version control and hosting |

No third-party packages are required.

## ✨ Features

- Add students with a unique roll number
- Record marks per subject, validated to the 0–100 range
- Automatic average and letter grade (A+ to F)
- Individual report cards
- Class ranking and class average
- Built-in web dashboard UI and JSON REST API
- Persistent JSON storage (thread-safe for web requests)
- Friendly error messages (duplicate roll numbers, invalid marks, unknown students)
- Unit tests covering core logic and HTTP endpoints

## 📁 Project Structure

```
student-grade-tracker/
├── grade_tracker/
│   ├── __init__.py
│   ├── __main__.py        # enables `python -m grade_tracker`
│   ├── cli.py             # command-line interface
│   ├── core.py            # Student, GradeBook, grading logic
│   ├── server.py          # HTTP server & REST API
│   ├── storage.py         # JSON load/save
│   └── static/
│       └── index.html     # Web dashboard UI
├── tests/
│   ├── test_core.py
│   └── test_server.py
├── requirements.txt
├── LICENSE
└── README.md
```

## 🚀 Execution Instructions

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/student-grade-tracker.git
cd student-grade-tracker
```

### 2. Check Python version
```bash
python3 --version   # 3.9 or higher
```

### 3. Run the CLI application
```bash
python3 -m grade_tracker add-student S101 "Asha Rao"
python3 -m grade_tracker add-student S102 "Ravi Kumar"

python3 -m grade_tracker add-mark S101 Math 95
python3 -m grade_tracker add-mark S101 Physics 85
python3 -m grade_tracker add-mark S102 Math 58

python3 -m grade_tracker list
python3 -m grade_tracker report S101
python3 -m grade_tracker ranking
```

**Sample output**
```
$ python3 -m grade_tracker report S101
Report card: Asha Rao (S101)
  Math             95.00
  Physics          85.00
  Average: 90.00  Grade: A+
```

Use `--file other.json` before the command to keep a separate gradebook.

### 4. Start the web server & UI
```bash
python3 -m grade_tracker serve --host 127.0.0.1 --port 8000
```
Then open `http://127.0.0.1:8000` in your browser. (You can also run `python3 -m grade_tracker.server` directly.)

**REST API endpoints**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Web dashboard UI |
| `GET` | `/api/health` | Health check (`{"status": "ok"}`) |
| `GET` | `/api/students` | List all students and class average |
| `POST` | `/api/students` | Add a student (`{"roll_no", "name"}`) |
| `GET` | `/api/students/<roll_no>` | Get an individual student's report |
| `POST` | `/api/students/<roll_no>/marks` | Record a subject mark (`{"subject", "mark"}`) |
| `GET` | `/api/ranking` | Get ranked students and class average |

### 5. Run the tests
```bash
python3 -m unittest discover tests -v
```

## 🔮 Future Improvements

- CSV import/export
- Weighted subjects and credits
- Edit/delete student and mark entries from the UI

## 📄 License

Released under the [MIT License](LICENSE).
