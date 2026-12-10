"""Decide what to say next: ask a question, or show picks. Plain Python, no AI."""
from dataclasses import replace

from extract import to_request
from filter import find_matches


def transcript(turns):
    """turns is [("Group", text), ("App", question), ...].

    The model sees our questions too, so it knows what a reply like "yes" means.
    """
    return "\n".join(f"{who}: {text}" for who, text in turns)


def next_step(found, restaurants):
    """Return (question, request). question is None when there are picks to show."""
    if not found.party_size or found.party_size < 1:
        return "How many people are going?", None

    request = to_request(found)
    if find_matches(restaurants, request):
        return None, request

    # Nothing fits. Find one thing to loosen. Diets are never loosened.
    if request.max_price is not None:
        options = find_matches(restaurants, replace(request, max_price=None))
        if options:
            price = min(r.price_per_person for r in options)
            return (f"Nothing fits all of that. The cheapest match is about ${price} "
                    "per person. Is that OK?"), request

    if request.neighborhoods or request.subway_lines:
        anywhere = replace(request, neighborhoods=set(), subway_lines=set())
        if find_matches(restaurants, anywhere):
            return "Nothing fits in that area. Are you open to going anywhere?", request

    if request.open_until is not None:
        if find_matches(restaurants, replace(request, open_until=None)):
            return "Nothing I know of is open that late. Is an earlier dinner OK?", request

    return "Nothing fits all of that. What could the group change?", request
