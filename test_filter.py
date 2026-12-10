import unittest

from filter import Request, find_matches, load_restaurants, problems

RESTAURANTS = load_restaurants("sample_restaurants.csv")


def names(request):
    return [r.name for r in find_matches(RESTAURANTS, request)]


class FilterTests(unittest.TestCase):
    def test_line_or_neighborhood_is_enough(self):
        request = Request(party_size=6, neighborhoods={"Chelsea"}, subway_lines={"L"})
        self.assertEqual(
            names(request),
            ["Sample Noodle Bar", "Sample Taqueria", "Sample Trattoria"],
        )

    def test_budget_and_diet_are_hard_rules(self):
        request = Request(party_size=6, max_price=40, diets={"vegan"})
        self.assertEqual(names(request), ["Sample Noodle Bar"])

    def test_big_group(self):
        request = Request(party_size=11, subway_lines={"l"})
        self.assertEqual(names(request), ["Sample Trattoria"])

    def test_explains_every_broken_rule(self):
        request = Request(party_size=25, max_price=50, neighborhoods={"Chelsea"}, diets={"vegan"})
        steakhouse = RESTAURANTS[-1]
        self.assertEqual(
            problems(steakhouse, request),
            ["wrong location", "over budget", "missing diet: vegan", "group too big"],
        )


if __name__ == "__main__":
    unittest.main()
