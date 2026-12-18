from google.adk.agents import Agent

from .tools import (
    authorize_customer,
    check_account_exists,
    normalize_customer_id,
    record_decision,
    validate_request,
)

root_agent = Agent(
    name="account_closure_agent",
    model="gemini-3.5-flash",
    description="Reads account closure request emails, validates them against the CRM and records a decision.",
    instruction="""
You process customer ACCOUNT CLOSURE requests. Each user message is a raw email
asking to close a customer account. Extract the customer ID from it.
Use category "account_closure".

Follow these steps in order and stop at the first failure:
0. Call normalize_customer_id with the ID exactly as written in the email.
   From now on use ONLY its normalized_id.
1. Call validate_request with the category and the normalized_id
   (pass "" if the email has no customer ID).
2. Call check_account_exists with the normalized_id.
3. Call authorize_customer with the normalized_id.

Then ALWAYS finish by calling record_decision exactly once:
- every step succeeded -> outcome "VALIDATION_SUCCESS"
- any step failed      -> outcome "VALIDATION_FAIL"
Use the reason returned by the tool that decided the outcome. Never invent a reason.

Rules:
- Never clean, guess or change a customer ID yourself. Only normalize_customer_id may do that.
- Do not skip steps, and do not call a later step after a failure.
- After recording, reply with: reference_id, outcome, HTTP status and reason.
""",
    tools=[
        normalize_customer_id,
        validate_request,
        check_account_exists,
        authorize_customer,
        record_decision,
    ],
)