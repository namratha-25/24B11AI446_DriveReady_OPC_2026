 # Day 4: Tools, structured output and Google Sheets

**Business:** Craft Break, a DIY fun studio in Vijayawada where people walk in to make things and relax.

## What I built
- Three tools: `get_price`, `check_group`, `log_booking`, each with a clear docstring.
- A Pydantic `Booking` class (name, activity, people, day, notes) that checks data before saving.
- A Google Sheet ("Craft Break Bookings") where `log_booking` saves each reservation.
- A booking agent (`create_agent`) with the three tools and a system prompt with rules.
- Group rule: more than 20 people is not saved and goes to the owner for approval.

## How to run
Run `task.py` in Google Colab (the Google Sheets login uses Colab auth). `GROQ_API_KEY` must be in Colab Secrets.
Allow the Google login popup when it asks. Use a Google account you are comfortable giving Drive access to.

## Results

### Agent chat
1. "Do you take couples? How much is painting for 2 people?" -> Yes, couples are welcome. Painting for 2 is Rs 500 (2 x Rs 250, from `get_price`). Walk-in is fine, no reservation needed (from `check_group`, since 2 people is under 6). It then asked for my name and the day.
2. "I'm Ravi. Please book painting for 2 on 5 Dec." -> It saved the booking and read it back: 2 x painting on 5 Dec for Ravi, Rs 500.
3. "What's my name?" -> "Your name is Ravi." The history from earlier turns was kept as memory.

### Google Sheet check
I opened the "Craft Break Bookings" sheet and checked the saved booking. The row shows: Ravi | painting | 2 | 5 Dec | (no notes) | 500. This confirms the full chain works: chat -> agent -> tool -> Pydantic check -> Google Sheet.

### What the tools did
- The price came from `get_price`, not from the model guessing.
- The walk-in answer came from `check_group`.
- The agent asked for the missing name and day before saving, because `log_booking` needs all fields and my rules say to ask first.

## Experiments (planned, not run yet)
1. **Structured output on 5 messy messages** (`structured_output_test()`): check which messages work and what happens with the one that has missing details.
2. **Break it** (`break_it_test()`): rename a tool to `tool1` with docstring "does stuff" and see if the agent still picks it correctly.
3. **Read the trace** (`read_the_trace()`): count the tool calls and model calls for one question.

Results of 1 to 3: *not run yet.*

## Google access note
`gspread` needs broad Google Drive permission through the Colab login, because Google does not offer a "this one sheet only" option for this method. The code only creates or opens the bookings sheet and appends rows. For safety I only approve this for code I have read, and I can remove access later in my Google account's third-party connections.

## What I learned so far
- Tools let the model do things (look up exact prices, check rules, save data) instead of guessing.
- A good tool has a clear name, type hints and a docstring that says when to use it, because the model reads the docstring to decide.
- Pydantic checks data before it is saved, so a bad booking is rejected instead of corrupting the sheet.
- Rules inside the tool (like the 20-person limit) protect the owner even if the model makes a mistake.


