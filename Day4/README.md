# Day 4: Tools, structured output and Google Sheets

**Business:** Sweet Crumbs Home Bakery (class project).

## What I built
- Three tools with clear docstrings: `get_price`, `is_open` and `log_order`.
- A Pydantic `Order` class (name, item, qty, date, eggless) with rules: the item must be on the menu and qty at least 1.
- A Google Sheet ("Sweet Crumbs Orders") where `log_order` saves each confirmed order as one row.
- `normalise_item()` so "plum cakes" becomes "plum cake" (the plural problem I saw in Day 2's JSON test).
- An order agent (`create_agent`) with the three tools, and `run_tests()` that answers my test questions with the agent.
- `test.csv` with 16 questions: the 13 from Day 3 plus 3 new ones (a donut, an order with no date, and 0 cupcakes).
- `facts.txt` with 20 facts about the bakery, ready for Day 5 (RAG).

## How to run
Run `task.py` in Google Colab (the Sheets login uses Colab auth). `pip install langchain langchain-groq gspread`.
`GROQ_API_KEY` must be in Colab Secrets. Keep `test.csv` in the same folder.

## Results

**Agent chat (Sunday hours, price of 2 chocolate cakes, booking for Ravi on 24 Dec):**
-

**Sheet check (did the Ravi row appear? what did it look like?):**
-

**Test it like a customer (donut, no date, 0 cupcakes): what did the agent do, and was anything wrong saved?**
-

**Structured output on 5 messy messages (which worked, and what happened with the one missing fields?):**
-

**Break it (price tool renamed to `tool1`, docstring "does stuff"): did the agent still pick the right tool?**
-

**Read the trace (how many tool calls and model calls for one question?):**
-

**Pass rate with tools (`run_tests()` on 16 questions), compared with Day 3:**
-

## Google access note
`gspread` needs broad Google Drive permission through the Colab login, because Google has no "this one sheet only" option for this method. The code only creates or opens the orders sheet and appends rows. I only approve this for code I have read.

## What I learned
-

## Before Day 5
`facts.txt` with 20 facts about the bakery, to load into a vector database (RAG).
