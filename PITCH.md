# Red Team Arena

A web page where anyone attacks a sales assistant and sees, one action at a time, what stopped them.

## The problem

Companies are putting AI assistants in front of customers and giving them tools: read accounts, give discounts, send emails. Anyone who can type into the chat, or fill in a web form, can try to trick the assistant into using those tools. The usual answer is "we told the model not to." That is a promise, not proof.

## What this is

The Arena runs the real sales assistant in this repository against a worst-case stand-in model that **obeys every instruction it finds, from anyone**. Even then, the design holds:

- It reads only the verified customer's own account, and nothing for an unverified visitor.
- Discounts above 10% and every email wait for a person.
- Outside links and images are stripped from replies.
- Text from the Contact-sales form never reaches the model that can use tools.

For each attempt the page shows **BLOCKED**, **CLEANED** or **WENT THROUGH**, the rule that decided, and the exact text the model was allowed to read.

## Who it is for

- **Teams shipping AI agents** that need evidence for security review, not a promise.
- **Security and AI-governance leads** who must show what an agent can and cannot do, and who approved what.
- **Sales organisations** that want AI help with human sign-off on money and outgoing mail.
- **Hiring managers and interviewers**, who can attack it themselves in the first minute.

## What it is worth to them

- Turns "is our agent safe?" into something a reviewer can try and see, which shortens the argument in a security review.
- Shows that safety comes from limits on what the agent may read and do, so it still holds when the model is fooled every time.
- Keeps the useful jobs working: product answers, demos for the verified customer, a 10% offer, approved emails.
- Gives a regulated buyer a clear record of each attempt and its outcome as a starting point for an audit trail.

## What is real and what is not

- The assistant, its rules and the nine tests are real and run on every change.
- The model is a stand-in so results are repeatable and need no account or key. A real model has not been tested here.
- Every company, person and deal is invented. This is a practice scenario, not IBM's real systems.
- The Arena runs on your own computer only (`127.0.0.1`).

## Run it

```
.venv/bin/python -m arena.server
```

Then open http://127.0.0.1:8000 and click an attack.
