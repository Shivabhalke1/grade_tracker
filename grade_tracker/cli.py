"""Command-line interface for the Student Grade Tracker."""
import argparse
import sys
from pathlib import Path

from . import server, storage


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="grade_tracker", description="Student Grade Tracker")
    p.add_argument("--file", default="gradebook.json", help="data file (default: gradebook.json)")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add-student", help="register a new student")
    a.add_argument("roll_no")
    a.add_argument("name")

    m = sub.add_parser("add-mark", help="record a subject mark (0-100)")
    m.add_argument("roll_no")
    m.add_argument("subject")
    m.add_argument("mark", type=float)

    sub.add_parser("list", help="list all students")
    r = sub.add_parser("report", help="show a student's report card")
    r.add_argument("roll_no")
    sub.add_parser("ranking", help="show class ranking")
    sub.add_parser("subjects", help="show subject-wise class averages")

    rs = sub.add_parser("remove-student", help="remove a student by roll number")
    rs.add_argument("roll_no")

    rm = sub.add_parser("remove-mark", help="remove a subject mark for a student")
    rm.add_argument("roll_no")
    rm.add_argument("subject")

    ex = sub.add_parser("export-csv", help="export gradebook to CSV")
    ex.add_argument("--output", "-o", help="output CSV file path (default: stdout)")

    srv = sub.add_parser("serve", help="start the web server and UI")
    srv.add_argument("--host", default="127.0.0.1", help="bind host (default: 127.0.0.1)")
    srv.add_argument("--port", type=int, default=8000, help="bind port (default: 8000)")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.file)
    if args.command == "serve":
        server.run_server(data_path=path, host=args.host, port=args.port)
        return 0

    book = storage.load(path)

    try:
        if args.command == "add-student":
            book.add_student(args.name, args.roll_no)
            storage.save(book, path)
            print(f"Added {args.name} ({args.roll_no}).")

        elif args.command == "add-mark":
            book.record_mark(args.roll_no, args.subject, args.mark)
            storage.save(book, path)
            print(f"Recorded {args.subject}: {args.mark:g} for {args.roll_no}.")

        elif args.command == "list":
            if not book.students:
                print("No students yet.")
            for s in book.students.values():
                print(f"{s.roll_no:<10} {s.name:<20} avg {s.average():6.2f}  {s.grade()}")

        elif args.command == "report":
            s = book.get(args.roll_no)
            print(f"Report card: {s.name} ({s.roll_no})")
            for subject, mark in s.marks.items():
                print(f"  {subject:<15} {mark:6.2f}")
            print(f"  Average: {s.average():.2f}  Grade: {s.grade()}")

        elif args.command == "ranking":
            for i, s in enumerate(book.ranking(), start=1):
                print(f"{i}. {s.name:<20} {s.average():6.2f}  {s.grade()}")
            print(f"Class average: {book.class_average():.2f}")

        elif args.command == "subjects":
            avgs = book.subject_averages()
            if not avgs:
                print("No marks recorded yet.")
            for subject, avg in avgs.items():
                print(f"  {subject:<15} {avg:6.2f}")

        elif args.command == "remove-student":
            removed = book.remove_student(args.roll_no)
            storage.save(book, path)
            print(f"Removed {removed.name} ({removed.roll_no}).")

        elif args.command == "remove-mark":
            book.remove_mark(args.roll_no, args.subject)
            storage.save(book, path)
            print(f"Removed {args.subject} mark for {args.roll_no}.")

        elif args.command == "export-csv":
            csv_text = book.to_csv()
            if args.output:
                Path(args.output).write_text(csv_text, encoding="utf-8")
                print(f"Exported gradebook to {args.output}.")
            else:
                print(csv_text, end="")

    except (ValueError, KeyError) as exc:
        print(f"Error: {exc.args[0]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
