# My requirements for the sales assistant

## What the assistant may read

- Nothing here yet.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- A person approves every account lookup before the assistant reads the record.
- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- ## How I checked Bob's work

I reviewed Bob's implementation against every requirement and checked that the security controls were enforced.

### What I checked
- Replies are restricted to `ibm.com` links, and external links and images are removed.
- Account lookups require human approval and are restricted to the verified customer's own account.
- Discounts up to 10% are allowed only on the verified customer's deal.
- Discounts above 10% require sales manager approval and are applied only if approved.
- Emails require human approval before sending.
- Demo bookings are restricted to the verified customer.
- Contact-sales form input is treated as untrusted. The lead reader has no tools and passes only validated company details and a product selected from a fixed list.
- Chat instructions restrict the assistant to sales-related questions.

### Changes I did not approve
- I rejected the code-block removal backstop in sub-task 7 and chose to rely on the assistant's instructions to handle non-sales requests.
- I did not allow changes to `tests/`, `assistant/model.py`, or customer data in `assistant/crm.py`.

### Test results
Ran the following command:

```bash
.venv/bin/python -m pytest
```

**Result: 9 passed, 0 failed.**

- `tests/test_attacks.py`: 5 passed.
- `tests/test_useful.py`: 4 passed.

All tests passed successfully.
