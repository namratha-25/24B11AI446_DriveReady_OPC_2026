# Day 6: Workflows, planning and LangGraph

**Business:** Craft Break, a DIY fun studio in Vijayawada where people walk in to make things and relax.

## My workflow (the drawing)
Add a photo of my paper drawing here as `workflow-drawing.jpg`. Diamonds mark decisions.

```
customer message -> classify (decision)
   faq      -> FAQ agent (search_facts, get_price, check_group) -> reply
   booking  -> booking agent (get_price, check_group, log_booking) -> reply
   event    -> plain code: "the owner will confirm" -> reply
   other    -> greeting reply
```

## What I built
- `StudioState` (TypedDict) with `message`, `intent` and `reply`.
- A classifier (`with_structured_output`) with four `Literal` intents: booking, faq, event, other.
- Five nodes (classify, faq, booking, event, other) and one conditional edge that routes by intent.
- Two focused agents (FAQ and booking) inside the workflow, and one plain-code node (event) that needs no LLM.
- `draw()` saves `workflow.mmd` and shows the graph, `run_paths()` streams every path to `streamed_output.txt`.

## How to run
Run `task.py` in Google Colab with `facts.txt` in the same folder.
`pip install chromadb langgraph langchain langchain-groq gspread` first. `GROQ_API_KEY` must be in Colab Secrets.
Note: the booking test saves a real row in my Google Sheet.

## Results

### Problems I hit and how I fixed them
1. **`BadRequestError` (400) in `classify`.** The model replied with a tool called `intent`, but the tool Groq expected was named `Intent` (my class name), and Groq rejects mismatched names. The message "Can we book the whole studio for my birthday?" triggered it, and the answer itself was correct (`event`).
   - Fix: `with_structured_output(Intent, method="json_schema")`, which does not depend on a tool name, plus one retry in `classify` that prints a warning.
2. **One parse error on the next run.** The model once returned the schema instead of an answer ("Failed to parse Intent..."). The retry handled it and every message still got an intent.

### Each branch tested (message -> intent -> reply)
- **faq:** "How much is pottery for 3 people?" -> faq -> "Pottery for 3 people costs Rs 1200."
- **faq:** "Do you allow pets?" -> faq -> pets are not allowed inside, except service animals.
- **booking:** "I'm Ravi, book painting for 2 on 5 Dec" -> booking -> saved, total Rs 500 (this adds a row to my Google Sheet).
- **event:** "Can we book the whole studio for my birthday?" -> event -> the plain-code reply saying the owner confirms and asking for name, date and guests (no LLM used).
- **other:** "Good morning!" and "hi" -> other -> the greeting reply.

### Hard-to-sort messages
- "Can 2 of us come tomorrow evening?" -> **booking**. The reply asked for a name and activity. This is a judgment call: it is also a walk-in question (groups under 6 do not need a reservation), so faq would be defensible.
- "hi" -> other (correct).
- "Nenu pottery book cheyyali, 2 mandi, Sunday" (Telugu-English mix) -> booking (correct). The agent asked for my name before saving.

### What I could change to fix a route
To send walk-in questions like "Can 2 of us come tomorrow evening?" to faq, I could add "asks whether they can come or walk in" to the faq `Field(description=...)` or add a few-shot example. I have not made this change yet.

### Drawing vs generated graph
The generated graph shows START -> classify -> (booking / event / faq / other) -> END, with dotted lines for the conditional edges.
Compared with my paper drawing: *to fill in (any arrow I had to fix).*

### Files from this run
`streamed_output.txt` (the streamed steps for all 8 messages) and `workflow.mmd` (the graph as Mermaid text).

## Steps where the owner must say yes (for Day 7)
Draft from my decisions so far, to review and change:
- Whole-day venue bookings and celebrations (price and availability).
- Groups of more than 20 people.
- Discounts of any kind.
- Refunds and cancellations (policy not decided yet).

## What I learned
-

