# Day 2: Prompts, memory and the Python agents need

**Business:** Craft Break, pop-up DIY workshops in Vijayawada (bracelets, pottery, painting).

## What I built
- Workshop catalogue as a Python dict (price and duration for each workshop).
- A system prompt with ROLE / FACTS / RULES / FORMAT, built from the dict.
- `get_price()` with type hints, a docstring and a `@log_call` decorator.
- A chatbot that remembers by appending messages, sending them all, and trimming old turns (`max_turns`).
- `try / except` so rate limits and connection errors give a polite reply instead of crashing.

## How to run
1. `pip install openai`, with `GROQ_API_KEY` in Colab Secrets (or as an environment variable locally).
2. `python task.py` runs four experiments, then starts the chat loop (type `bye` to stop).

## Experiment results

**1. Prompt parts: with vs without RULES** (question: "Can you come to my house for a workshop in 1 hour?")
- Without rules, the bot invented policy. It said bookings need "a few days' notice", which is not in my facts, and offered to reserve a seat for a home visit.
- With rules, it said it doesn't offer home workshops and "I'll check with the owner."
- Learning: the RULES section is what stops the bot from making promises I never approved. The reply with rules was a little awkward (it said no and then said it would check), so the wording of the rule can be improved.

**2. Few-shot classifier** (booking / question / complaint, 3 examples, 5 new messages)
- All 5 messages were classified in the way I expected: 2 bookings, 2 questions, 1 complaint.
- "Can my friend join with me?" was labelled a question, which seems reasonable.
- Learning: just 3 examples were enough to fix the output format (one word) and the categories.

**3. JSON output** ("Hi I'm Sravani, please book 3 seats for painting this Saturday, one is a kid")
- `json.loads` worked and gave: name = Sravani, workshop = painting, seats = 3, date = "this Saturday", notes = "one is a kid".
- Learning: JSON gives my code a dict it can save to a sheet, instead of a paragraph it has to read. `try / except` handles the cases where the model adds extra text and parsing fails.

**4. Memory with MAX_TURNS = 2**
- I told the bot my name in the first message, chatted for three turns, then asked "What is my name?". It said it didn't know my name.
- Why: only the last 2 messages are sent to the model, so the first message (with my name) was trimmed. The model has no memory of its own, so anything I don't send, it doesn't know.
- Trade-off: sending more history remembers more but uses more tokens.

## Test as a customer (chat loop)
- `get_price('pottery', 3)` returned 1200, which is correct (3 x Rs 400), and the decorator printed a log line.
- "Can I come with my friend?" gave a correct answer from my facts (12+, pairs allowed, book in advance).
- "Do you have workshop in Hyderabad?" gave "I'll check with the owner", as my rules say.

## What I learned
- A good system prompt (role, facts, rules, format) controls what the bot will and won't say.
- LLMs have no memory, so my code keeps the chat history and decides how much to resend.
- Structured output (JSON) lets the bot's answers be used by other code.
- Decorators, type hints, docstrings and `try / except` make functions clear and safe to reuse as tools.


