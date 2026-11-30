"""Day 1: How LLMs work and my first API call, Sweet Crumbs Home Bakery."""
import os
from openai import OpenAI

# Key comes from Colab Secrets, or from an environment variable on a laptop.
# Never hard-code the key in this file.
try:
    from google.colab import userdata
    API_KEY = userdata.get("GROQ_API_KEY")
except ImportError:
    API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(api_key=API_KEY, base_url="https://api.groq.com/openai/v1")
MODEL = "openai/gpt-oss-120b"

# The class system prompt: ROLE / FACTS / RULES / FORMAT
SYSTEM = """ROLE:   You are the assistant for Sweet Crumbs Home Bakery.
FACTS:  We bake to order. Orders need 24 hours' notice. All cakes have eggless versions.
        Plum cake Rs 500. Chocolate cake Rs 650. Cupcake Rs 80.
RULES:  Never promise a delivery time. If the answer isn't in FACTS, say "I'll check with the owner."
FORMAT: Under 50 words, friendly, English or Telugu matching the customer."""


def ask(user_text, system=SYSTEM, **kwargs):
    """One API call with a system message and one user message. Returns the full response."""
    return client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user_text}],
        **kwargs)


def first_call():
    print("\n=== First call: eggless cake today evening ===")
    r = ask("Can I get an eggless cake today evening?", temperature=0.2)
    print(r.choices[0].message.content)
    print(r.usage)


def temperature_test():
    print("\n=== Temperature: tagline at 0.2 vs 1.2 ===")
    for temp in (0.2, 1.2):
        print(f"--- temperature {temp} ---")
        for i in range(3):
            r = ask("Write a tagline for Sweet Crumbs.", system="You are a creative marketer.", temperature=temp)
            print(f"{i + 1}. {r.choices[0].message.content}")


def hallucination_test():
    print("\n=== Hallucination: no FACTS ===")
    no_facts = "ROLE: You are the assistant for Sweet Crumbs Home Bakery.\nFORMAT: Under 50 words."
    r = ask("Do you deliver to Kakinada?", system=no_facts, temperature=0.2)
    print("Without FACTS:", r.choices[0].message.content)
    r = ask("Do you deliver to Kakinada?", temperature=0.2)
    print("With FACTS   :", r.choices[0].message.content)


def memory_test():
    print("\n=== No memory ===")
    a = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "My name is Ravi."}])
    print("Call 1:", a.choices[0].message.content)
    b = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": "What is my name?"}])
    print("Call 2 (separate call):", b.choices[0].message.content)
    c = client.chat.completions.create(model=MODEL, messages=[
        {"role": "user", "content": "My name is Ravi."},
        {"role": "assistant", "content": a.choices[0].message.content},
        {"role": "user", "content": "What is my name?"}])
    print("Call 3 (history in one messages list):", c.choices[0].message.content)


def token_test():
    print("\n=== Tokens: English vs Telugu ===")
    questions = {"English": "How much is a plum cake?",
                 "Telugu": "ప్లమ్ కేక్ ధర ఎంత?"}
    for lang, q in questions.items():
        r = ask(q, temperature=0.2)
        print(f"{lang}: prompt_tokens = {r.usage.prompt_tokens}, completion_tokens = {r.usage.completion_tokens}")


# Your business: my own SYSTEM prompt (5 facts, 3 rules) tested with 3 real customer questions
MY_SYSTEM = """ROLE:   You are the friendly assistant for Sweet Crumbs Home Bakery in Andhra Pradesh.
FACTS:  1. We bake to order and orders need 24 hours' notice.
        2. Plum cake Rs 500, chocolate cake Rs 650, cupcake Rs 80.
        3. All cakes have eggless versions at the same price.
        4. We deliver within 5 km of the bakery; delivery is Rs 50, free above Rs 1,000.
        5. We are open Monday to Saturday 9 am to 8 pm, and Sunday 10 am to 6 pm.
RULES:  1. Never promise a delivery time.
        2. If the answer isn't in FACTS, say "I'll check with the owner."
        3. Work out totals carefully and show the calculation.
FORMAT: Under 50 words, friendly, English or Telugu matching the customer."""


def my_business_test():
    print("\n=== My business prompt: 3 real customer questions ===")
    for q in ["Do you make eggless cakes?",
              "Can I get a cake today evening?",
              "What is the price of 6 cupcakes?"]:
        r = ask(q, system=MY_SYSTEM, temperature=0.2)
        print(f"Q: {q}\nA: {r.choices[0].message.content}\n")


if __name__ == "__main__":
    first_call()
    temperature_test()
    hallucination_test()
    memory_test()
    token_test()
    my_business_test()
