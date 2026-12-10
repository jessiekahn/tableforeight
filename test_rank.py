import unittest

from filter import Request, Restaurant
from rank import near_misses, tradeoffs, top_picks


def place(name, cuisine="thai", price=40, my_pick=False, **extra):
    return Restaurant(name, "East Village", {"l"}, price, set(), 8,
                      cuisine=cuisine, my_pick=my_pick, **extra)


class RankTests(unittest.TestCase):
    def test_favorites_come_first(self):
        places = [place("Cheap", price=20), place("Favorite", "italian", 60, my_pick=True)]
        self.assertEqual(top_picks(places, Request(4))[0].name, "Favorite")

    def test_prefers_different_cuisines(self):
        places = [place("A"), place("B"), place("C"), place("D", "italian", 50), place("E", "korean", 60)]
        self.assertEqual([r.name for r in top_picks(places, Request(4))], ["A", "D", "E"])

    def test_still_gives_three_if_one_cuisine(self):
        places = [place("A"), place("B"), place("C")]
        self.assertEqual(len(top_picks(places, Request(4))), 3)

    def test_flags_guesses(self):
        r = place("A", guessed={"price"})
        self.assertIn("unconfirmed: price", tradeoffs(r, Request(4)))

    def test_near_miss_breaks_one_rule(self):
        places = [place("Pricey", price=90)]
        self.assertEqual(near_misses(places, Request(4, max_price=50))[0][1], "over budget")


if __name__ == "__main__":
    unittest.main()
