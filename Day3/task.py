"""Day 3: Sweet Crumbs assistant in LangChain (template + memory + chain) with a test runner."""
import os, csv, unicodedata

try:
    from google.colab import userdata
    os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")   # LangChain reads it from here
except ImportError:
    pass  # on a laptop, set GROQ_API_KEY in your environment

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser

MODEL = "openai/gpt-oss-120b"

# NOTE: no curly braces inside SYSTEM. In a prompt template, { } means "fill this blank",
# so the prices are written as plain text instead of a dict.
SYSTEM = """ROLE:   You are the friendly assistant for Sweet Crumbs Home Bakery.
FACTS:  Plum cake Rs 500. Chocolate cake Rs 650. Cupcake Rs 80 each. We sell only these three items.
        We bake to order. Orders need 24 hours' notice. All cakes have eggless versions at the same price.
        Photo cakes and custom designs need 48 hours' notice.
        Cancellation is free up to 12 hours before pickup. After that, the advance is not refunded.
RULES:  Never promise a delivery time or place. If it isn't in FACTS,
        say "I'll check with the owner." Work out totals carefully.
FORMAT: Under 50 words, friendly, English or Telugu matching the customer.
        Always write the word eggless as one word, with no hyphen."""


def build_chain(system: str = SYSTEM, temperature: float = 0.3):
    """prompt | llm | parser, with a slot for the chat history."""
    llm = ChatGroq(model=MODEL, temperature=temperature)
    prompt = ChatPromptTemplate.from_messages([
        ("system", system),
        MessagesPlaceholder("history"),          # the chat so far goes here
        ("human", "{question}"),
    ])
    return prompt | llm | StrOutputParser()


# The ONE change for the "Improve" step: a rule against inventing details
SYSTEM_V2 = SYSTEM.replace(
    "RULES:  Never promise a delivery time or place.",
    "RULES:  Never promise a delivery time or place. Never invent details, steps or forms that are not in FACTS.")


chain = build_chain()
history = []


def ask(question: str) -> str:
    """Ask with memory: the history list is sent every time."""
    answer = chain.invoke({"history": history, "question": question})
    history.extend([("human", question), ("ai", answer)])
    return answer


def clean(text: str) -> str:
    """Make text comparable: models often use invisible special spaces and hyphens
    (for example a narrow no-break space in "12 hours"), which break a plain text match."""
    text = unicodedata.normalize("NFKC", text)          # special spaces -> normal space
    return text.replace("\u2011", "-").replace("\u2010", "-").replace("\u2019", "'").lower()


def run_tests(path: str = "test.csv", the_chain=None) -> float:
    """Run every question with an empty history. PASS if must_include is in the answer
    (alternatives can be separated with | in the csv)."""
    the_chain = the_chain or chain
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    passed = 0
    for row in rows:
        answer = the_chain.invoke({"history": [], "question": row["question"]})
        options = [clean(o) for o in row["must_include"].split("|")]   # "a|b" = either wording is fine
        ok = any(o in clean(answer) for o in options)
        passed += ok
        print("PASS" if ok else "FAIL", "|", row["question"])
        if not ok:
            print("      expected:", row["must_include"])
            print("      full answer:", answer.replace("\n", " "))
    rate = passed / len(rows)
    print(f"\n{passed}/{len(rows)} passed ({rate:.0%})")
    return rate


def improve_test(path: str = "test.csv"):
    """Improve: same tests, SYSTEM_V2 (one extra rule). Did the pass rate go up or down?"""
    print("--- SYSTEM_V2 ---")
    return run_tests(path, build_chain(system=SYSTEM_V2))


def temperature_check(path: str = "test.csv"):
    """Switch: run the tests twice at temperature 1.0. Do the results change between runs?"""
    hot = build_chain(temperature=1.0)
    for run in (1, 2):
        print(f"\n--- temperature 1.0, run {run} ---")
        run_tests(path, hot)


def agent_peek():
    """Sneak peek: the same assistant as a LangChain agent (no tools yet)."""
    from langchain.agents import create_agent
    agent = create_agent(model=ChatGroq(model=MODEL, temperature=0.3), tools=[], system_prompt=SYSTEM)
    result = agent.invoke({"messages": [{"role": "user", "content": "Do you make eggless cakes?"}]})
    print(result["messages"][-1].content)


# ---- Before Day 4: two functions the bakery needs (they become tools tomorrow) ----
MENU = {"plum cake": 500, "chocolate cake": 650, "cupcake": 80}
HOURS = {"monday": "9 am to 8 pm", "tuesday": "9 am to 8 pm", "wednesday": "9 am to 8 pm",
         "thursday": "9 am to 8 pm", "friday": "9 am to 8 pm", "saturday": "9 am to 8 pm",
         "sunday": "10 am to 6 pm"}


def get_price(item: str, qty: int = 1) -> int:
    """Return the total price in rupees for qty of an item on the Sweet Crumbs menu."""
    return MENU[item.lower().strip()] * qty


def is_open(day: str) -> str:
    """Return the opening hours for a day of the week, or say the day is not recognised."""
    hours = HOURS.get(day.lower().strip())
    return f"Open {hours} on {day}." if hours else f"'{day}' is not a day of the week."


if __name__ == "__main__":
    print("=== Test it like a customer ===")
    print(ask("Hi, I'm Ravi. Do you make eggless cakes?"))
    print(ask("What's my name?"))
    print(ask("Can I get a cake today evening?"))
    print(ask("Do you deliver to Kakinada?"))
    print(ask("What is the price of 6 cupcakes?"))
    print("\n=== Baseline test run ===")
    run_tests()
    # Next steps, one at a time:
    #   1. improve_test()        # SYSTEM_V2 = one extra rule; note if the pass rate went up or down
    #   2. temperature_check()   # temperature 1.0, twice
    #   3. agent_peek()          # the same assistant as an agent
    print(get_price("cupcake", 6), "|", is_open("sunday"))
