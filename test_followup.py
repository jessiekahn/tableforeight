import unittest
from types import SimpleNamespace

from filter import Restaurant
from followup import next_step, transcript

PLACES = [Restaurant("A", "SoHo", {"c"}, 40, set(), 8)]


def read(party_size=4, max_price=None, neighborhoods=(), subway_lines=(), diets=(), open_until=None):
    """A stand-in for what the model would return."""
    return SimpleNamespace(party_size=party_size, max_price=max_price,
                           neighborhoods=list(neighborhoods),
                           subway_lines=list(subway_lines), diets=list(diets), open_until=open_until)


class FollowupTests(unittest.TestCase):
    def test_asks_for_group_size(self):
        self.assertIn("How many", next_step(read(party_size=None), PLACES)[0])

    def test_no_question_when_something_fits(self):
        self.assertIsNone(next_step(read(), PLACES)[0])

    def test_offers_a_higher_budget(self):
        self.assertIn("$40", next_step(read(max_price=30), PLACES)[0])

    def test_offers_other_areas(self):
        self.assertIn("anywhere", next_step(read(neighborhoods=["Chelsea"]), PLACES)[0])

    def test_never_offers_to_drop_a_diet(self):
        self.assertIn("What could", next_step(read(diets=["vegan"]), PLACES)[0])

    def test_transcript_labels_speakers(self):
        self.assertEqual(transcript([("Group", "hi"), ("App", "How many?")]),
                         "Group: hi\nApp: How many?")


if __name__ == "__main__":
    unittest.main()
