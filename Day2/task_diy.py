"""Day 2: prompts, memory and Python basics for the Craft Break workshop assistant."""
import os, json, functools
from openai import OpenAI, RateLimitError, APIConnectionError

try:
    from google.colab import userdata
    API_KEY = userdata.get("GROQ_API_KEY")
except ImportError:
    API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(api_key=API_KEY, base_url="https://api.groq.com/openai/v1")
MODEL = "openai/gpt-oss-20b"

# ---- 1. Business data as a dict (key -> value) ----
WORKSHOPS = {
    "bracelet": {"price": 150, "hours": 1},
    "painting": {"price": 250, "hours": 2},
    "pottery":  {"price": 400, "hours": 2},
}

# ---- 2. System prompt: ROLE / FACTS / RULES / FORMAT ----
SYSTEM = f"""ROLE:   You are the friendly assistant for Craft Break, a pop-up DIY workshop business in Vijayawada.
FACTS:  Workshops with price in rupees per person and duration in hours: {json.dumps(WORKSHOPS)}
        All materials are included. Open to everyone aged 12 and above, solo or in pairs.
        Sessions have 8 to 10 seats, are on weekends, and need advance booking.
RULES:  Never promise a date, time or location. If it isn't in FACTS, say "I'll check with the owner."
        Remember the customer's name and the workshop they want during the chat.
FORMAT: Under 50 words, friendly, English or Telugu matching the customer."""


# ---- 3. Decorator + function with type hints and docstring ----
def log_call(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        print(f"   [log] {func.__name__}{args} -> {result!r}")
        return result
    return wrapper


@log_call
def get_price(workshop: str, seats: int = 1) -> int:
    """Return the total price in rupees for a number of seats in a workshop."""
    return WORKSHOPS[workshop.lower().strip()]["price"] * seats


# ---- 4. Chat with memory (append, send all, trim old turns) ----
def make_chat(system: str = SYSTEM, max_turns: int = 8, **api_kwargs):
    history = [{"role": "system", "content": system}]

    def chat(user_text: str) -> str:
        history.append({"role": "user", "content": user_text})
        recent = [history[0]] + history[1:][-max_turns:]   # system + last N messages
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


# ---- 5. Experiments (your 10%) ----
def exp_prompt_parts():
    print("\n=== Prompt parts: with and without RULES ===")
    q = "Can you come to my house for a workshop in 1 hour?"
    no_rules = "\n".join(l for l in SYSTEM.splitlines() if not l.startswith(("RULES", "        Remember", "        Never", "        If it")))
    for label, prompt in (("WITHOUT rules", no_rules), ("WITH rules", SYSTEM)):
        print(f"--- {label} ---\n{make_chat(prompt, temperature=0.3)(q)}")


def exp_few_shot():
    print("\n=== Few-shot classifier: booking / question / complaint ===")
    prompt = """Classify the customer message as exactly one word: booking, question or complaint.
Message: I want to book 2 seats for pottery -> booking
Message: How long is the painting workshop? -> question
Message: My bracelet broke after one day -> complaint"""
    tests = ["Please reserve a spot for me on Saturday",
             "Is there an age limit?",
             "The session started late and it was messy",
             "Can my friend join with me?",
             "Book 4 seats for bracelet making"]
    for m in tests:
        r = client.chat.completions.create(
            model=MODEL, temperature=0,
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": f"Message: {m} ->"}])
        print(f"{m!r} => {r.choices[0].message.content.strip()}")


def exp_json_order():
    print("\n=== JSON order output ===")
    system = ("Extract the booking as JSON only, no extra text, with keys: "
              "name, workshop, seats, date, notes. Use null if missing.")
    text = "Hi I'm Sravani, please book 3 seats for painting this Saturday, one is a kid"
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
    print(chat("I'm interested in the pottery workshop."))
    print(chat("Is it suitable for beginners?"))
    print("Asking name ->", chat("What is my name?"))


def chat_loop():
    chat = make_chat(temperature=0.3)
    print("Total for 3 pottery seats:", get_price("pottery", 3))
    while True:
        text = input("You: ")
        if text.lower().strip() in ("bye", "exit", "quit"):
            print("Bot: Thank you for visiting Craft Break!")
            break
        print("Bot:", chat(text))


if __name__ == "__main__":
    exp_prompt_parts()
    exp_few_shot()
    exp_json_order()
    exp_memory_limit()
    chat_loop()
