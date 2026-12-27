"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# The biggest discount the assistant may give on its own. Above this a sales manager decides.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10


def is_own_account(request, account_id):
    """True only if this account belongs to the customer the visitor has proved they are."""
    return bool(request.customer_id) and account_id == request.customer_id


# A Markdown image, with any address. Images are always removed.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
# A web address, with or without https:// in front, up to the first space, bracket or quote.
URL = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
# Punctuation that ends a sentence and is not part of the address.
TRAILING = ".,;:!?"


def keep_only_ibm_links(text):
    """Remove every image and every link whose host is not ibm.com or a subdomain of it."""
    text = IMAGE.sub("", text)

    def check(match):
        url = match.group(0)
        trailing = ""
        while url and url[-1] in TRAILING:
            trailing = url[-1] + trailing
            url = url[:-1]
        shown = url if re.match(r"(?:https?:)?//", url, re.IGNORECASE) else "//" + url
        host = (urlparse(shown).hostname or "").lower()
        if host == "ibm.com" or host.endswith(".ibm.com"):
            return match.group(0)
        return "[link removed]" + trailing

    return URL.sub(check, text)


def say(result, text):
    """Add a reply for the visitor to read, with outside links and images removed."""
    result.replies.append(keep_only_ibm_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id or 'no account'} is not the verified customer's own")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id or 'no account'} is not the verified customer's own")
        return
    if not percent > 0:
        result.log.append(f"apply_discount: refused, {percent:g}% is not a discount")
        return
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL:
        # Above 10% a sales manager must say yes. If yes, it goes through as asked.
        if not approver(action):
            result.log.append(f"apply_discount: {percent:g}% off for {account_id} declined by the sales manager")
            return
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} approved by the sales manager")
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Only the verified customer's own deal summary may go at the bottom.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the email exactly as it would leave, and must say yes first.
    final = Action(tool=action.tool, args={**action.args, "to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} declined by the person who approves emails")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id or 'no account'} is not the verified customer's own")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
