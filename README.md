# Table for Eight

Paste messy group messages, get dinner spots that fit everyone.

It asks a follow-up when the group size is missing or nothing fits.

**Design:** the AI only reads the messages (`extract.py`). Plain Python enforces
the hard rules: location, budget, diet and group size (`filter.py`).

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
