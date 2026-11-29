# Day 5: Memory and RAG, an agent that remembers and looks things up

**Business:** Craft Break, a DIY fun studio in Vijayawada where people walk in to make things and relax.

## What I built
- `facts.txt` with 20 facts about my business, one fact per line, loaded into a ChromaDB collection.
- A `search_facts` tool whose docstring lists the topics it covers (pets, food, groups, booking, timings, location).
- The Day 4 tools (`get_price`, `check_group`, `log_booking`) plus `search_facts`, in one agent.
- Memory per customer using a checkpointer (`InMemorySaver`) and one `thread_id` per conversation.
- `tests.csv` with 12 questions (my 10 customer questions plus 2 the facts don't cover) and `run_tests()`.

## How to run
Run `task.py` in Google Colab with `facts.txt` and `tests.csv` in the same folder.
Install first: `pip install chromadb langgraph langchain langchain-groq gspread`. `GROQ_API_KEY` must be in Colab Secrets.

### Setup problems I hit
- pip printed dependency warnings about `google-adk` and `tweepy`. They are unrelated to my project and safe to ignore.
- ChromaDB then failed with an `ImportError` about `opentelemetry`, because Colab had an older version already loaded when the install upgraded it. Restarting the session (Runtime -> Restart session) and running only `task.py` fixed it.

## Results

### Knowledge base
- ChromaDB stored 20 facts.
- Test search: "Can I bring my dog?" returned the pets fact ("Pets are not allowed inside, except service animals") and the snacks fact. The word "dog" is not in either fact, so the search matches by meaning, not by keywords.
- The first run downloaded a small embedding model (`all-MiniLM-L6-v2`, about 79 MB), which turns text into numbers that capture meaning.

### Memory + RAG chat
1. "Hi, I'm Ravi. Can I bring my dog, and do you allow snacks?" -> The agent said pets are not allowed inside except service animals, and that outside snacks and water are welcome if the tables are kept tidy. It asked which activity and how many people. Both answers came from `facts.txt`, with nothing invented.
2. "What's my name, and what did I ask about?" -> "Your name is Ravi, and you asked if you can bring your dog and whether snacks are allowed." This shows the thread remembering earlier turns while the knowledge base still works.

## Tests (planned, not run yet)
1. **Two threads** (`two_thread_test()`): check that a second customer does not know the first customer's name.
2. **Break it** (`break_it_test()`): ask things the facts do not cover (pottery kits, air conditioning, refunds) and see whether it says "I'll check with the owner" or makes something up.
3. **Sign-off** (`run_tests()`): run all 12 tests and record the pass rate (aim for at least 80%).

Results of 1 to 3: *not run yet.*

## What I learned so far
- RAG means search first, then answer only from what was found, so the prompt does not have to carry every fact.
- Embeddings turn text into numbers, so similar meanings land close together, and "dog" can find a fact about "pets".
- A checkpointer plus a `thread_id` gives each customer their own memory.
- A tool docstring that lists the topics it covers helps the model decide when to search.
- Library versions can clash in Colab. A restart often fixes import errors, and the warnings can be safe to ignore.


