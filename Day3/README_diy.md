# Day 3: My first agent, what an agent is, and LangChain

**Business:** Craft Break, a DIY fun studio in Vijayawada where people walk in to make things and relax.

## What I built
- The assistant as a LangChain chain: prompt template + memory placeholder | LLM | output parser.
- A `SYSTEM` prompt (ROLE / FACTS / RULES / FORMAT) for my studio.
- `tests.csv` with my 10 real customer questions and a `must_include` word for each.
- `run_tests()` that runs every question with a fresh history and prints the pass rate.

## How to run
1. `pip install langchain langchain-groq`, with `GROQ_API_KEY` in Colab Secrets (or an environment variable).
2. Keep `tests.csv` in the same folder as `task.py`, then run `python task.py`.

## Baseline results (first run)
**Pass rate: 8/10 (80%)**

| Question | Result |
|---|---|
| Can I come with my boyfriend? | FAIL |
| Are there any restrictions for pets? | PASS |
| How long can I spend? | PASS |
| Hourly charge or single time payment? | PASS |
| What products do you use? | FAIL |
| Where are your workshops located? | PASS |
| How to book a reservation? | PASS |
| Can I get food there? If not can I bring my own snacks? | PASS |
| Can I get my whole friend group? What is your maximum capacity? | PASS |
| Can we book the venue for the whole day and use it for celebrations? | PASS |

## Why the two tests failed
1. **"Can I come with my boyfriend?"** The answer was correct ("Absolutely! Everyone's welcome: solo, couples, friends, or families") but it did not contain the word "yes", which my test required. The test was too strict, not the bot.
2. **"What products do you use?"** This is a real failure. My facts only say "Materials are included", but the bot invented details such as "studio-grade supplies" and "glossy beads". This is hallucination, the same problem as Day 1: when a fact is missing, the model fills the gap with a confident guess.

## Memory check
I said "Hi, I'm Ravi" and then asked "What's my name?". The bot did not remember my name, even though the chain sends the history. The reason is my prompt: the RULES only said "if it isn't in FACTS, say I'll check with the owner", so the model treated the customer's name as something it was not allowed to use. My Day 2 prompt had a line telling it to remember the customer's name, and I left it out in Day 3.

## Planned improvements (options, not yet run)
I will change one thing at a time and re-run, so I can see which change caused which effect.

1. **Fix the hallucination.** Add to RULES: `Never describe the brand, quality or type of materials beyond what FACTS say. If asked, say "I'll check with the owner."` Then re-run `run_tests()` and check whether "products" now passes and whether anything else changes.
2. **Fix the memory.** Add to RULES: `Remember the customer's name and details they share during the chat, and use them when asked.` Then re-run the memory check at the top of `task.py` and see if it now answers "Ravi".
3. **Fix the strict test.** Change `must_include` for the boyfriend question from `yes` to `welcome`, because the answer was already correct.
4. **Temperature test.** Uncomment `temperature_check()` in `task.py`, run the tests twice at temperature 1.0, and compare the two runs.

Results of 1 to 4: *not run yet.*

## Agent or not? Three jobs in my business
To be filled in: for each job, decide whether it needs plain code, one LLM call, or an agent.

| Job | Plain code, one LLM call, or agent? | Why |
|---|---|---|
| | | |
| | | |
| | | |

## What I learned so far
- A chain (prompt | LLM | parser) is the simplest building block, and the history list is what gives it memory.
- Tests with `must_include` show quickly whether a prompt change helps or hurts.
- A test can fail because the test is wrong, not the bot, so I need to read each failure.
- If the facts don't cover something, the model may invent an answer, so the rules must tell it what to do instead.
- Leaving a line out of a prompt can break behaviour that worked before, like remembering a name.


