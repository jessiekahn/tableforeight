# Table for Eight

Paste messy group messages, get dinner spots that fit everyone.

**Try it:** https://tableforeight.streamlit.app

## How it works

1. **The AI reads.** Gemini turns the messages into structured fields: group
   size, budget, location, diet, how late you need it open, and whether you want
   a restaurant, a bar or dessert, and which meal (`extract.py`).
2. **Code decides.** Plain Python drops any restaurant that breaks one of those
   rules (`filter.py`).
3. **Top three.** The matches are ranked and shown with reasons and tradeoffs
   (`rank.py`).

If the group size is missing or nothing fits, it asks a follow-up
(`followup.py`). It never drops a diet need to find a match.

## Run it

    source .venv/bin/activate
    pip install -r requirements.txt
    export GEMINI_API_KEY="..."
    streamlit run app.py

## Check it

    python3 -m unittest      # the rules (no AI, no key needed)
    python3 evaluate.py      # how accurately the AI reads messages

Diet tags are not allergy guarantees. Confirm with the restaurant.

## Data

`restaurants.csv` is my own list. Some details are guesses (see the `guessed`
column), and hours come from online listings, so check before you go.
The `type` column is restaurant, bar or dessert; `meals` lists when a
restaurant serves (blank means dinner).
