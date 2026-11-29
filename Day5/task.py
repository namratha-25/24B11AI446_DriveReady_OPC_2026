"""Day 5: memory + RAG for the Craft Break studio assistant.
Run in Google Colab. Needs facts.txt and tests.csv in the same folder."""
import os, csv
from typing import Literal, Optional

from google.colab import userdata, auth
os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")

import chromadb
import gspread
from google.auth import default
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)

# ---------- 1. Bookings sheet (same as Day 4) ----------
auth.authenticate_user()
creds, _ = default()
gc = gspread.authorize(creds)
SHEET_NAME = "Craft Break Bookings"
try:
    sh = gc.open(SHEET_NAME)
    ws = sh.sheet1
except gspread.SpreadsheetNotFound:
    sh = gc.create(SHEET_NAME)
    ws = sh.sheet1
    ws.append_row(["name", "activity", "people", "day", "notes", "total"])

PRICES = {"bracelet": 150, "painting": 250, "pottery": 400}
CAPACITY = 20


class Booking(BaseModel):
    """A reservation taken from a customer's chat message."""
    name: str = Field(description="Customer's first name")
    activity: Literal["bracelet", "painting", "pottery"] = Field(description="Activity they want")
    people: int = Field(description="How many people are coming", ge=1)
    day: str = Field(description="Day or date the customer said")
    notes: Optional[str] = Field(default=None, description="Anything special")


# ---------- 2. Knowledge base: one fact per line in facts.txt -> ChromaDB ----------
FACTS = [line.strip() for line in open("facts.txt", encoding="utf-8") if line.strip()]
chroma = chromadb.Client()
facts_db = chroma.get_or_create_collection(name="craft_break_facts")
facts_db.upsert(ids=[f"fact{i}" for i in range(len(FACTS))], documents=FACTS)   # add or update
print(facts_db.count(), "facts stored")
print(facts_db.query(query_texts=["Can I bring my dog?"], n_results=2)["documents"][0])


# ---------- 3. Tools ----------
@tool
def search_facts(question: str) -> str:
    """Search Craft Break's policies and general information: pets, food and snacks, group size
    and capacity, booking steps, who can come, how long activities take, payment style,
    whole-day venue booking, location and opening hours.
    Use for any question about rules or policies, not for calculating prices."""
    results = facts_db.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])


@tool
def get_price(activity: str, people: int = 1) -> str:
    """Get the total price in rupees for an activity and number of people.
    Args:
        activity: "bracelet", "painting" or "pottery"
        people: how many people will take part
    """
    price = PRICES.get(activity.lower().strip().replace(" making", ""))
    if price is None:
        return f"'{activity}' is not on the list. We have: {', '.join(PRICES)}."
    return f"{people} x {activity} = Rs {price * people}"


@tool
def check_group(people: int) -> str:
    """Check what to do for a group of this size: walk-in, reservation or owner approval.
    Use whenever a customer mentions how many people are coming."""
    if people < 6:
        return "Walk-in is fine, no reservation needed."
    if people <= CAPACITY:
        return "Please reserve in advance for 6 or more people."
    return f"More than {CAPACITY} people needs the owner's approval. Do not save this booking."


@tool
def log_booking(name: str, activity: str, people: int, day: str, notes: str = "") -> str:
    """Save a confirmed reservation to the Bookings sheet.
    Use only when the customer has given name, activity, number of people and day.
    Do not use for groups above 20 people."""
    if people > CAPACITY:
        return "Not saved: this needs the owner's approval first."
    try:
        b = Booking(name=name, activity=activity.lower().strip(), people=people, day=day, notes=notes or None)
    except Exception as e:
        return f"Could not save the booking: {e}. Ask the customer to correct it."
    total = PRICES[b.activity] * b.people
    ws.append_row([b.name, b.activity, b.people, b.day, b.notes or "", total])
    return f"Saved: {b.people} x {b.activity} for {b.name} on {b.day}, Rs {total}."


# ---------- 4. Agent with memory (one thread per customer) ----------
SYSTEM = """ROLE:   You are the friendly booking assistant for Craft Break, a DIY fun studio in Vijayawada.
RULES:  Use get_price for prices and check_group for group rules; never guess them.
        For any policy or general question, use search_facts and answer ONLY from what it returns.
        If the answer isn't there, say "I'll check with the owner." Never invent details.
        Before log_booking, make sure you have name, activity, number of people and day; ask for anything missing.
        Remember the customer's name and details during the chat.
FORMAT: Under 60 words, friendly, English or Telugu matching the customer."""

agent = create_agent(model=llm, tools=[search_facts, get_price, check_group, log_booking],
                     system_prompt=SYSTEM, checkpointer=InMemorySaver())


def chat(thread_id: str, text: str) -> str:
    config = {"configurable": {"thread_id": thread_id}}
    try:
        result = agent.invoke({"messages": [{"role": "user", "content": text}]}, config)
        return result["messages"][-1].content
    except Exception as e:
        print("Agent error:", e)
        return "Sorry, I'm a little busy. Please try again in a minute."


# ---------- 5. Tests (fresh thread per question) and experiments ----------
def run_tests(path: str = "tests.csv") -> float:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    passed = 0
    for i, row in enumerate(rows):
        answer = chat(f"test-{i}", row["question"])
        ok = row["must_include"].lower() in answer.lower()
        passed += ok
        print("PASS" if ok else "FAIL", "|", row["question"], "->", answer[:80].replace("\n", " "))
    rate = passed / len(rows)
    print(f"\n{passed}/{len(rows)} passed ({rate:.0%})")
    return rate


def two_thread_test():
    """Memory per customer: the second customer must not know the first one's name."""
    print(chat("ravi", "Hi, I'm Ravi. Do you allow pets?"))
    print(chat("ravi", "What's my name, and can couples come?"))
    print(chat("sravani", "What's my name?"))          # a different thread: should not know Ravi


def break_it_test():
    """Ask things the facts do not cover. Does it say it will check, or make something up?"""
    for q in ["Do you sell pottery kits to take home?",
              "Is the studio air conditioned?",
              "Can I cancel and get a refund?"]:
        print("\nQ:", q, "\nA:", chat("break-it", q))


if __name__ == "__main__":
    print(chat("ravi", "Hi, I'm Ravi. Can I bring my dog, and do you allow snacks?"))
    print(chat("ravi", "What's my name, and what did I ask about?"))   # memory + RAG together
    # Run these one at a time and note what you see:
    # two_thread_test()
    # break_it_test()
    # run_tests()
