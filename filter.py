"""Hard rules for picking restaurants. Plain Python, no AI."""
import csv
from dataclasses import dataclass, field


def _split(text):
    """'L; 6' or 'L, 6' -> {'l', '6'}"""
    parts = text.replace(",", ";").split(";")
    return {part.strip().lower() for part in parts if part.strip()}


def _number(row, column):
    """'$40' -> 40, with an error that says which cell to fix."""
    text = row[column].strip().lstrip("$").removesuffix(".0")
    if not text.isdigit():
        raise ValueError(f"{row['name']}: {column} needs a whole number, got {text!r}")
    return int(text)


@dataclass
class Restaurant:
    name: str
    neighborhood: str
    subway_lines: set
    price_per_person: int
    diets: set
    max_party: int
    cuisine: str = ""
    notes: str = ""
    my_pick: bool = False
    reservation: str = ""                       # easy, medium or hard
    guessed: set = field(default_factory=set)   # columns nobody has confirmed
    website: str = ""
    hours: str = ""
    closes: float | None = None                 # latest closing, 24 = midnight
    kind: str = "restaurant"                    # restaurant, bar or dessert
    meals: set = field(default_factory=lambda: {"dinner"})   # breakfast, brunch, lunch, dinner


@dataclass
class Request:
    """What the group wants. extract.py has the AI fill this in from messages."""
    party_size: int
    max_price: int | None = None                      # lowest budget in the group
    neighborhoods: set = field(default_factory=set)   # any of these is fine
    subway_lines: set = field(default_factory=set)    # or near any of these
    diets: set = field(default_factory=set)           # all of these are required
    open_until: float | None = None                   # 24 = midnight, 25 = 1am
    kind: str = "restaurant"                          # restaurant, bar or dessert
    meal: str = "dinner"                              # only checked for restaurants


def load_restaurants(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [
            Restaurant(
                name=row["name"].strip(),
                neighborhood=row["neighborhood"].strip(),
                subway_lines=_split(row["subway_lines"]),
                price_per_person=_number(row, "price_per_person"),
                diets=_split(row["diets"]),
                max_party=_number(row, "max_party"),
                cuisine=row["cuisine"].strip(),
                notes=row["notes"].strip(),
                # Optional columns: the sample file doesn't have them.
                my_pick=(row.get("my_pick") or "").strip().lower() == "yes",
                reservation=(row.get("reservation") or "").strip().lower(),
                guessed=_split(row.get("guessed") or ""),
                website=(row.get("website") or "").strip(),
                hours=(row.get("hours") or "").strip(),
                closes=float(row["closes"]) if (row.get("closes") or "").strip() else None,
                kind=(row.get("type") or "").strip().lower() or "restaurant",
                # The list was built for dinner, so a blank means dinner.
                meals=_split(row.get("meals") or "") or {"dinner"},
            )
            for row in csv.DictReader(f)
            if (row["name"] or "").strip()   # skip blank rows
        ]


def problems(restaurant, request):
    """Return the rules this restaurant breaks. An empty list means it fits."""
    found = []

    if restaurant.kind != request.kind:
        found.append("wrong type")
    elif request.kind == "restaurant" and request.meal not in restaurant.meals:
        found.append(f"not open for {request.meal}")

    wanted_areas = {n.lower() for n in request.neighborhoods}
    wanted_lines = {line.lower() for line in request.subway_lines}
    if wanted_areas or wanted_lines:
        in_area = restaurant.neighborhood.lower() in wanted_areas
        on_line = bool(restaurant.subway_lines & wanted_lines)
        if not (in_area or on_line):
            found.append("wrong location")

    if request.max_price is not None and restaurant.price_per_person > request.max_price:
        found.append("over budget")

    missing = {d.lower() for d in request.diets} - restaurant.diets
    if missing:
        found.append("missing diet: " + ", ".join(sorted(missing)))

    if request.party_size > restaurant.max_party:
        found.append("group too big")

    if request.open_until is not None:
        if restaurant.closes is None:
            found.append("closing time unknown")
        elif restaurant.closes < request.open_until:
            found.append("closes too early")

    return found


def find_matches(restaurants, request):
    """Restaurants that break no rules, cheapest first."""
    fits = [r for r in restaurants if not problems(r, request)]
    return sorted(fits, key=lambda r: r.price_per_person)
