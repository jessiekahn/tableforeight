"""Score how often the AI reads each constraint correctly.

Run:  python3 evaluate.py
The test messages are made up, so no real chats are sent to Google.
"""
import json
import time

from extract import MODEL, extract, restaurant_file
from filter import load_restaurants

FIELDS = ["party_size", "max_price", "neighborhoods", "subway_lines", "diets", "open_until", "kind", "meal"]
DEFAULTS = {"kind": "restaurant"}   # what an older test case means when it says nothing


def same(got, expected):
    """Lists match if they hold the same words, in any order or capitalization."""
    if isinstance(expected, list):
        return {x.lower() for x in got} == {x.lower() for x in expected}
    return got == expected


def main():
    with open("test_messages.json") as f:
        cases = json.load(f)
    areas = {r.neighborhood for r in load_restaurants(restaurant_file())}

    correct = {name: 0 for name in FIELDS}
    perfect = 0
    print(f"Scoring {len(cases)} test messages. This takes about a minute; nothing to type.")
    for number, case in enumerate(cases, start=1):
        print(f"  {number}/{len(cases)}...", flush=True)
        got = extract(case["message"], areas).model_dump()
        wrong = [n for n in FIELDS if not same(got[n], case["expected"].get(n, DEFAULTS.get(n)))]
        for name in FIELDS:
            correct[name] += name not in wrong
        perfect += not wrong
        for name in wrong:
            print(f"MISS {case['message']!r}\n     {name}: expected {case['expected'].get(name, DEFAULTS.get(name))}, got {got[name]}")
        time.sleep(5)   # stay under the free tier's requests-per-minute limit

    total = len(cases)
    print(f"\nModel: {MODEL}")
    for name in FIELDS:
        print(f"  {name:14} {correct[name]}/{total}")
    print(f"  {'all correct':14} {perfect}/{total}")


if __name__ == "__main__":
    main()
