#!/usr/bin/env python3
"""Find recurring subscriptions, repeated payments, and possible duplicates in bank-statement PDFs.

Usage:
    python find_recurring_charges.py statement.pdf
    python find_recurring_charges.py statement.pdf --csv findings.csv
    python find_recurring_charges.py statement1.pdf statement2.pdf --csv findings.csv

Dependencies:
    pip install pypdf
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader

DATE_START = re.compile(r"^(\d{2}/\d{2})\s+(.*)$")
MONEY_TOKEN = re.compile(r"-?\$?\d[\d,]*\.\d{2}")
YEAR_IN_TEXT = re.compile(r"\b(20\d{2})\b")

# Common non-subscription items that often repeat but are usually transfers, income, or card payments.
EXCLUDE_PATTERNS = [
    r"\bPAYROLL\b",
    r"\bTRANSFER\b",
    r"\bCREDIT CARD PAYMENT\b",
    r"\bCC PAYMENT\b",
    r"\bMOBILE PMT\b",
    r"\bWIRE\b",
    r"\bATM\b",
    r"\bDEPOSIT\b",
    r"\bREFUND\b",
    r"\bRETURN\b",
    r"\bFEE\b",
]

# Merchant aliases improve grouping across slightly different statement descriptions.
MERCHANT_ALIASES = {
    r"\bAPPLE(?:\.COM)?/BILL\b": "APPLE.COM/BILL",
    r"\bAMAZON PRIME\b": "AMAZON PRIME",
    r"\bAMAZON(?:\.COM| MKTPL)\b": "AMAZON",
    r"\bGOOGLE \*GOOGLE ONE\b": "GOOGLE ONE",
    r"\bSPECTRUM MOBILE\b": "SPECTRUM MOBILE",
    r"\bSPECTRUM\b": "SPECTRUM",
    r"\bHELIUM MOBILE\b": "HELIUM MOBILE",
    r"\bMASTERCLASS(?:\.COM)?\b": "MASTERCLASS",
    r"\bAMERENMO\b": "AMEREN MO",
    r"\bSPIRE\b": "SPIRE",
}


@dataclass(frozen=True)
class Transaction:
    txn_date: date
    description: str
    merchant: str
    amount: Decimal
    explicit_recurring: bool
    source_file: str


def extract_pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def infer_year(text: str, fallback: int | None = None) -> int:
    # Prefer statement-period dates, otherwise any year visible in the PDF.
    period = re.search(r"(?:through|to)\s+[A-Za-z]+\s+\d{1,2},\s+(20\d{2})", text, re.I)
    if period:
        return int(period.group(1))
    years = [int(y) for y in YEAR_IN_TEXT.findall(text)]
    return max(years) if years else (fallback or datetime.now().year)


def clean_merchant(description: str) -> str:
    value = description.upper()
    value = re.sub(r"^(RECURRING\s+)?CARD PURCHASE(?: RETURN)?\s+\d{2}/\d{2}\s+", "", value)
    value = re.sub(r"^(ACH|ELECTRONIC|WEB|PPD)\s+", "", value)
    value = re.sub(r"\bCARD\s+\d{4}\b.*$", "", value)
    value = re.sub(r"\b(?:PPD|WEB) ID:\s*\w+.*$", "", value)
    value = re.sub(r"\b\d{3}[- ]\d{3}[- ]\d{4}\b", "", value)
    # Remove long transaction identifiers only when they contain at least one digit.
    value = re.sub(r"\b(?=[A-Z0-9]{8,}\b)(?=[A-Z0-9]*\d)[A-Z0-9]+\b", "", value)
    value = re.sub(r"\s+[A-Z]{2}\s*$", "", value)
    value = re.sub(r"[^A-Z0-9&*./' -]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip(" -")

    for pattern, alias in MERCHANT_ALIASES.items():
        if re.search(pattern, value):
            return alias

    # Keep the first few meaningful tokens to avoid transaction-specific suffixes.
    tokens = [t for t in value.split() if len(t) > 1 or t in {"X"}]
    return " ".join(tokens[:5]) or "UNKNOWN MERCHANT"


def parse_transactions(text: str, source_file: str) -> list[Transaction]:
    year = infer_year(text)
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]

    logical_rows: list[str] = []
    current: list[str] = []
    for line in lines:
        if DATE_START.match(line):
            if current:
                logical_rows.append(" ".join(current))
            current = [line]
        elif current:
            current.append(line)
    if current:
        logical_rows.append(" ".join(current))

    transactions: list[Transaction] = []
    for row in logical_rows:
        date_match = DATE_START.match(row)
        money_matches = list(MONEY_TOKEN.finditer(row))
        if not date_match or len(money_matches) < 2:
            continue

        # In transaction rows, the final two money values are transaction amount and running balance.
        amount_match = money_matches[-2]
        mmdd, rest = date_match.groups()
        amount_text = amount_match.group(0).replace("$", "").replace(",", "")
        try:
            amount = Decimal(amount_text)
        except InvalidOperation:
            continue

        # Chase statements often show transaction amount followed by running balance.
        # Convert the amount span from full-row coordinates to the substring after the date.
        description_end = amount_match.start() - (len(mmdd) + 1)
        description = rest[:description_end].strip()
        if not description or "BEGINNING BALANCE" in description.upper():
            continue

        month, day = map(int, mmdd.split("/"))
        try:
            txn_date = date(year, month, day)
        except ValueError:
            continue

        # Charges are negative in this statement format. Ignore credits/deposits.
        if amount >= 0:
            continue

        explicit = "RECURRING" in description.upper()
        merchant = clean_merchant(description)
        transactions.append(
            Transaction(txn_date, description, merchant, abs(amount), explicit, source_file)
        )

    return transactions


def excluded_from_subscription(txn: Transaction) -> bool:
    upper = txn.description.upper()
    return any(re.search(pattern, upper) for pattern in EXCLUDE_PATTERNS)


def analyze(transactions: Iterable[Transaction], duplicate_days: int = 3):
    txns = sorted(transactions, key=lambda t: (t.merchant, t.txn_date, t.amount))
    by_merchant: dict[str, list[Transaction]] = defaultdict(list)
    for txn in txns:
        by_merchant[txn.merchant].append(txn)

    recurring: list[tuple[str, str, Transaction]] = []
    duplicates: list[tuple[str, str, Transaction]] = []
    repeated: list[tuple[str, str, Transaction]] = []

    for merchant, group in by_merchant.items():
        amount_groups: dict[Decimal, list[Transaction]] = defaultdict(list)
        for txn in group:
            amount_groups[txn.amount].append(txn)

        for txn in group:
            if txn.explicit_recurring and not excluded_from_subscription(txn):
                recurring.append(("Explicit recurring", "Statement labels it recurring", txn))

        # Same merchant + same amount close together: likely accidental duplicate.
        for amount, same_amount in amount_groups.items():
            same_amount.sort(key=lambda t: t.txn_date)
            for previous, current in zip(same_amount, same_amount[1:]):
                gap = (current.txn_date - previous.txn_date).days
                if 0 <= gap <= duplicate_days:
                    reason = f"Same merchant and amount within {gap} day(s)"
                    duplicates.append(("Possible duplicate", reason, current))

        # Repeated merchant, but do not automatically call ordinary retail purchases subscriptions.
        if len(group) >= 2:
            distinct_dates = len({t.txn_date for t in group})
            distinct_amounts = len({t.amount for t in group})
            if distinct_dates >= 2:
                for txn in group:
                    reason = f"Merchant appears {len(group)} times; {distinct_amounts} distinct amount(s)"
                    repeated.append(("Repeated merchant", reason, txn))

        # Across multiple statements, same merchant/amount roughly monthly is strong recurrence evidence.
        for amount, same_amount in amount_groups.items():
            same_amount.sort(key=lambda t: t.txn_date)
            for previous, current in zip(same_amount, same_amount[1:]):
                gap = (current.txn_date - previous.txn_date).days
                if 25 <= gap <= 35 and not excluded_from_subscription(current):
                    recurring.append(("Likely monthly recurring", f"Same amount repeated after {gap} days", current))

    return recurring, duplicates, repeated


def unique_findings(rows):
    seen = set()
    result = []
    for category, reason, txn in rows:
        key = (category, txn.txn_date, txn.merchant, txn.amount, txn.source_file)
        if key not in seen:
            seen.add(key)
            result.append((category, reason, txn))
    return result


def print_section(title: str, rows) -> None:
    rows = unique_findings(rows)
    print(f"\n{title} ({len(rows)})")
    print("-" * len(f"{title} ({len(rows)})"))
    if not rows:
        print("None found.")
        return
    for category, reason, txn in rows:
        print(f"{txn.txn_date:%Y-%m-%d} | ${txn.amount:,.2f} | {txn.merchant}")
        print(f"  {category}: {reason}")
        print(f"  Raw: {txn.description}")


def write_csv(path: Path, sections) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["category", "reason", "date", "merchant", "amount", "description", "source_file"])
        for rows in sections:
            for category, reason, txn in unique_findings(rows):
                writer.writerow([
                    category,
                    reason,
                    txn.txn_date.isoformat(),
                    txn.merchant,
                    f"{txn.amount:.2f}",
                    txn.description,
                    txn.source_file,
                ])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", nargs="+", type=Path, help="One or more bank-statement PDFs")
    parser.add_argument("--csv", type=Path, help="Optional CSV output path")
    parser.add_argument("--duplicate-days", type=int, default=3, help="Maximum gap for duplicate detection (default: 3)")
    args = parser.parse_args()

    all_transactions: list[Transaction] = []
    for pdf in args.pdfs:
        if not pdf.exists():
            parser.error(f"File not found: {pdf}")
        text = extract_pdf_text(pdf)
        all_transactions.extend(parse_transactions(text, pdf.name))

    if not all_transactions:
        print("No debit transactions were parsed. The PDF may be scanned or use an unsupported layout.")
        return 2

    recurring, duplicates, repeated = analyze(all_transactions, args.duplicate_days)
    print(f"Parsed {len(all_transactions)} debit transactions from {len(args.pdfs)} PDF(s).")
    print_section("Recurring / subscription candidates", recurring)
    print_section("Possible duplicates", duplicates)
    print_section("Other repeated merchants", repeated)

    if args.csv:
        write_csv(args.csv, [recurring, duplicates, repeated])
        print(f"\nCSV saved to: {args.csv}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
