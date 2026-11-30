# Day 2: Prompts, memory and the Python agents need

**Business:** Sweet Crumbs Home Bakery (class project).

## What I built
- The menu as a Python dict (`MENU`), and a system prompt in four parts (ROLE / FACTS / RULES / FORMAT) built from it.
- `get_price()` with type hints, a docstring and a `@log_call` decorator.
- A chatbot with memory: append, send all, trim old turns (`max_turns`), with `try / except` for rate limits and connection errors.
- `test.csv`: my first test file, with 13 customer questions (the 5 from class plus 8 that I wrote).

## How to run
1. `pip install openai`, with `GROQ_API_KEY` in Colab Secrets (or an environment variable on a laptop).
2. `python task.py` runs the experiments, then starts the chat loop (type `bye` to stop).

## Test it like a customer
Say my name, ask for an eggless chocolate cake for tomorrow, ask the price for two, then ask "what did I order?".
It should remember the name and the order, quote Rs 1,300, and never promise a delivery time.
- Result:

## My 13 customer questions (test.csv)
| Question | What the bot should do (expected, not yet tested) |
|---|---|
| How much is a plum cake? | Rs 500 |
| Do you make eggless cakes? | Yes, all cakes, same price |
| Can I get a cake today evening? | No, 24 hours' notice |
| Do you deliver to Kakinada? | Check with the owner (no delivery fact) |
| What is the price of 6 cupcakes? | Rs 480 |
| Do you sell Choco lava cake | Not on the menu, suggest chocolate cake |
| How can I order a customised cake | Custom designs need 48 hours' notice |
| Where is your store located | Check with the owner (no location fact) |
| Can I purchase in person | Check with the owner (no walk-in fact) |
| Do you sell croissants | Not on the menu, list what is |
| How to cancel the order | Free up to 12 hours before pickup |
| How to report for wrong delivery | Check with the owner (no policy fact) |
| Do you deliver in larger scale | Check with the owner (no bulk fact) |

## Experiment results

**Prompt parts (RULES removed vs put back, "Can you deliver in 1 hour?"):**
- Without RULES: the bot said a 1-hour delivery isn't possible because of the 24 hours' notice, but ended with "we'll have it ready for you on time!", which is a soft promise I never approved.
- With RULES: it said it can't guarantee a 1-hour delivery and that it would check with the owner. This is the safe answer, because delivery is not in my FACTS.
- Learning: the 24-hour fact already made the bot careful, but the RULES are what make it admit it doesn't know and hand over to the owner.

**Few-shot classifier (3 examples, 5 new messages):**
- All 5 were classified as I expected: 2 orders, 2 questions, 1 complaint.
- "Can I add candles to my chocolate cake?" was a question, and "My cake arrived with the wrong message on it" was a complaint.
- Learning: three examples were enough to fix the output format (one word) and the categories.

**JSON output ("Hi I'm Sravani, I want 2 eggless plum cakes for 25 Dec"):**
- `json.loads` worked and gave: name = Sravani, item = "plum cakes", qty = 2, date = "25 Dec", eggless = True.
- Problem: `item` came back as "plum cakes" (plural), but my menu key is "plum cake". If this went straight into `get_price`, it would raise a `KeyError`.
- Learning: JSON gives my code a dict instead of a paragraph, but the values still need checking. `try / except` handles broken JSON, and a fixed list of allowed items (coming in Day 4) handles wrong values.

**Memory with MAX_TURNS = 2:**
- I told the bot my name, chatted for three turns, then asked "What is my name?". It said it didn't have my name.
- Why: only the last 2 messages are sent to the model, so the first message with my name was trimmed. The model has no memory of its own, so anything I don't send, it doesn't know.
- Trade-off: sending more history remembers more but uses more tokens.

**Item not on the menu (`get_price("croissant", 2)`):**
- It raised a `KeyError`, which my `try / except` caught and turned into a clear message instead of a crash.
- `get_price("cupcake", 6)` returned 480, and the decorator printed a log line.

## What I learned
- A system prompt split into ROLE / FACTS / RULES / FORMAT is easy to change, and removing the RULES shows what they do.
- A few examples (few-shot) are enough to make a model classify in a fixed format.
- Structured JSON output is useful but needs validation, such as "plum cakes" vs "plum cake".
- The model has no memory, so my code decides how much history to resend and when to trim.
- Decorators, type hints, docstrings and `try / except` make a function clear and safe to reuse as a tool.

## Before Day 3
My 10 customer questions (`test.csv`) and the catalogue dict (`MENU`).
