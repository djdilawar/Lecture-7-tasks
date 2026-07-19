"""
Task 3 — The Books Don't Match

Scenario:
Eight people agreed to contribute $25 each toward a group gift.
The hand-counted expected total is $200.

The digital records below are intentionally kept in the inconsistent
format in which they were received.
"""

import re
from collections import defaultdict

# ------------------------------------------------------------
# 1. Known correct total and expected contributors
# ------------------------------------------------------------
EXPECTED_CONTRIBUTION = 25.00

expected_people = [
    "Ali Khan",
    "Sarah Ahmed",
    "Mohammad Jan",
    "Ayesha Malik",
    "Sam Wilson",
    "Bilal Hussain",
    "Omar Aziz",
    "Fatima Noor",
]

EXPECTED_TOTAL = EXPECTED_CONTRIBUTION * len(expected_people)

# ------------------------------------------------------------
# 2. Messy digital payment records — not cleaned beforehand
# ------------------------------------------------------------
raw_payment_records = [
    "06/03 Venmo - Ali K. - bday gift $25",
    "Zelle received from S Ahmed 25.00",
    "Cash App: M. Jan +$25 group gift",
    "Payment from Ayesha's husband — $25",
    "venmo sam w. 20",
    "Received $25 from Bilal H.",
    "Zelle $25 Omar A.",
]

# ------------------------------------------------------------
# 3. Personal interpretation rules
# ------------------------------------------------------------
# These rules come from personal knowledge of the group.
alias_rules = {
    "ali k": "Ali Khan",
    "s ahmed": "Sarah Ahmed",
    "m jan": "Mohammad Jan",
    "ayesha's husband": "Ayesha Malik",
    "sam w": "Sam Wilson",
    "bilal h": "Bilal Hussain",
    "omar a": "Omar Aziz",
    "fatima n": "Fatima Noor",
}

def normalize(text):
    """Convert text to lowercase and remove punctuation for easier matching."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s']", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def identify_person(record):
    """Use the personal alias rules to identify the payer."""
    normalized_record = normalize(record)

    # Check longer aliases first to reduce accidental partial matches.
    for alias in sorted(alias_rules, key=len, reverse=True):
        if normalize(alias) in normalized_record:
            return alias_rules[alias]

    return None

def extract_amount(record):
    """
    Extract the payment amount.

    The pattern ignores the date at the beginning of a record and looks
    for dollar amounts, +amounts, or the final standalone number.
    """
    dollar_match = re.search(r"\$\s*(\d+(?:\.\d{1,2})?)", record)
    if dollar_match:
        return float(dollar_match.group(1))

    plus_match = re.search(r"\+\s*(\d+(?:\.\d{1,2})?)", record)
    if plus_match:
        return float(plus_match.group(1))

    standalone_numbers = re.findall(r"(?<![/\d])\b(\d+(?:\.\d{1,2})?)\b", record)
    if standalone_numbers:
        return float(standalone_numbers[-1])

    return None

def reconcile_books():
    payments_by_person = defaultdict(float)
    unmatched_records = []

    for record in raw_payment_records:
        person = identify_person(record)
        amount = extract_amount(record)

        if person is None or amount is None:
            unmatched_records.append(record)
        else:
            payments_by_person[person] += amount

    recorded_total = sum(payments_by_person.values())
    total_gap = EXPECTED_TOTAL - recorded_total

    print("=" * 62)
    print("TASK 3 — THE BOOKS DON'T MATCH")
    print("=" * 62)
    print(f"Expected total: ${EXPECTED_TOTAL:.2f}")
    print(f"Recorded total: ${recorded_total:.2f}")
    print(f"Unaccounted-for gap: ${total_gap:.2f}")
    print()

    print("CONTRIBUTOR RECONCILIATION")
    print("-" * 62)

    follow_up_total = 0.0

    for person in expected_people:
        paid = payments_by_person.get(person, 0.0)
        balance = EXPECTED_CONTRIBUTION - paid

        if balance <= 0:
            status = "PAID"
        elif paid == 0:
            status = f"NO PAYMENT — follow up for ${balance:.2f}"
            follow_up_total += balance
        else:
            status = f"UNDERPAID — follow up for ${balance:.2f}"
            follow_up_total += balance

        print(
            f"{person:<20} Expected: ${EXPECTED_CONTRIBUTION:>5.2f}  "
            f"Paid: ${paid:>5.2f}  {status}"
        )

    print()
    print("FOLLOW-UP SUMMARY")
    print("-" * 62)

    people_to_follow_up = []
    for person in expected_people:
        paid = payments_by_person.get(person, 0.0)
        balance = EXPECTED_CONTRIBUTION - paid
        if balance > 0:
            people_to_follow_up.append((person, balance))

    for person, balance in people_to_follow_up:
        print(f"- {person}: ${balance:.2f} still due")

    print(f"\nTotal still due: ${follow_up_total:.2f}")

    if abs(follow_up_total - total_gap) < 0.001:
        print("The contributor balances exactly explain the total gap.")
    else:
        print("Warning: the contributor balances do not fully explain the gap.")

    if unmatched_records:
        print("\nRECORDS THAT COULD NOT BE INTERPRETED")
        print("-" * 62)
        for record in unmatched_records:
            print(f"- {record}")
    else:
        print("\nAll digital records were matched using the personal rules.")

if __name__ == "__main__":
    reconcile_books()
