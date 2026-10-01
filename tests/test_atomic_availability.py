import unittest
from scripts.atomic_availability import unavailable_reasons, paired_unavailable_ids


class AtomicAvailabilityTests(unittest.TestCase):
    def row(self, text="Yes.", mass=0.9):
        return {"sample_id": "one", "questions": [
            {"generated_text": text, "yes_no_total_probability_mass": mass}]}

    def test_abstention_and_low_mass_are_unavailable(self):
        self.assertEqual(unavailable_reasons(self.row("It is impossible", 0.01)),
                         ["low_answer_mass", "nonbinary_first_word"])
        self.assertTrue(unavailable_reasons(self.row("Nobody", 0.9)))
        self.assertFalse(unavailable_reasons(self.row("  NO. explanation", 0.5)))

    def test_one_unknown_makes_entire_sample_unavailable(self):
        row = self.row()
        row["questions"] += self.row("Unknown")["questions"]
        self.assertTrue(unavailable_reasons(row))
        self.assertEqual(paired_unavailable_ids([self.row()], [row]), {"one"})

    def test_rejects_invalid_mass_and_mismatched_ids(self):
        with self.assertRaises(ValueError):
            unavailable_reasons(self.row(mass=float("nan")))
        with self.assertRaises(ValueError):
            paired_unavailable_ids([self.row()], [])
        self.assertEqual(unavailable_reasons({"questions": []}), ["no_valid_questions"])
