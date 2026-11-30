"""Day 3: Craft Break assistant in LangChain (template + memory + chain) with a test runner."""
import os, csv

try:
    from google.colab import userdata
    os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")   # LangChain reads it from here
except ImportError:
    pass  # locally, set GROQ_API_KEY in your environment

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser

MODEL = "openai/gpt-oss-20b"

SYSTEM = """ROLE:   You are the friendly assistant for Craft Break, a DIY fun studio in Vijayawada where people walk in to make things and relax.
FACTS:  Activities: bracelet making, pottery, painting and more.
        Payment: one entry fee per activity, not hourly. Bracelet Rs 150, painting Rs 250, pottery Rs 400. Materials are included.
        Time: each activity takes 1 to 2 hours. You can stay and relax a bit longer if the studio is not full.
        Everyone is welcome: solo, couples, friends and families.
        Walk-ins are welcome. For groups of 6 or more, please reserve in advance.
        To reserve, share your name, the activity, the number of people and the day.
        Capacity: about 20 people at a time. Larger groups need the owner's approval.
        Pets: not allowed inside, except service animals.
        Food: no food is sold. Outside snacks and water are allowed, but keep the tables clean.
        Whole-day venue booking for birthdays and celebrations: the owner confirms price and availability.
        Location and exact opening hours: not decided yet.
RULES:  Never promise a date, time, price or location that isn't in FACTS.
        If it isn't in FACTS, say "I'll check with the owner." Work out totals carefully.
FORMAT: Under 50 words, friendly, English or Telugu matching the customer."""


def build_chain(temperature: float = 0.3, system: str = SYSTEM):
    llm = ChatGroq(model=MODEL, temperature=temperature)
    prompt = ChatPromptTemplate.from_messages([
        ("system", system),
        MessagesPlaceholder("history"),          # the chat so far goes here
        ("human", "{question}"),
    ])
    return prompt | llm | StrOutputParser()


chain = build_chain()
history = []


def ask(question: str) -> str:
    """Ask with memory: the history list is sent each time."""
    answer = chain.invoke({"history": history, "question": question})
    history.extend([("human", question), ("ai", answer)])
    return answer


def run_tests(path: str = "tests.csv", the_chain=None) -> float:
    """Run every question with a fresh history; PASS if must_include is in the answer."""
    the_chain = the_chain or chain
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    passed = 0
    for row in rows:
        answer = the_chain.invoke({"history": [], "question": row["question"]})
        ok = row["must_include"].lower() in answer.lower()
        passed += ok
        print("PASS" if ok else "FAIL", "|", row["question"], "->", answer[:80].replace("\n", " "))
    rate = passed / len(rows)
    print(f"\n{passed}/{len(rows)} passed ({rate:.0%})")
    return rate


def temperature_check(path: str = "tests.csv"):
    """Run the tests twice at temperature 1.0: do the results change between runs?"""
    hot = build_chain(temperature=1.0)
    for run in (1, 2):
        print(f"\n--- temperature 1.0, run {run} ---")
        run_tests(path, hot)


def agent_peek():
    """Sneak peek: the same assistant as a LangChain agent (no tools yet)."""
    from langchain.agents import create_agent
    agent = create_agent(model=ChatGroq(model=MODEL, temperature=0.3), tools=[], system_prompt=SYSTEM)
    result = agent.invoke({"messages": [{"role": "user", "content": "Can I bring my own snacks?"}]})
    print(result["messages"][-1].content)


if __name__ == "__main__":
    print("=== Memory check ===")
    print(ask("Hi, I'm Ravi. Do you allow couples?"))
    print(ask("What's my name?"))
    print("\n=== Test run (baseline) ===")
    run_tests()
    # Next steps for you:
    #   1. Change ONE thing in SYSTEM, re-run run_tests(), note if the pass rate went up or down.
    #   2. Uncomment the line below to run the temperature 1.0 test twice.
    # temperature_check()
    # agent_peek()
