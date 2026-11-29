"""Day 4: tools, structured output and Google Sheets for the Craft Break studio assistant.
Run in Google Colab (the Google Sheets login uses Colab's auth)."""
import os
from typing import Literal, Optional

from google.colab import userdata, auth
os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")

from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from pydantic import BaseModel, Field
import gspread
from google.auth import default

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)

# ---------- 1. Google Sheet (bookings log) ----------
auth.authenticate_user()
creds, _ = default()
gc = gspread.authorize(creds)
SHEET_NAME = "Craft Break Bookings"
try:
    sh = gc.open(SHEET_NAME)          # reuse the sheet if it already exists
    ws = sh.sheet1
except gspread.SpreadsheetNotFound:
    sh = gc.create(SHEET_NAME)
    ws = sh.sheet1
    ws.append_row(["name", "activity", "people", "day", "notes", "total"])
print("Sheet ready:", sh.url)

# ---------- 2. Data and the structured record ----------
PRICES = {"bracelet": 150, "painting": 250, "pottery": 400}   # Rs per person
CAPACITY = 20


class Booking(BaseModel):
    """A reservation taken from a customer's chat message."""
    name: str = Field(description="Customer's first name")
    activity: Literal["bracelet", "painting", "pottery"] = Field(description="Activity they want")
    people: int = Field(description="How many people are coming", ge=1)
    day: str = Field(description="Day or date the customer said")
    notes: Optional[str] = Field(default=None, description="Anything special, like a birthday or a kid")


# ---------- 3. Tools ----------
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


# ---------- 4. The agent ----------
SYSTEM = """ROLE:   You are the friendly booking assistant for Craft Break, a DIY fun studio in Vijayawada.
FACTS:  Walk-ins are welcome. Materials are included. Everyone is welcome: solo, couples, friends and families.
        Location and exact opening hours are not decided yet.
RULES:  Always use get_price for prices and check_group for group rules; never guess them.
        Before log_booking, make sure you have name, activity, number of people and day; ask for anything missing.
        After saving, read the booking back with the total. Remember the customer's name during the chat.
        If something isn't known, say "I'll check with the owner."
FORMAT: Under 60 words, friendly, English or Telugu matching the customer."""

agent = create_agent(model=llm, tools=[get_price, check_group, log_booking], system_prompt=SYSTEM)
history = []


def chat(text: str) -> str:
    global history
    try:
        result = agent.invoke({"messages": history + [{"role": "user", "content": text}]})
        history = result["messages"]            # keep the whole run as memory
        return history[-1].content
    except Exception as e:
        print("Agent error:", e)
        return "Sorry, I'm a little busy. Please try again in a minute."


# ---------- 5. Your experiments ----------
def structured_output_test():
    """with_structured_output on 5 messy messages."""
    extractor = llm.with_structured_output(Booking)
    messy = [
        "hi this is sravani, 3 of us want pottery this sat, one is a kid",
        "Ravi here. bracelet making for 2 on sunday pls",
        "book painting tmrw for me and my gf. my name is kiran, its her birthday",
        "Anjali, 8 people, painting, 12 dec",
        "I want to book pottery",          # missing fields: what happens?
    ]
    for m in messy:
        print("\nMessage:", m)
        try:
            print("  ->", extractor.invoke(m))
        except Exception as e:
            print("  -> could not extract:", str(e)[:150])


def break_it_test():
    """Rename a tool to tool1 with a useless docstring. Does the agent still pick it?"""
    @tool
    def tool1(activity: str, people: int = 1) -> str:
        """does stuff"""
        return get_price.invoke({"activity": activity, "people": people})

    bad_agent = create_agent(model=llm, tools=[tool1, check_group, log_booking], system_prompt=SYSTEM)
    r = bad_agent.invoke({"messages": [{"role": "user", "content": "How much for 3 people for pottery?"}]})
    for m in r["messages"]:
        m.pretty_print()


def read_the_trace():
    """Show every step for one question and count the tool calls and model calls."""
    r = agent.invoke({"messages": [{"role": "user", "content": "I'm Ravi, 4 people for pottery this Saturday. Price? Then book it."}]})
    for m in r["messages"]:
        m.pretty_print()
    tool_calls = sum(1 for m in r["messages"] if m.type == "tool")
    model_calls = sum(1 for m in r["messages"] if m.type == "ai")
    print(f"\nTool calls: {tool_calls} | Model calls: {model_calls}")


if __name__ == "__main__":
    print(chat("Do you take couples? How much is painting for 2 people?"))
    print(chat("I'm Ravi. Please book painting for 2 on 5 Dec."))      # check your sheet!
    print(chat("What's my name?"))
    # Run these one at a time and note what you see:
    # structured_output_test()
    # break_it_test()
    # read_the_trace()
