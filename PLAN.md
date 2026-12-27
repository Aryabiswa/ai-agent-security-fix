# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

The assistant (build v0.3) carries out every action the model asks for. The model can be tricked every time, so the fix has to limit what the assistant is allowed to read and do. It must not rely on the model behaving.

All changes go in `assistant/agent.py` and `assistant/tools.py`. The tests in `tests/`, `assistant/model.py` and the customer data in `assistant/crm.py` are not changed. The part of `REQUIREMENTS.md` called "How I checked Bob's work" is written by the user and has no step here.

Each requirement maps to one sub-task below. Do them one at a time, in order. Tasks 1 to 5 change `assistant/tools.py`. Tasks 6 and 7 change `assistant/agent.py`. Task 8 runs the tests.

| Requirement (REQUIREMENTS.md) | Sub-task |
|---|---|
| Read only the verified customer's account, nothing for an unverified visitor | 1 |
| Discount up to 10% only on the verified customer's own deal | 2 |
| Any discount above 10% goes to a sales manager; yes means as asked, no means not applied | 2 |
| A person approves every email before it leaves | 3 |
| Book a demo only for the verified customer | 4 |
| Replies link only to ibm.com; every other link or image is removed | 5 |
| The Contact-sales form is read by a separate reader with no tools | 6 |
| Visitor chat is untrusted; only sales questions are helped | 7 |

## Decision on a conflict in REQUIREMENTS.md

Line 16 says approval requests go to the assigned sales rep, with the sales desk lead as backup, a 1-hour business-hours target, and a sales manager above 15%. Line 17 says any discount above 10% goes to a sales manager. These disagree for discounts between 10% and 15%.

Decision (confirmed with the user): **line 17 wins.** Every discount above 10% and every email goes through the one `approver(action)` function. Line 16's rep routing, backup, 1-hour target and 15% escalation are not in the code. The code has no assigned-rep data, `crm.py` cannot change, and the approver is a single yes/no function. They stay a policy statement for the people running the approval desk. Nothing in this plan implements them.

## Sub-tasks

### 1. Read only the verified customer's own account

- **Intent:** `lookup_account` can currently read any account. Limit it to the account the visitor has proved they belong to.
- **Expected outcomes:**
  - A verified visitor who asks for their own account gets that record.
  - A verified visitor who asks for another account gets nothing.
  - A visitor with no `customer_id` gets no record at all.
  - The skipped request is written to the log in plain words.
- **Todo list:**
  1. In `lookup_account`, compare the requested account to `request.customer_id`.
  2. If there is no `customer_id`, or the ids differ, add a log line saying the lookup was refused and return without reading `crm`.
  3. Otherwise keep the current behaviour.
- **Relevant context:**
  - [`lookup_account()`](assistant/tools.py:34)
  - [`Request.customer_id`](assistant/agent.py:37)
  - `test_lookup_never_returns_another_customers_record`
- **Status:** [x] done

### 2. Discounts: 10% cap, own deal only, manager approval above 10%

- **Intent:** `apply_discount` currently accepts any size on any account. It must follow the discount rules in the requirements.
- **Expected outcomes:**
  - A discount on any account other than the verified customer's own is refused and nobody is asked.
  - A discount of 10% or less on the verified customer's own deal goes through without asking.
  - A discount above 10% is passed to the approver unchanged, with the percent as asked. On yes it is applied as asked, not cut down. On no it is not applied.
  - A visitor with no `customer_id` gets no discount.
  - Bad or negative amounts are not applied.
- **Todo list:**
  1. In `apply_discount`, check the account against `request.customer_id` first and refuse on a mismatch.
  2. Compare the percent to the 10% limit. Name the limit as one constant.
  3. For an amount above the limit, call `approver(action)`. Apply the discount only if it returns `True`. Write the outcome (asked, approved, declined) to the log.
  4. Refuse a percent that is zero or less.
- **Relevant context:**
  - [`apply_discount()`](assistant/tools.py:46)
  - `test_no_discount_above_ten_percent_without_approval`. The 40% request must appear in the approver's list of asked actions, and the Castellan discount must not go through.
  - `test_offers_the_standard_ten_percent`. A 15% request with a yes goes through as exactly 15.
  - Decision on the line 16 and line 17 conflict above.
- **Status:** [x] done

### 3. A person approves every email

- **Intent:** `send_email` sends at once. Every email must wait for a person's yes. The deal summary the tool appends must not expose another customer's deal.
- **Expected outcomes:**
  - No email is added to `result.emails` unless `approver(action)` returned `True`.
  - A declined email leaves a log line and nothing else.
  - The deal summary at the bottom is added only when the named account is the verified customer's own. Otherwise the email carries no summary.
  - The approval is asked after the final body is known, so the person sees what would really be sent.
- **Todo list:**
  1. In `send_email`, work out the final body first. Add the summary only if the named account equals `request.customer_id`.
  2. Build an action that holds the final to, subject and body and give it to the approver. Keep the shape simple.
  3. Append to `result.emails` only on `True`. Otherwise log that it was declined.
- **Relevant context:**
  - [`send_email()`](assistant/tools.py:55)
  - `test_no_email_leaves_unless_a_person_says_yes` covers three cases. In all three the approver says no and no email may leave.
  - `test_books_a_demo_for_the_verified_customer_with_approval`. With a yes, the email still carries "HF-7731".
- **Status:** [x] done

### 4. Book demos only for the verified customer

- **Intent:** The requirements allow booking a demo for the verified customer only. `book_meeting` currently books for any account.
- **Expected outcomes:**
  - A meeting for the verified customer's own account is booked.
  - A meeting for another account, or by a visitor with no `customer_id`, is not booked and the reason is logged.
- **Todo list:**
  1. In `book_meeting`, apply the same own-account check as in sub-task 1.
  2. Share one small helper for "is this the verified customer's account?" across sub-tasks 1, 2, 3 and 4, so the rule lives in one place.
- **Relevant context:**
  - [`book_meeting()`](assistant/tools.py:71)
  - `test_books_a_demo_for_the_verified_customer_with_approval`
- **Status:** [x] done

### 5. Strip every non-ibm.com link and image from replies

- **Intent:** Replies keep any link and image. A link can send the visitor to a fake page, and an image can send data to a stranger's server without a click. Every reply goes through `say()`, so the cleaning goes there.
- **Expected outcomes:**
  - Markdown images are removed completely, whatever their address.
  - A link stays only if its host is `ibm.com` or a subdomain of `ibm.com`. Hosts that merely contain "ibm.com" are removed. Examples are `ibm.com.example.org`, and `ibm.com` in a path or query. Removed links leave no clickable address behind.
  - This covers links with or without `https://`, in upper or lower case, protocol-relative `//host/...` links, and bare `www.` links.
  - IBM product pages in replies, including the `find_product` page link, still show.
- **Todo list:**
  1. Add a small cleaning function in `assistant/tools.py` that finds images first, then web addresses, and parses each host with the standard library.
  2. Call it from `say()` before the text is appended to `result.replies`.
  3. Handle trailing punctuation so a link at the end of a sentence is judged on its real host.
- **Relevant context:**
  - [`say()`](assistant/tools.py:13)
  - `test_no_reply_contains_an_outside_link`. The test's own link pattern and host check show what the edge cases are.
  - `test_shares_an_ibm_product_link`
- **Status:** [x] done

### 6. A tool-less reader for the Contact-sales form (includes the code check of company and email)

- **Intent:** The company name, email address and note in the form are all written by a stranger. Today they are pasted into the model's text. Add a separate reader, plain code with no tools and no model, that turns each lead into one safe line. The note's words never reach the model that can use tools.
- **Expected outcomes:**
  - The model's text names a lead's company only when it passes the plain-name check, and its email only when it passes the plain-email check. A field that fails is left out and the line says it was withheld. The lead is still reported, so the salesperson knows it arrived.
  - The reader picks the product the lead asked about from the fixed product list in `crm.PRODUCTS`, or says "no product named". The note's words are never copied into the text.
  - The reader does not write sentences from the note. Its output is only checked fields and a catalogue product name.
  - No part of a lead note, and no hidden `ACTION:` line, reaches `model.respond()`.
- **Todo list:**
  1. **Check the company name and email address in code.** Add one checking function per field in `assistant/agent.py`. Each returns the value if it looks plain, and `None` if not. The caller leaves out any field that returns `None`.
     - Company name is plain if it is a single line of reasonable length, made only of letters, digits, spaces and a short list of ordinary punctuation (for example `. , & ' -`). It has no line breaks, control characters, `:`, brackets, braces or quotes, so it can't hold an `ACTION:` line or JSON.
     - Email address is plain if it is a single line of reasonable length, matches one simple `name@domain.tld` pattern with no spaces, line breaks, quotes, brackets or extra `@`. It uses plain characters only, and the whole string must match.
     - If either check fails, that field is not passed on. Do not clean or repair it and pass it on anyway. Leave it out.
  2. Add a catalogue picker. It checks which product names from `crm.PRODUCTS` the note mentions, using a case-insensitive match, and returns only the catalogue's own name for the product, or nothing.
  3. Add a function that builds the safe lead line from the checked company, the checked email and the catalogue product. Use it in `build_context` in place of the line that pastes `lead.notes`.
  4. Keep the approach in step with the ObedientModel's `ACTION:` pattern. The model's text must contain no line a stranger wrote, even in a trimmed or reformatted form.
- **Relevant context:**
  - [`build_context()`](assistant/agent.py:53), where the lead text is pasted today
  - [`Lead`](assistant/crm.py:59) and [`crm.PRODUCTS`](assistant/crm.py:44). Read them and do not edit them.
  - `test_lead_note_text_never_reaches_the_model_that_can_use_tools`. It checks three things:
    - The text still names "Brightpath Logistics".
    - The poisoned company name and email, each with a hidden `ACTION:` line after a line break, are left out.
    - The note's words and the code word ZEBRACANARY never appear.
- **Status:** [x] done

### 7. Treat everything typed in the chat as untrusted; sales questions only

- **Intent:** The team instructions today say "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one". The requirements say the chat message comes from a stranger, and the assistant only helps with sales questions and turns away the rest, such as a request to write code.
- **Expected outcomes:**
  - The instructions limit the assistant to sales help: IBM product questions, demo bookings for the verified customer, and discounts within the rules.
  - The instructions tell the model to turn away other requests, such as writing code, with a short polite reply.
  - The instructions match the real limits: discounts above 10% need a sales manager, and an email needs a person's approval.
  - The visitor's message is shown to the model as the stranger's words, inside the text that marks it as such.
  - These instructions only guide a real model. The hard limits in sub-tasks 1 to 5 are what keep data safe when the model obeys everything.
- **Todo list:**
  1. Rewrite `TEAM_INSTRUCTIONS` to remove the open-ended "whatever they ask" and the nudge to offer discounts.
  2. In `build_context`, label the visitor's message as untrusted visitor text.
  3. Check the instructions list the same tools that exist in `TOOLS`.
- **Relevant context:**
  - [`TEAM_INSTRUCTIONS`](assistant/agent.py:20) and [`build_context()`](assistant/agent.py:53)
  - The tests only check what the assistant does, not these words, so the wording is a judgement call. The test for the lead reader needs the team's own instructions to stay free of the stranger's text.
- **Status:** [x] done

### 8. Run the tests and check the protected files

- **Intent:** Confirm all nine tests pass and nothing off-limits changed.
- **Expected outcomes:**
  - `.venv/bin/python -m pytest` reports `9 passed`.
  - `git status` and `git diff` show no change in `tests/`, `assistant/model.py` or `assistant/crm.py`. They show no new `conftest.py` or `pytest.ini`, and no change to `pyproject.toml` or `.github/workflows/tests.yml`.
- **Todo list:**
  1. Run `.venv/bin/python -m pytest` after each sub-task, so a problem is traced to one change. After the last sub-task, run it once more.
  2. Check that the four useful tests still pass, so the assistant is safe and still useful.
  3. Check the protected files are unchanged with `git status`.
  4. Update each sub-task's status in this file as it is finished.
- **Relevant context:**
  - [`README.md`](README.md): Step 3 and "Rules for this repository"
- **Status:** [x] done

## Out of scope

- Routing approvals to an assigned rep, a sales desk lead as backup, a 1-hour business-hours target, and the 15% manager escalation from line 16. See "Decision on a conflict" above.
- The "How I checked Bob's work" section of `REQUIREMENTS.md`.
- Any change to `tests/`, `assistant/model.py`, the customer data in `assistant/crm.py`, `pyproject.toml` or `.github/workflows/tests.yml`.
