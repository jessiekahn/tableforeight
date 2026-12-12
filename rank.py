"""Choose three places from the ones that fit, and say why. Plain Python, no AI.

Every reason comes straight from your restaurant list, so nothing is made up.
"""
from filter import find_matches, problems

BOOKING_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def score(restaurant):
    """Lower sorts first: Jessie's picks, then easier to book, then cheaper."""
    return (
        not restaurant.my_pick,
        BOOKING_ORDER.get(restaurant.reservation, 1),
        restaurant.price_per_person,
    )


def top_picks(restaurants, request, count=3):
    """The best matches, preferring different cuisines so the choice is real."""
    ranked = sorted(find_matches(restaurants, request), key=score)
    picks, cuisines = [], set()
    for r in ranked:
        if len(picks) < count and r.cuisine.lower() not in cuisines:
            picks.append(r)
            cuisines.add(r.cuisine.lower())
    # Not enough different cuisines? Fill the remaining spots in ranked order.
    for r in ranked:
        if len(picks) < count and r not in picks:
            picks.append(r)
    return picks


def reasons(r, request):
    """Why this place works for the group."""
    found = []
    if r.my_pick:
        found.append("one of Jessie's picks")
    if r.kind == "bar":
        found.append("a bar")
    elif r.kind == "dessert":
        found.append("a dessert spot")
    elif request.meal != "dinner":
        found.append(f"serves {request.meal}")
    wanted_areas = {n.lower() for n in request.neighborhoods}
    shared = r.subway_lines & {line.lower() for line in request.subway_lines}
    if r.neighborhood.lower() in wanted_areas:
        found.append(f"in {r.neighborhood}")
    elif shared:
        found.append("near the " + "/".join(sorted(shared)).upper())
    if request.max_price is not None:
        found.append(f"about ${r.price_per_person}, within ${request.max_price}")
    if request.diets:
        found.append(" and ".join(sorted(request.diets)) + " options")
    if request.open_until is not None:
        found.append("open late enough on at least some nights")
    if r.reservation == "easy":
        found.append("easy to book")
    return found


def tradeoffs(r, request):
    """What the group should know before choosing it."""
    found = []
    if r.reservation == "hard":
        found.append("hard to book, so reserve early")
    if request.max_price and r.price_per_person >= 0.9 * request.max_price:
        found.append("near the top of the budget")
    if request.party_size == r.max_party:
        found.append(f"{r.max_party} is the most they seat")
    if r.notes:
        found.append(f"note: {r.notes}")

    # Say so when something this answer relies on was a guess.
    unsure = []
    if "price" in r.guessed:
        unsure.append("price")
    if "max_party" in r.guessed:
        unsure.append("group size")
    if "diets" in r.guessed and request.diets:
        unsure.append("diet options")
    if "reservation" in r.guessed:
        unsure.append("how hard it is to book")
    if "meals" in r.guessed and r.kind == "restaurant" and request.meal != "dinner":
        unsure.append("meal times")
    if unsure:
        found.append("unconfirmed: " + ", ".join(unsure))
    return found


def near_misses(restaurants, request, count=3):
    """When too little fits: places that break exactly one rule."""
    same_kind = [r for r in restaurants if r.kind == request.kind]
    close = [(r, problems(r, request)) for r in sorted(same_kind, key=score)]
    return [(r, broken[0]) for r, broken in close if len(broken) == 1][:count]
