"""The AI step: turn messy group messages into a Request.

The model only reads the messages. filter.py decides which places fit.

Try it:  python3 extract.py     (then type the message when asked)
"""
import os
import sys
from typing import Literal

from pydantic import BaseModel, Field

from filter import Request, find_matches, load_restaurants
from rank import near_misses, reasons, tradeoffs, top_picks

# Change the model without editing code: export GEMINI_MODEL="..."
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


class Extraction(BaseModel):
    """The shape the model must answer in (structured output)."""
    party_size: int | None = Field(description="How many people are eating. null if unclear.")
    max_price: int | None = Field(description="Per-person dollar limit now in effect. If people gave different limits, the lowest. null if no number applies.")
    neighborhoods: list[str] = Field(description="Neighborhoods the group would accept.")
    subway_lines: list[str] = Field(description="Subway lines the group would accept, such as L or 6.")
    diets: list[Literal["vegetarian", "vegan", "gluten-free"]] = Field(description="Diets the restaurant must serve.")
    open_until: float | None = Field(default=None, description="How late the restaurant must be open, on a 24-hour clock: 22 is 10pm, 24 is midnight, 25 is 1am. 'Late night' with no time means 23. null if not mentioned.")
    kind: Literal["restaurant", "bar", "dessert"] = Field(default="restaurant", description="'bar' if the group wants drinks or a bar, 'dessert' for dessert, ice cream or sweets, otherwise 'restaurant'.")
    meal: Literal["breakfast", "brunch", "lunch", "dinner"] | None = Field(default=None, description="Which meal, only if the group says so. null if not mentioned.")
    other_needs: list[str] = Field(description="Allergies or other must-haves that the fields above can't hold.")


INSTRUCTIONS = """You read group chat messages about planning a dinner in New York City.
Fill in only what the messages say. Do not guess.
Later messages override earlier ones (people change their minds).
Count the sender as part of the group when they say "me and 3 friends".
Do not include places or lines that someone rules out.
Lines starting "App:" are questions this app asked. Use them to understand the
group's replies. A suggestion in an App line applies only if the group accepts it.
If the group accepts a higher price, that becomes the limit. If they agree to go
anywhere, leave neighborhoods and subway_lines empty. If they agree to eat
earlier, set open_until to null.
Set kind to bar for drinks, dessert for sweets or ice cream, otherwise restaurant.
Set meal only when the group names one (breakfast, brunch, lunch or dinner)."""


def extract(messages, known_neighborhoods=()):
    """Ask the model to read the messages. This is the only function that uses AI."""
    from google import genai   # imported here so the tests run without it

    instructions = INSTRUCTIONS
    if known_neighborhoods:
        instructions += ("\nWhen a neighborhood matches one of these, use this spelling: "
                         + ", ".join(sorted(known_neighborhoods)))

    client = genai.Client()   # reads GEMINI_API_KEY from the environment
    interaction = client.interactions.create(
        model=MODEL,
        system_instruction=instructions,
        input=messages,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": Extraction.model_json_schema(),
        },
        store=False,   # don't keep the conversation for later retrieval
    )
    # Check the answer really has the shape we asked for.
    return Extraction.model_validate_json(interaction.output_text)


def to_request(found):
    """Hand the model's answer to the plain-Python rules."""
    if not found.party_size or found.party_size < 1:
        raise ValueError("I couldn't tell how many people are going.")
    return Request(
        party_size=found.party_size,
        max_price=found.max_price,
        neighborhoods=set(found.neighborhoods),
        subway_lines=set(found.subway_lines),
        diets=set(found.diets),
        open_until=found.open_until,
        kind=found.kind,
        meal=found.meal or "dinner",   # the app assumes dinner unless told otherwise
    )


def restaurant_file():
    return "restaurants.csv" if os.path.exists("restaurants.csv") else "sample_restaurants.csv"


def main():
    # Typing at a prompt avoids the shell rewriting things like $50.
    message = sys.argv[1] if len(sys.argv) > 1 else input("Group message: ")

    path = restaurant_file()
    restaurants = load_restaurants(path)
    found = extract(message, {r.neighborhood for r in restaurants})

    print("What the AI read:")
    print(found.model_dump_json(indent=2))
    if found.other_needs:
        print("\nCheck these with the restaurant yourself:", ", ".join(found.other_needs))

    try:
        request = to_request(found)
    except ValueError as error:
        sys.exit(f"\n{error}")

    matches = find_matches(restaurants, request)
    print(f"\n{len(matches)} places fit (from {path}).")
    for number, r in enumerate(top_picks(restaurants, request), start=1):
        print(f"\n{number}. {r.name} ({r.neighborhood}, {r.cuisine}, about ${r.price_per_person})")
        print("   Why:", "; ".join(reasons(r, request)) or "fits every rule")
        if tradeoffs(r, request):
            print("   Know:", "; ".join(tradeoffs(r, request)))
        if r.website:
            print("   Website:", r.website)

    if len(matches) < 3:
        print("\nClose, but each breaks one rule:")
        for r, broken in near_misses(restaurants, request):
            print(f"  {r.name} (about ${r.price_per_person}): {broken}")


if __name__ == "__main__":
    main()
