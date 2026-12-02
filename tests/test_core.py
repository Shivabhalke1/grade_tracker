import unittest

from grade_tracker import GradeBook, letter_grade


class TestGradeBook(unittest.TestCase):
    def setUp(self):
        self.book = GradeBook()
        self.book.add_student("Asha", "S1")
        self.book.add_student("Ravi", "S2")
        self.book.record_mark("S1", "Math", 95)
        self.book.record_mark("S1", "Physics", 85)
        self.book.record_mark("S2", "Math", 55)

    def test_average_and_grade(self):
        s = self.book.get("S1")
        self.assertEqual(s.average(), 90)
        self.assertEqual(s.grade(), "A+")

    def test_ranking(self):
        self.assertEqual([s.roll_no for s in self.book.ranking()], ["S1", "S2"])

    def test_duplicate_roll_no(self):
        with self.assertRaises(ValueError):
            self.book.add_student("Dup", "S1")

    def test_invalid_mark(self):
        with self.assertRaises(ValueError):
            self.book.record_mark("S1", "Chem", 120)

    def test_unknown_student(self):
        with self.assertRaises(KeyError):
            self.book.get("nope")

    def test_round_trip(self):
        clone = GradeBook.from_dict(self.book.to_dict())
        self.assertEqual(clone.get("S1").marks, {"Math": 95.0, "Physics": 85.0})

    def test_letter_grade_bounds(self):
        self.assertEqual(letter_grade(49.9), "F")
        self.assertEqual(letter_grade(50), "D")


if __name__ == "__main__":
    unittest.main()
