import unittest

from filter import Request, Restaurant, find_matches, load_restaurants, problems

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


class KindAndMealTests(unittest.TestCase):
    PLACES = [
        Restaurant("Diner", "SoHo", {"c"}, 20, set(), 8, meals={"breakfast", "lunch", "dinner"}),
        Restaurant("Bistro", "SoHo", {"c"}, 40, set(), 8),   # meals default to dinner
        Restaurant("Wine Bar", "SoHo", {"c"}, 30, set(), 8, kind="bar"),
        Restaurant("Gelato", "SoHo", {"c"}, 8, set(), 8, kind="dessert"),
    ]

    def found(self, request):
        return [r.name for r in find_matches(self.PLACES, request)]

    def test_default_is_dinner_at_a_restaurant(self):
        self.assertEqual(self.found(Request(4)), ["Diner", "Bistro"])

    def test_breakfast_only_where_served(self):
        self.assertEqual(self.found(Request(4, meal="breakfast")), ["Diner"])

    def test_bars_and_desserts_have_their_own_search(self):
        self.assertEqual(self.found(Request(4, kind="bar")), ["Wine Bar"])
        self.assertEqual(self.found(Request(4, kind="dessert")), ["Gelato"])

    def test_meal_is_ignored_for_bars(self):
        self.assertEqual(self.found(Request(4, kind="bar", meal="lunch")), ["Wine Bar"])


if __name__ == "__main__":
    unittest.main()
