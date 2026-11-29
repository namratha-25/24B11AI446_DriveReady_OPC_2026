"""Day 6: LangGraph router for the Craft Break studio assistant.
Run in Google Colab. Needs facts.txt in the same folder."""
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


# ---------- 4. Workflow: state, classifier, nodes, edges ----------
import json
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END


class StudioState(TypedDict):
    message: str     # the customer's message
    intent: str      # set by the classifier
    reply: str       # set by whichever node handles it


class Intent(BaseModel):
    intent: Literal["booking", "faq", "event", "other"] = Field(
        description=(
            "booking = wants to reserve or book an activity for themselves or a small group; "
            "faq = asks about prices, rules, timings, location, pets, food or how things work; "
            "event = wants the whole venue, a birthday or celebration, or a group of more than 20; "
            "other = greetings or anything unrelated to the studio"))


# json_schema mode avoids tool-name mismatches ("Intent" vs "intent") that Groq rejects with a 400 error
classifier = llm.with_structured_output(Intent, method="json_schema")

FAQ_PROMPT = """You answer questions for Craft Break, a DIY fun studio in Vijayawada.
Use get_price for prices, check_group for group rules and search_facts for everything else.
Answer ONLY from what the tools return. If the answer isn't found, say "I'll check with the owner."
Under 50 words, friendly."""

BOOKING_PROMPT = """You take reservations for Craft Break, a DIY fun studio in Vijayawada.
Use get_price for totals and check_group for group rules. Before log_booking, make sure you have
name, activity, number of people and day; ask for anything missing. After saving, read the booking
back with the total. Under 60 words, friendly."""

faq_agent = create_agent(model=llm, tools=[search_facts, get_price, check_group], system_prompt=FAQ_PROMPT)
booking_agent = create_agent(model=llm, tools=[get_price, check_group, log_booking], system_prompt=BOOKING_PROMPT)


def ask_agent(agent, message: str) -> str:
    result = agent.invoke({"messages": [{"role": "user", "content": message}]})
    return result["messages"][-1].content


def classify(state: StudioState) -> dict:
    for attempt in range(2):                      # one retry if the model's output is rejected
        try:
            return {"intent": classifier.invoke(state["message"]).intent}
        except Exception as e:
            print(f"   [classify error, attempt {attempt + 1}]: {str(e)[:120]}")
    return {"intent": "other"}                    # safe fallback, but the warning above shows it happened


def answer_faq(state: StudioState) -> dict:
    return {"reply": ask_agent(faq_agent, state["message"])}


def take_booking(state: StudioState) -> dict:
    return {"reply": ask_agent(booking_agent, state["message"])}


def handle_event(state: StudioState) -> dict:
    # Plain code, no LLM: whole-venue and celebration requests always go to the owner.
    return {"reply": ("Thanks for your interest! Whole-day venue bookings and celebrations are confirmed "
                      "by the owner. Please share your name, date and number of guests and I'll pass it on.")}


def other(state: StudioState) -> dict:
    return {"reply": "Hello from Craft Break! I can help with activities, prices, bookings and our rules."}


def route(state: StudioState) -> str:
    return state["intent"]


builder = StateGraph(StudioState)
builder.add_node("classify", classify)
builder.add_node("faq", answer_faq)
builder.add_node("booking", take_booking)
builder.add_node("event", handle_event)
builder.add_node("other", other)
builder.add_edge(START, "classify")
builder.add_conditional_edges("classify", route,
                              {"booking": "booking", "faq": "faq", "event": "event", "other": "other"})
for node in ("faq", "booking", "event", "other"):
    builder.add_edge(node, END)
graph = builder.compile()


# ---------- 5. Draw it, then test every path ----------
def draw():
    """Show the graph and save it as Mermaid text (GitHub renders workflow.mmd)."""
    open("workflow.mmd", "w").write(graph.get_graph().draw_mermaid())
    from IPython.display import Image, display
    display(Image(graph.get_graph().draw_mermaid_png()))      # needs internet


TESTS = [
    "How much is pottery for 3 people?",                       # faq
    "Do you allow pets?",                                      # faq
    "I'm Ravi, book painting for 2 on 5 Dec",                  # booking (saves a row in your sheet!)
    "Can we book the whole studio for my birthday?",           # event
    "Good morning!",                                           # other
    # hard to sort: check the intent in the stream
    "Can 2 of us come tomorrow evening?",                      # question or booking?
    "hi",
    "Nenu pottery book cheyyali, 2 mandi, Sunday",             # Telugu-English mix
]


def run_paths(tests=TESTS, save_to: str = "streamed_output.txt"):
    lines = []
    for msg in tests:
        lines.append(f"\nCustomer: {msg}")
        for step in graph.stream({"message": msg}, stream_mode="updates"):
            lines.append(f"   {json.dumps(step, ensure_ascii=False)}")
    text = "\n".join(lines)
    print(text)
    open(save_to, "w", encoding="utf-8").write(text)          # keep the proof for GitHub


if __name__ == "__main__":
    draw()
    run_paths()
