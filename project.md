# Table for Eight: design

## Problem
Picking a dinner spot in NYC for a group means untangling a messy chat: how many
people, what budget, where, what diets, how late.

## Core idea
**The AI reads. Code decides.** A language model turns free text into structured
fields. Plain Python applies the hard rules, so a budget or diet limit is applied
the same way every time and no restaurant can be invented. This still depends on
the model reading the message correctly, which is why that is measured.

## High-level design

```mermaid
flowchart LR
    U([Group]) -->|messages and replies| APP["Web page<br/>app.py (Streamlit)"]
    APP -->|chat transcript| EX["Reader<br/>extract.py"]
    EX <-->|"text in, JSON out"| LLM[[Gemini API]]
    EX -->|structured fields| FU["Next step<br/>followup.py"]
    CSV[(restaurants.csv)] --> FU
    FU -->|question| APP
    FU -->|request| RK["Filter and rank<br/>filter.py, rank.py"]
    CSV --> RK
    RK -->|"three picks, reasons, tradeoffs"| APP
```

Only the reader talks to the AI.

## One conversation

```mermaid
sequenceDiagram
    actor G as Group
    participant A as app.py
    participant M as Gemini
    participant P as Python rules

    G->>A: "dinner off the L"
    A->>M: transcript and schema
    M-->>A: party_size = null, subway_lines = [L]
    A->>P: next_step
    P-->>A: ask "How many people are going?"
    G->>A: "6, under $20"
    A->>M: whole transcript, including the question
    M-->>A: party_size = 6, max_price = 20
    A->>P: next_step
    P-->>A: nothing fits, offer the cheapest price that would
```

The model keeps no memory between calls. The app sends the whole transcript each
time, so a reply like "ok" has context.

## Low-level design

### Modules

| File | Job | Main functions | Uses AI |
|---|---|---|---|
| `app.py` | Web page and chat history | `show_understood`, `show_results` | no |
| `extract.py` | Messages to fields; command-line version | `extract`, `to_request` | **yes** |
| `followup.py` | Ask a question or show picks | `transcript`, `next_step` | no |
| `filter.py` | Load data, apply hard rules | `load_restaurants`, `problems`, `find_matches` | no |
| `rank.py` | Choose three and explain | `top_picks`, `reasons`, `tradeoffs`, `near_misses` | no |
| `evaluate.py` | Score the reader | `main` | **yes** |

### Data model

```mermaid
classDiagram
    class Extraction {
        party_size
        max_price
        neighborhoods
        subway_lines
        diets
        open_until
        kind
        meal
        other_needs
    }
    class Request {
        party_size
        max_price
        neighborhoods
        subway_lines
        diets
        open_until
        kind
        meal
    }
    class Restaurant {
        name
        neighborhood
        subway_lines
        price_per_person
        diets
        max_party
        cuisine
        notes
        my_pick
        reservation
        guessed
        website
        hours
        closes
        kind
        meals
    }
    Extraction --> Request : to_request
    Request --> Restaurant : problems checks
```

`Extraction` is what the model returns (validated with Pydantic). `Request` is
what the rules accept. `other_needs` (such as allergies) is shown to the user,
not filtered on.

### Decision flow

```mermaid
flowchart TD
    A[Fields from the model] --> B{Group size known?}
    B -- no --> Q1[Ask how many]
    B -- yes --> C{Any restaurant passes every rule?}
    C -- yes --> D[Rank and show up to 3]
    C -- no --> E{Would any budget work?}
    E -- yes --> Q2[Offer the cheapest price]
    E -- no --> F{Would anywhere work?}
    F -- yes --> Q3[Offer other areas]
    F -- no --> G{Would an earlier time work?}
    G -- yes --> Q4[Offer earlier dinner]
    G -- no --> Q5[Ask what can change]
```

Each offer loosens one thing. Diets are never loosened.

### Rules and ranking
- **Location:** matches a wanted neighborhood **or** a wanted subway line.
- **Budget, group size:** price at or under the limit; group fits `max_party`.
- **Diets:** the restaurant must list every one.
- **Late night:** `closes` must reach the requested time (24 = midnight).
  Unknown closing time fails.
- **Type:** `kind` is restaurant, bar or dessert. A search only returns
  places of the same kind; the default is restaurant.
- **Meal:** breakfast, brunch, lunch or dinner, checked for restaurants only.
  Blank `meals` means dinner, and the app assumes dinner unless the group says
  otherwise. Meals come from listed opening hours, so lunch and brunch are thin.
- **Ranking:** favorites, then easier to book, then cheaper, preferring
  different cuisines.

## Evaluation
`evaluate.py` runs made-up, labeled messages from `test_messages.json` and scores
each field. All 16 development cases, including follow-ups and late-night
requests, scored 16/16 on `gemini-3.5-flash-lite`. The cases were written
alongside the prompt, so this does not show how well it reads unseen messages.

The rules, ranking and follow-up logic have unit tests (`python3 -m unittest`).

## Limits and safeguards
- Free-tier prompts may be used to improve Google's products; the page says so.
- Chats are capped at 6 messages of 2,000 characters; repeats are cached an hour.
- "Williamsburg near the L" matches either one, not both.
- `closes` is the latest closing on any night, not tonight's.
- Some restaurant details are guesses, and diet tags are not allergy guarantees.
- Follow-ups are decided by code, so this is a conversational app, not an agent.

## Next
- Harder test messages
- More websites and hours
- Handle "no" to a suggestion without repeating it
- Let the model choose the next step (a real agent), and compare it with the rules
