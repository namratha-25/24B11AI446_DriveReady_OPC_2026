# Day 3: My first agent, what an agent is, and LangChain

**Business:** Sweet Crumbs Home Bakery (class project).

## What I built
- The assistant as a LangChain chain: prompt template with a history slot | LLM | output parser.
- A `SYSTEM` prompt (ROLE / FACTS / RULES / FORMAT) for the bakery.
- `test.csv` with 13 customer questions and a `must_include` for each.
- `run_tests()` that runs every question with an empty history and prints the pass rate.
- Two functions for tomorrow: `get_price()` and `is_open()`, with type hints and docstrings.

## How to run
1. `pip install langchain langchain-groq`, with `GROQ_API_KEY` in Colab Secrets (or an environment variable).
2. Keep `test.csv` in the same folder as `task.py`, then run `python task.py`.

## Results

**Test it like a customer:**
- Eggless: yes, all cakes, same price. Memory: "Your name is Ravi." Same-day cake: not possible, 24 hours' notice. Kakinada: "I'll check with the owner". 6 cupcakes: Rs 480.
- All five answers were right in this chat.

**Baseline pass rate (13 questions, first run): 8/13 (62%)**

| Question | Result |
|---|---|
| How much is a plum cake? | PASS |
| Do you make eggless cakes? | PASS |
| Can I get a cake today evening? | FAIL |
| Do you deliver to Kakinada? | PASS |
| What is the price of 6 cupcakes? | PASS |
| Do you sell Choco lava cake | FAIL |
| How can I order a customised cake | FAIL |
| Where is your store located | PASS |
| Can I purchase in person | FAIL |
| Do you sell croissants | PASS |
| How to cancel the order | FAIL |
| How to report for wrong delivery | PASS |
| Do you deliver in larger scale | PASS |

**Which tests failed, and why (bad answer, or a too-strict test?):**
1. **Cake today evening (real prompt gap):** the answer was "I'll check with the owner." instead of the 24-hour rule. In my customer chat a minute earlier, the same question got the right answer, so the model's answers vary from run to run (temperature 0.3).
2. **Choco lava cake (bad test):** the answer was "We don't have a Choco lava cake on our menu." This is correct. My `must_include` word ("chocolate cake") was a poor choice, so I changed it to "menu".
3. **Customised cake (not clear yet):** the printed answer was cut off at "give us at leas...". I need the full answer to decide.
4. **Purchase in person (real hallucination):** it said "Yes! You can place your order in person at our bakery". My facts say nothing about this, so it should have said "I'll check with the owner."
5. **Cancel the order (probably a hidden-character problem):** the answer says "at least 12 hours before pickup", which looks like it contains "12 hours". Models often use an invisible special space (a narrow no-break space) between a number and the word, and that breaks a plain text match. It also invented an "order ID", which is not in my facts.

**Fixing the measuring first:** before changing the prompt, I made the test runner more reliable: it now treats special spaces and hyphens as normal ones (`clean()`), prints the full answer for every FAIL, and I corrected the Choco lava test. Changing the ruler and the prompt together would hide which change helped, so I recorded the original 8/13 above and re-ran the corrected tests as the new baseline.
- Corrected baseline pass rate (same prompt, fixed test runner): **11/13 (85%)**.
- Choco lava (test fixed), customised cake and cancel (same prompt, so the special-character theory is confirmed) now pass. "Purchase in person" also passed, but nothing was fixed for it: the model simply answered differently this time.
- Still failing: "Can I get a cake today evening?" (again "I'll check with the owner" instead of the 24-hour rule) and "Do you sell croissants" ("we don't have croissants on our menu. I'll check with the owner" is a correct answer, but my test expected the word "cupcake"). The croissants answer in the first run listed the menu and this one did not, so a correct answer has more than one wording. I updated the runner so `must_include` can hold alternatives separated by `|` (for example `menu|cupcake`) and changed Choco lava and croissants to use it.

**Improve: the ONE thing I changed in the prompt, and the new pass rate (up or down?):**
- Change: added one rule to RULES, "Never invent details, steps or forms that are not in FACTS." (`SYSTEM_V2`, run with `improve_test()`).
- New pass rate: **12/13 (92%)**, up from 11/13 (85%).
- Which tests changed: "Can I get a cake today evening?" went from FAIL to PASS, "Do you sell croissants" went from FAIL to PASS, and "Can I purchase in person" went from PASS to FAIL ("Sure! You can place your order in person...").
- What I think this means: the score went up by one test, but I cannot say the new rule caused it. The rule was aimed at inventions like the in-person answer, and that test got worse. The tests that improved (today evening, croissants) are not what the rule is about. I ran each prompt once at temperature 0.3, so a one-test difference is within normal run-to-run variation.
- What I would try next: add an explicit "not decided yet" fact for things the bakery has not said (for example "Whether customers can buy in person: not decided yet, say I'll check with the owner"), and a rule that a request sooner than 24 hours gets the 24 hours' notice answer. Then run each version several times and compare the average, not a single run.

**Switch: temperature 1.0, run twice (did the pass rate or the answers change between runs?):**
-

## Agent or not? Three jobs in my business
| Job | Plain code, one LLM call, or agent? | Why |
|---|---|---|
| | | |
| | | |
| | | |

## What I learned
-

## Before Day 4
Two functions the bakery needs, with type hints and docstrings: `get_price()` and `is_open()` (in `task.py`).
