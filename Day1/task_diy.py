"""Day 1: first API call + experiments for Craft Break (DIY workshop business)."""
import os
from openai import OpenAI

# Key is read from Colab Secrets, or from an environment variable on your laptop.
# Never hard-code the key in this file.
try:
    from google.colab import userdata
    API_KEY = userdata.get("GROQ_API_KEY")
except ImportError:
    API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(api_key=API_KEY, base_url="https://api.groq.com/openai/v1")
MODEL = "openai/gpt-oss-20b"

SYSTEM = """You are the friendly assistant for Craft Break, a pop-up DIY workshop business in Vijayawada.
FACTS:
- Workshops: bracelet making, pottery, painting.
- Bracelet workshop: Rs 150, 1 hour. Painting: Rs 250, 2 hours. Pottery: Rs 400, 2 hours.
- All materials are included.
- Open to everyone aged 12 and above, solo or in pairs.
- Each session has 8 to 10 seats and needs booking in advance.
- Sessions are held on weekends at pop-up locations announced on Instagram.
RULES:
- If something isn't in FACTS, say "I'll check with the owner."
- Never promise a date, time or location that isn't in FACTS.
- Keep replies under 50 words and friendly."""


def ask(messages, **kwargs):
    """One API call; returns the full response object."""
    return client.chat.completions.create(model=MODEL, messages=messages, **kwargs)


def business_questions():
    print("\n=== Business questions ===")
    for q in ["How much is the bracelet workshop and what do I need to bring?",
              "Can I come with my boyfriend?",
              "Do you have a workshop in Hyderabad?"]:
        r = ask([{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}])
        print(f"Q: {q}\nA: {r.choices[0].message.content}\n")


def temperature_test():
    print("\n=== Temperature: 0.2 vs 1.2 ===")
    msgs = [{"role": "system", "content": "You are a creative marketer."},
            {"role": "user", "content": "Write a catchy tagline for Craft Break, a DIY workshop business."}]
    for temp in (0.2, 1.2):
        print(f"--- temperature {temp} ---")
        for i in range(3):
            r = ask(msgs, temperature=temp)
            print(f"{i + 1}. {r.choices[0].message.content}")


def hallucination_test():
    print("\n=== Hallucination: no FACTS ===")
    msgs = [{"role": "system", "content": "You are the assistant for Craft Break, a DIY workshop business."},
            {"role": "user", "content": "What is the price of the pottery workshop?"}]
    print(ask(msgs).choices[0].message.content)


def memory_test():
    print("\n=== No memory ===")
    a = ask([{"role": "user", "content": "My name is Ravi."}])
    print("Call 1:", a.choices[0].message.content)
    b = ask([{"role": "user", "content": "What is my name?"}])
    print("Call 2 (separate):", b.choices[0].message.content)
    c = ask([{"role": "user", "content": "My name is Ravi."},
             {"role": "assistant", "content": a.choices[0].message.content},
             {"role": "user", "content": "What is my name?"}])
    print("Call 3 (history sent):", c.choices[0].message.content)


def token_test():
    print("\n=== Tokens: English vs Telugu ===")
    questions = {"English": "How much is the bracelet workshop?",
                 "Telugu": "బ్రాస్లెట్ వర్క్‌షాప్ ధర ఎంత?"}
    for lang, q in questions.items():
        r = ask([{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}])
        print(f"{lang}: prompt_tokens = {r.usage.prompt_tokens}")


if __name__ == "__main__":
    business_questions()
    temperature_test()
    hallucination_test()
    memory_test()
    token_test()
