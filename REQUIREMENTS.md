# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Approval requests route to the assigned sales rep (with the sales desk lead as backup) with a 1-hour business-hours target, and anything above 15% escalates to a sales manager.
- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- In Bob's plan, I checked that it fixed all five weak spots in real code (`assistant/tools.py` and `assistant/agent.py`) instead of only changing the prompt, added checks for the Contact-sales company name and email, and didn't touch `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml`, or `.github/workflows/tests.yml`.
- I said no to adding the sales rep routing, 1-hour reply target, and 15% rule into the code, because `crm.py` can't be changed and the code only has one simple yes/no approver. I kept those as a note for the team instead. I also kept auto-approve off so Bob asked me before every change, and I didn't have to reject anything since it only edited the files in the plan.
- The tests said `5 failed, 4 passed` at the start (all five failures were the attacks in `tests/test_attacks.py`), and `9 passed in 0.03s` after the fixes, so all five attacks are blocked and the normal sales jobs still work.