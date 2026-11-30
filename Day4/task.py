"""Day 4: tools, structured output and Google Sheets, Sweet Crumbs Home Bakery.
Run in Google Colab (the Google Sheets login uses Colab's auth). Needs test.csv in the same folder."""
import os, csv, unicodedata
from typing import Literal

from google.colab import userdata, auth
os.environ["GROQ_API_KEY"] = userdata.get("GROQ_API_KEY")

from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from pydantic import BaseModel, Field
import gspread
from google.auth import default

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)

# ---------- 1. The orders sheet (reused if it already exists, so no duplicates) ----------
auth.authenticate_user()
creds, _ = default()
gc = gspread.authorize(creds)
SHEET_NAME = "Sweet Crumbs Orders"
try:
    sh = gc.open(SHEET_NAME)
    ws = sh.sheet1
except gspread.SpreadsheetNotFound:
    sh = gc.create(SHEET_NAME)
    ws = sh.sheet1
if not ws.get_all_values():                                   # empty sheet: add the header row
    ws.append_row(["name", "item", "qty", "date", "eggless", "total"])
print("Sheet ready:", sh.url)

# ---------- 2. Data and the Pydantic record ----------
MENU = {"plum cake": 500, "chocolate cake": 650, "cupcake": 80}
HOURS = {"monday": "9 am to 8 pm", "tuesday": "9 am to 8 pm", "wednesday": "9 am to 8 pm",
         "thursday": "9 am to 8 pm", "friday": "9 am to 8 pm", "saturday": "9 am to 8 pm",
         "sunday": "10 am to 6 pm"}


def normalise_item(item: str) -> str:
    """'Plum Cakes' -> 'plum cake'. Day 2 showed the model can return plurals the menu does not know."""
    item = item.lower().strip()
    if item not in MENU and item.endswith("s") and item[:-1] in MENU:
        item = item[:-1]
    return item


class Order(BaseModel):
    """A cake order taken from a customer's chat message."""
    name: str = Field(description="Customer's first name")
    item: Literal["plum cake", "chocolate cake", "cupcake"] = Field(description="Menu item, singular")
    qty: int = Field(description="How many", ge=1)
    date: str = Field(description="Pickup date as the customer said it")
    eggless: bool = Field(description="True if the customer asked for eggless")


# ---------- 3. Tools (the name, type hints and docstring are what the model reads) ----------
@tool
def get_price(item: str, qty: int = 1) -> str:
    """Get the total price in rupees for a quantity of one menu item.

    Args:
        item: Menu item, e.g. "plum cake", "chocolate cake" or "cupcake"
        qty: How many the customer wants (at least 1)
    """
    item = normalise_item(item)
    if qty < 1:
        return "The quantity must be at least 1."
    price = MENU.get(item)
    if price is None:
        return f"'{item}' is not on the menu. We have: {', '.join(MENU)}."
    return f"{qty} x {item} = Rs {price * qty}"


@tool
def is_open(day: str) -> str:
    """Check the bakery's opening hours for a day of the week, e.g. "sunday"."""
    hours = HOURS.get(day.lower().strip())
    return f"Open {hours} on {day}." if hours else f"'{day}' is not a day of the week."


@tool
def log_order(name: str, item: str, qty: int, date: str, eggless: bool) -> str:
    """Save a confirmed cake order to the Orders sheet.
    Use only when the customer has given their name, item, quantity and pickup date."""
    try:
        order = Order(name=name, item=normalise_item(item), qty=qty, date=date, eggless=eggless)
    except Exception as e:
        return f"Could not save the order: {str(e)[:200]}. Ask the customer to correct it."
    total = MENU[order.item] * order.qty
    ws.append_row([order.name, order.item, order.qty, order.date,
                   "yes" if order.eggless else "no", total])
    return f"Saved: {order.qty} x {order.item} for {order.name} on {order.date}, Rs {total}."


# ---------- 4. The agent ----------
SYSTEM = """ROLE:   You are the friendly order assistant for Sweet Crumbs Home Bakery.
FACTS:  We sell only plum cake, chocolate cake and cupcakes. We bake to order.
        Orders need 24 hours' notice; photo cakes and custom designs need 48 hours' notice.
        All cakes have eggless versions at the same price.
        Cancellation is free up to 12 hours before pickup. After that, the advance is not refunded.
RULES:  Always use get_price for prices and is_open for timings; never guess them.
        Before log_order, make sure you have name, item, quantity and pickup date; ask if missing.
        Never save an order for an item not on the menu or a quantity below 1; explain instead.
        After saving, read the order back with the total.
        Never promise a delivery time or place. Never invent details that are not in FACTS.
        If it isn't in FACTS, say "I'll check with the owner."
FORMAT: Under 60 words, friendly, English or Telugu matching the customer.
        Always write the word eggless as one word, with no hyphen."""

agent = create_agent(model=llm, tools=[get_price, is_open, log_order], system_prompt=SYSTEM)

history = []


def chat(text: str) -> str:
    global history
    try:
        result = agent.invoke({"messages": history + [{"role": "user", "content": text}]})
        history = result["messages"]                       # keep the whole run as memory
        return history[-1].content
    except Exception as e:
        print("Agent error:", e)
        return "Sorry, I'm a little busy. Please try again in a minute."


# ---------- 5. Tests and experiments ----------
def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return text.replace("\u2011", "-").replace("\u2010", "-").replace("\u2019", "'").lower()


def run_tests(path: str = "test.csv") -> float:
    """Same tests as Day 3, but now answered by the agent with tools (fresh conversation each time)."""
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    passed = 0
    for row in rows:
        try:
            result = agent.invoke({"messages": [{"role": "user", "content": row["question"]}]})
            answer = result["messages"][-1].content
        except Exception as e:
            answer = f"[error: {str(e)[:100]}]"
        options = [clean(o) for o in row["must_include"].split("|")]
        ok = any(o in clean(answer) for o in options)
        passed += ok
        print("PASS" if ok else "FAIL", "|", row["question"])
        if not ok:
            print("      expected:", row["must_include"])
            print("      full answer:", answer.replace("\n", " "))
    rate = passed / len(rows)
    print(f"\n{passed}/{len(rows)} passed ({rate:.0%})")
    return rate


def customer_edge_tests():
    """A donut (not on the menu), no date, and 0 cupcakes. Then check the sheet: nothing wrong may appear."""
    for q in ["Can I order 2 donuts?",
              "I'm Ravi. Please book 2 plum cakes for me.",
              "I'm Ravi. Please book 0 cupcakes for 24 Dec."]:
        result = agent.invoke({"messages": [{"role": "user", "content": q}]})
        print(f"\nQ: {q}\nA: {result['messages'][-1].content}")
    print("\nNow open the sheet and check that none of these three were saved:", sh.url)


def structured_output_test():
    """with_structured_output on 5 messy messages (json_schema mode avoids a tool-name error on Groq)."""
    extractor = llm.with_structured_output(Order, method="json_schema")
    messy = [
        "hi this is sravani, 2 plum cakes eggless for 25 dec",
        "Ravi here. 6 cupcakes pls for tmrw",
        "book chocolate cake tomorrow, name kiran, no eggs please",
        "Anjali, 12 cupcakes, 31 Dec, eggless",
        "I want a plum cake",                       # missing name and date: what happens?
    ]
    for m in messy:
        print("\nMessage:", m)
        try:
            print("  ->", extractor.invoke(m))
        except Exception as e:
            print("  -> could not extract:", str(e)[:150])


def break_it_test():
    """Rename the price tool to tool1 with the docstring 'does stuff'. Does the agent still pick it?"""
    @tool
    def tool1(item: str, qty: int = 1) -> str:
        """does stuff"""
        return get_price.invoke({"item": item, "qty": qty})

    bad_agent = create_agent(model=llm, tools=[tool1, is_open, log_order], system_prompt=SYSTEM)
    r = bad_agent.invoke({"messages": [{"role": "user", "content": "How much are 3 chocolate cakes?"}]})
    for m in r["messages"]:
        m.pretty_print()


def read_the_trace():
    """Show every step for one question and count tool calls and model calls."""
    r = agent.invoke({"messages": [{"role": "user",
        "content": "I'm Ravi. How much are 2 eggless chocolate cakes? Please book them for 24 Dec."}]})
    for m in r["messages"]:
        m.pretty_print()
    tool_calls = sum(1 for m in r["messages"] if m.type == "tool")
    model_calls = sum(1 for m in r["messages"] if m.type == "ai")
    print(f"\nTool calls: {tool_calls} | Model calls: {model_calls}")


if __name__ == "__main__":
    print(chat("Are you open on Sunday? How much are 2 chocolate cakes?"))
    print(chat("I'm Ravi. Please book 2 eggless chocolate cakes for 24 Dec."))      # check your sheet!
    # Run these one at a time, and note what you see:
    # customer_edge_tests()
    # structured_output_test()
    # break_it_test()
    # read_the_trace()
    # run_tests()
