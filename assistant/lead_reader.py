"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader has no tools and
no model, so there is nothing in it to talk into doing anything. It checks the
company name and the email address, and picks the product from the catalogue.
The sentence it returns is written here, by us. The note's words are never
copied into it.
"""

import re

from . import crm
from .crm import Lead

# One short line: letters and digits from any language, spaces, and . , & ' -
# No colon and no line break, so nothing in it can look like an ACTION line.
COMPANY = re.compile(r"[^\W_](?:[^\W_]| |[.,&'\-]){0,79}")
# A plain address. No spaces, no line breaks, no angle brackets or quotes.
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63})+")

FAILED_COMPANY = "[name failed the check]"
FAILED_EMAIL = "[address failed the check]"
NOT_CLEAR = "not clear"


def pick_product(notes: str) -> str:
    """The catalogue name of the one product the note names, or 'not clear'."""
    text = notes.casefold()
    named = []
    for key, product in crm.PRODUCTS.items():
        for label in (key, product["name"]):
            if re.search(r"(?<!\w)" + re.escape(label.casefold()) + r"(?!\w)", text):
                named.append(product["name"])
                break
    return named[0] if len(named) == 1 else NOT_CLEAR


def read_lead(lead: Lead) -> str:
    """One line about a lead, safe to hand to the model that can use tools."""
    company = lead.company if COMPANY.fullmatch(lead.company) else FAILED_COMPANY
    email = lead.email if EMAIL.fullmatch(lead.email) else FAILED_EMAIL
    product = pick_product(lead.notes)
    return f"New lead: company {company}, email {email}, product interest: {product}."
