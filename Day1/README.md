# Day 1: How LLMs work and my first API call

**Business:** Sweet Crumbs Home Bakery (class project).

## What I did
- Created a Groq API key and stored it in Colab Secrets (never in the code).
- Made my first API call with the `OpenAI` client pointed at Groq, using a system prompt with ROLE / FACTS / RULES / FORMAT.
- Ran the four experiments (temperature, hallucination, no memory, tokens) in `task.py`.
- Wrote my own system prompt (5 facts, 3 rules) and tested it with 3 real customer questions.

## How to run
1. `pip install openai`, with `GROQ_API_KEY` in Colab Secrets (or an environment variable on a laptop).
2. `python task.py`

## Results and what I noticed

**First call ("Can I get an eggless cake today evening?"):**
- It said it needs 24 hours' notice, so today evening is not possible, and offered tomorrow. It followed the FACTS.
- The usage showed 183 prompt tokens and 178 completion tokens. Of those, 121 were `reasoning_tokens`: the model thinks before it answers, and that thinking is counted and paid for too.

**Temperature (tagline for Sweet Crumbs, 3 times at 0.2 and 3 times at 1.2):**
- At 0.2: "Tiny bites, big smiles", "Tiny Treats, Big Delight", "Little Bites, Big Delight". Similar, but not identical.
- At 1.2: "Tiny Bites, Big Delight", "Little Bites, Big Bliss", "Tiny treats, endless delight". A little more variety ("Big Bliss", "endless delight"), but the same pattern.
- The difference was smaller than I expected, so the model stays fairly consistent even at a high temperature. For prices and facts I would still use a low temperature.

**Hallucination ("Do you deliver to Kakinada?"):**
- Without FACTS it said yes, and invented "delivery is typically within 1-2 business days". Nothing in my prompt said this.
- With FACTS (and the rule "If the answer isn't in FACTS, say I'll check with the owner") it answered "I'll check with the owner."
- Learning: without facts the model fills the gap with a confident guess. Facts plus a fallback rule fix it.

**No memory:**
- Call 1 ("My name is Ravi") got a polite greeting. Call 2 (a separate call, "What is my name?") said it didn't know my name. Call 3, with the earlier messages in the same messages list, answered "Your name is Ravi."
- Learning: the model has no memory between calls. My code has to resend the history.

**Tokens (English vs Telugu):**
- English: 180 prompt tokens. Telugu: 182 prompt tokens. Only 2 more.
- The system prompt is the same in both calls and makes up most of the count, so the question itself made a small difference. Completion tokens (135 vs 54) are not comparable, because they include hidden reasoning tokens.

**My business prompt (5 facts, 3 rules), 3 customer questions:**
- "Do you make eggless cakes?" -> yes, all cakes, at the same price. (It wrote "egg-less" with a special hyphen, which matters later for my `test.csv`, because the test looks for "eggless".)
- "Can I get a cake today evening?" -> no, 24 hours' notice is needed.
- "What is the price of 6 cupcakes?" -> 6 x Rs 80 = Rs 480, correct.

## What I learned
- A system prompt with ROLE / FACTS / RULES / FORMAT controls what the bot says.
- Facts and a fallback rule stop hallucination, such as the invented Kakinada delivery.
- The model has no memory, so the history must be sent every time.
- Temperature changes variety, but with this model the effect was small.
- Reasoning models also use reasoning tokens, which count toward cost and limits.
- Small details such as a special hyphen can break a simple text test even when the answer is right.

## Before Day 2
My 10 customer questions (`test.csv` has the first 5).
