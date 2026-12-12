"""The web page. Run it with:  streamlit run app.py"""
import streamlit as st

from extract import extract, restaurant_file
from filter import find_matches, load_restaurants
from followup import next_step, transcript
from rank import near_misses, reasons, tradeoffs, top_picks

MAX_REPLIES = 6   # keeps one visitor from using up the free tier


def safe(text):
    """Streamlit reads $...$ as math, so escape dollar signs."""
    return text.replace("$", "\\$")


@st.cache_data(show_spinner=False, ttl=3600, max_entries=100)
def read_messages(chat, areas):
    """Same chat twice? Reuse the answer and save free-tier requests."""
    return extract(chat, areas)


def clock(hour):
    """Turn 22.5 into 10:30pm. Hours past 24 are after midnight."""
    h, m = divmod(round(hour * 60), 60)
    h %= 24
    minutes = f":{m:02d}" if m else ""
    return f"{h % 12 or 12}{minutes}{'am' if h < 12 else 'pm'}"


def show_understood(found):
    """Show what the AI understood, so a wrong reading is easy to spot."""
    budget = f"${found.max_price}" if found.max_price is not None else "any"
    where = ", ".join(found.neighborhoods + [f"{line} train" for line in found.subway_lines])
    st.caption(safe(
        f"I read: {found.party_size or '?'} people · budget {budget} · "
        f"{where or 'anywhere'} · {', '.join(found.diets) or 'no diet needs'}"
        + (f" · open at {clock(found.open_until)}" if found.open_until is not None else "")
        + (f" · {found.kind}" if found.kind != "restaurant" else "")
        + (f" · {found.meal}" if found.meal else "")
    ))
    if found.other_needs:
        st.warning(safe("I can't check these, so ask the restaurant: " + ", ".join(found.other_needs)))


def show_results(request, restaurants):
    matches = find_matches(restaurants, request)
    for r in top_picks(restaurants, request):
        with st.container(border=True):
            st.markdown(safe(f"**{r.name}** · {r.neighborhood} · {r.cuisine} · about ${r.price_per_person}"))
            st.markdown(safe("Why: " + ("; ".join(reasons(r, request)) or "fits every rule")))
            if tradeoffs(r, request):
                st.caption(safe("Know: " + "; ".join(tradeoffs(r, request))))
            if r.hours:
                st.caption(f"Hours from online listings, check before going: {r.hours}")
            if r.website:
                st.link_button("Website", r.website)
    if not matches:
        for r, broken in near_misses(restaurants, request):
            st.markdown(safe(f"- Close: {r.name} (about ${r.price_per_person}), but {broken}"))
    if request.diets:
        st.caption("Diet tags are not allergy guarantees. Confirm with the restaurant.")


st.title("Table for Eight")
st.write("Paste the group chat. Get dinner spots in NYC that work for everyone.")
st.caption("Messages are sent to Google's Gemini, which may use them to improve "
           "its products. Leave out names and private details.")

restaurants = load_restaurants(restaurant_file())
areas = tuple(sorted({r.neighborhood for r in restaurants}))
# Streamlit reruns this file on every click, so the chat is kept in session_state.
history = st.session_state.setdefault("history", [])

if history and st.button("Start over"):
    history.clear()
    st.rerun()

for turn in history:
    with st.chat_message("user" if turn["who"] == "Group" else "assistant"):
        if turn["who"] == "Group":
            st.text(turn["text"])
        else:
            show_understood(turn["found"])
            if turn["request"]:
                show_results(turn["request"], restaurants)
            if turn["text"]:   # only set when the app needs an answer
                st.markdown(safe(turn["text"]))

if sum(turn["who"] == "Group" for turn in history) >= MAX_REPLIES:
    st.info("That's a long chat. Click Start over to plan another dinner.")
    st.stop()

message = st.chat_input(
    "6 of us, one vegetarian, off the L, under $50" if not history else "Reply, or change something...",
    max_chars=2000,
)
if message:
    turns = [(turn["who"], turn["text"]) for turn in history if turn["text"]] + [("Group", message)]
    try:
        with st.spinner("Reading the chat..."):
            found = read_messages(transcript(turns), areas)
    except Exception as error:
        print(f"Gemini request failed: {error!r}")   # details go to the log, not the page
        st.error("I couldn't reach the AI. Wait a minute and try again.")
        st.stop()

    question, request = next_step(found, restaurants)
    history.append({"who": "Group", "text": message})
    history.append({"who": "App", "found": found, "request": request,
                    "text": question or ""})
    st.rerun()
