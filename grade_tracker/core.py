"""Core domain logic: students, marks, grades and rankings."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field


def letter_grade(percentage: float) -> str:
    """Convert a percentage to a letter grade."""
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B"
    if percentage >= 60:
        return "C"
    if percentage >= 50:
        return "D"
    return "F"


@dataclass
class Student:
    name: str
    roll_no: str
    marks: dict[str, float] = field(default_factory=dict)

    def add_mark(self, subject: str, mark: float) -> None:
        if not 0 <= mark <= 100:
            raise ValueError("Mark must be between 0 and 100.")
        self.marks[subject] = float(mark)

    def remove_mark(self, subject: str) -> None:
        if subject not in self.marks:
            raise KeyError(f"No mark recorded for subject '{subject}'.")
        del self.marks[subject]

    def average(self) -> float:
        if not self.marks:
            return 0.0
        return sum(self.marks.values()) / len(self.marks)

    def grade(self) -> str:
        return letter_grade(self.average())


class GradeBook:
    """A collection of students keyed by roll number."""

    def __init__(self) -> None:
        self.students: dict[str, Student] = {}

    def add_student(self, name: str, roll_no: str) -> Student:
        if roll_no in self.students:
            raise ValueError(f"Roll number {roll_no} already exists.")
        student = Student(name=name, roll_no=roll_no)
        self.students[roll_no] = student
        return student

    def get(self, roll_no: str) -> Student:
        try:
            return self.students[roll_no]
        except KeyError:
            raise KeyError(f"No student with roll number {roll_no}.") from None

    def record_mark(self, roll_no: str, subject: str, mark: float) -> None:
        self.get(roll_no).add_mark(subject, mark)

    def remove_student(self, roll_no: str) -> Student:
        student = self.get(roll_no)
        del self.students[roll_no]
        return student

    def remove_mark(self, roll_no: str, subject: str) -> None:
        self.get(roll_no).remove_mark(subject)

    def ranking(self) -> list[Student]:
        return sorted(self.students.values(), key=lambda s: s.average(), reverse=True)

    def class_average(self) -> float:
        if not self.students:
            return 0.0
        return sum(s.average() for s in self.students.values()) / len(self.students)

    def subject_averages(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        counts: dict[str, int] = {}
        for student in self.students.values():
            for subject, mark in student.marks.items():
                totals[subject] = totals.get(subject, 0.0) + mark
                counts[subject] = counts.get(subject, 0) + 1
        return {
            subject: round(totals[subject] / counts[subject], 2)
            for subject in sorted(totals)
        }

    def to_csv(self) -> str:
        subjects = sorted({subj for s in self.students.values() for subj in s.marks})
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["roll_no", "name", *subjects, "average", "grade"])
        for student in self.ranking():
            row = [
                student.roll_no,
                student.name,
                *(
                    f"{student.marks[subj]:.2f}" if subj in student.marks else ""
                    for subj in subjects
                ),
                f"{student.average():.2f}",
                student.grade(),
            ]
            writer.writerow(row)
        return buf.getvalue()

    def to_dict(self) -> dict:
        return {
            r: {"name": s.name, "marks": s.marks} for r, s in self.students.items()
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GradeBook":
        book = cls()
        for roll_no, info in data.items():
            student = book.add_student(info["name"], roll_no)
            student.marks = {k: float(v) for k, v in info.get("marks", {}).items()}
        return book
