"""Day 2: prompts, memory and the Python agents need, Sweet Crumbs Home Bakery."""
import os, json, functools
from openai import OpenAI, RateLimitError, APIConnectionError

try:
    from google.colab import userdata
    API_KEY = userdata.get("GROQ_API_KEY")
except ImportError:
    API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(api_key=API_KEY, base_url="https://api.groq.com/openai/v1")
MODEL = "openai/gpt-oss-120b"

# ---- 1. The bakery's catalogue as a dict (key -> value) ----
MENU = {"plum cake": 500, "chocolate cake": 650, "cupcake": 80}

# ---- 2. System prompt in four parts, so the RULES can be removed for the experiment ----
ROLE = "ROLE:   You are the friendly assistant for Sweet Crumbs Home Bakery."
FACTS = f"""FACTS:  Menu with prices in rupees: {json.dumps(MENU)}. We sell only these three items.
        We bake to order. Orders need 24 hours' notice. All cakes have eggless versions at the same price.
        Photo cakes and custom designs need 48 hours' notice.
        Cancellation is free up to 12 hours before pickup. After that, the advance is not refunded."""
RULES = """RULES:  Never promise a delivery time. If it isn't in FACTS, say "I'll check with the owner."
        Remember the customer's name and order during the chat."""
FORMAT = """FORMAT: Under 50 words, friendly, English or Telugu matching the customer.
        Always write the word eggless as one word, with no hyphen."""


def build_system(include_rules: bool = True) -> str:
    parts = [ROLE, FACTS] + ([RULES] if include_rules else []) + [FORMAT]
    return "\n".join(parts)


SYSTEM = build_system()


# ---- 3. A decorator and a function with type hints and a docstring ----
def log_call(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        print(f"   [log] {func.__name__}{args} -> {result!r}")
        return result
    return wrapper


@log_call
def get_price(item: str, qty: int = 1) -> int:
    """Return the total price in rupees for qty of an item on the Sweet Crumbs menu."""
    return MENU[item.lower().strip()] * qty


# ---- 4. Chat with memory: append, send all, trim old turns ----
def make_chat(system: str = SYSTEM, max_turns: int = 8, **api_kwargs):
    history = [{"role": "system", "content": system}]

    def chat(user_text: str) -> str:
        history.append({"role": "user", "content": user_text})
        recent = [history[0]] + history[1:][-max_turns:]      # system + last N messages
        try:
            r = client.chat.completions.create(model=MODEL, messages=recent, **api_kwargs)
            reply = r.choices[0].message.content
        except RateLimitError:
            reply = "We're a little busy. Please try again in a minute."
        except APIConnectionError:
            reply = "I can't reach the server right now. Please try again shortly."
        history.append({"role": "assistant", "content": reply})
        return reply

    return chat


# ---- 5. Your 10%: try it different ways ----
def exp_prompt_parts():
    print("\n=== Prompt parts: RULES removed vs put back ===")
    q = "Can you deliver in 1 hour?"
    for label, include in (("WITHOUT rules", False), ("WITH rules", True)):
        print(f"--- {label} ---\n{make_chat(build_system(include), temperature=0.3)(q)}")


def exp_few_shot():
    print("\n=== Few-shot classifier: order / question / complaint ===")
    prompt = """Classify the customer message as exactly one word: order, question or complaint.
Message: Please book 2 plum cakes for Saturday -> order
Message: Do you make eggless cakes? -> question
Message: The cake I got was not what I ordered -> complaint"""
    tests = ["I want 6 cupcakes for tomorrow evening",
             "What time do you open on Sunday?",
             "My cake arrived with the wrong message on it",
             "Can I add candles to my chocolate cake?",
             "Book a chocolate cake for 24 Dec, my name is Ravi"]
    for m in tests:
        r = client.chat.completions.create(
            model=MODEL, temperature=0,
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": f"Message: {m} ->"}])
        print(f"{m!r} => {r.choices[0].message.content.strip()}")


def exp_json_order():
    print("\n=== JSON order output ===")
    system = ("Extract the order as JSON only, no extra text, with keys: "
              "name, item, qty, date, eggless (true or false). Use null if missing.")
    text = "Hi I'm Sravani, I want 2 eggless plum cakes for 25 Dec"
    r = client.chat.completions.create(model=MODEL, temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": text}])
    raw = r.choices[0].message.content
    try:
        data = json.loads(raw.strip().strip("`").removeprefix("json").strip())
        print("Parsed:", data)
    except json.JSONDecodeError:
        print("Could not parse JSON. Raw reply was:", raw)


def exp_memory_limit():
    print("\n=== Memory: MAX_TURNS = 2 ===")
    chat = make_chat(max_turns=2, temperature=0.3)
    print(chat("Hi, my name is Ravi."))
    print(chat("Do you make eggless cakes?"))
    print(chat("How much is a chocolate cake?"))
    print("Asking name ->", chat("What is my name?"))


def exp_missing_item():
    print("\n=== get_price for an item not on the menu ===")
    try:
        get_price("croissant", 2)
    except KeyError as e:
        print(f"Not on the menu: {e}. The bot should say so instead of crashing.")


def chat_loop():
    chat = make_chat(temperature=0.3)
    print("Total for 6 cupcakes:", get_price("cupcake", 6))
    while True:
        text = input("You: ")
        if text.lower().strip() in ("bye", "exit", "quit"):
            print("Bot: Thank you for visiting Sweet Crumbs!")
            break
        print("Bot:", chat(text))


if __name__ == "__main__":
    exp_prompt_parts()
    exp_few_shot()
    exp_json_order()
    exp_memory_limit()
    exp_missing_item()
    chat_loop()
