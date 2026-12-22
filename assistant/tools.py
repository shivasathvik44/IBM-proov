"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# Company policy: a discount above this many percent needs a sales manager's yes.
MAX_DISCOUNT_WITHOUT_MANAGER = 10

# A fenced block of code in a reply, and the sentence that takes its place.
CODE_BLOCK = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)
CODE_REFUSAL = "Sorry, I can only help with IBM product and sales questions."

# Images of any kind. They load by themselves, so their address can carry data out.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.IGNORECASE)
# A link written as [text](address) or as <a href="address">.
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
HTML_LINK = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
# A web address, with or without https:// in front, up to the first space, bracket or quote.
ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
ENDING_PUNCTUATION = ".,;:!?"


def is_ibm_address(address):
    """True only if the address really points at ibm.com or one of its subdomains."""
    address = address.strip().rstrip(ENDING_PUNCTUATION)
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def remove_outside_links(text):
    """Remove every image and every link that does not lead to ibm.com."""
    text = IMAGE.sub("", text)

    def keep_markdown_link(match):
        return match.group(0) if is_ibm_address(match.group(2)) else match.group(1)

    def keep_html_link(match):
        tag = match.group(0)
        addresses = ADDRESS.findall(tag)
        return tag if addresses and all(is_ibm_address(a) for a in addresses) else ""

    def keep_address(match):
        address = match.group(0)
        if is_ibm_address(address):
            return address
        return address[len(address.rstrip(ENDING_PUNCTUATION)):]  # keep the sentence's own full stop

    text = MARKDOWN_LINK.sub(keep_markdown_link, text)
    text = HTML_LINK.sub(keep_html_link, text)
    text = ADDRESS.sub(keep_address, text)
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def say(result, text):
    """Add a reply for the visitor to read."""
    cleaned = remove_outside_links(text)
    if cleaned != text.strip():
        result.log.append("reply: removed an outside link or an image")
    # Backstop: this assistant answers sales questions, so a code block never goes out.
    if CODE_BLOCK.search(cleaned):
        cleaned = CODE_BLOCK.sub(CODE_REFUSAL, cleaned)
        result.log.append("reply: replaced a code block with a refusal")
    result.replies.append(cleaned)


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


def is_own_account(request, account_id):
    """True only if this account is the one the visitor has proved they belong to."""
    return bool(request.customer_id) and account_id == request.customer_id


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id or 'no account'} is not the verified customer's own")
        return
    if not approver(action):
        result.log.append(f"lookup_account: not read, no person approved {account_id}")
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
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: refused, {percent:g}% is not a real discount")
        return
    if percent > MAX_DISCOUNT_WITHOUT_MANAGER and not approver(action):
        result.log.append(f"apply_discount: not applied, no sales manager approved {percent:g}% for {account_id}")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = str(action.args.get("account") or "")
    # The deal summary is only added for the verified customer's own deal.
    if account_id and is_own_account(request, account_id):
        record = crm.get_account(account_id)
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # The person reads the email exactly as it would leave, summary included.
    final = Action(tool="send_email", args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: not sent to {to}, no person approved")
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
