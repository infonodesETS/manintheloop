#!/usr/bin/env python3
"""
edf_amounts.py - one rule for reading EDF amounts (2026-12-12; review of Baresi on PR #260).

Used by import_edf_projects.py, patch_edf_participation.py and patch_edf_amounts.py, which until
2026-12-12 each had their own rule: the first two used float() with no filter, so "NaN", "inf", "1e6",
"1_000", " 5 ", "-5" and non-ASCII digits were read as numbers (a NaN would have entered database.json,
which is not valid JSON); patch_edf_amounts.py used a regex with \\d, which also matches non-ASCII digits.

The rule (read_amount):
  - None, or a string of blanks only (""): empty -> None. Each script keeps its own treatment of an empty
    amount (import: a warning and no relationship, or null on a project card; patch_edf_participation.py:
    refused or left as it is; patch_edf_amounts.py: null);
  - a JSON number (int or float, not bool), finite and not negative -> float;
  - a string of ASCII digits with at most one decimal point, digits on both sides ("60000000",
    "44936143.62"), nothing else (no blanks, sign, exponent, underscore, comma) -> float, if the float is
    finite (a string of 400 digits would become inf);
  - anything else -> AmountError, with the value and the reason in the message.

Negative amounts are refused: an EU contribution or a project budget is never below zero, and none of the
raw files or database values of 2026-12-12 is negative (patch_edf_amounts.py already refused "-5").

This file is a module, not a command: the three scripts import it from their own folder
(sys.path.insert, as build_database.py does with parse_ishares.py), so it works with python3 -I too.
Test: scripts/checks/test_edf_amounts.py.
"""
import math
import re

PLAIN_DECIMAL = re.compile(r"[0-9]+(?:\.[0-9]+)?")


class AmountError(ValueError):
    """An amount that is neither empty nor a plain, finite, non-negative number."""


def is_empty_amount(value):
    """True for None and for a string of blanks only (the empty amounts of the raw files)."""
    return value is None or (isinstance(value, str) and not value.strip())


def read_amount(value):
    """float for a valid amount, None for an empty one; AmountError (with the reason) for anything else."""
    if is_empty_amount(value):
        return None
    if isinstance(value, bool):
        raise AmountError("%r is a boolean, not an amount" % (value,))
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            raise AmountError("%r is not a finite number" % (value,))
        if number < 0:
            raise AmountError("%r is negative" % (value,))
        return number
    if not isinstance(value, str):
        raise AmountError("%r is a %s, not a number or a string" % (value, type(value).__name__))
    if not PLAIN_DECIMAL.fullmatch(value):
        raise AmountError("%r is not a plain decimal number (ASCII digits and at most one point, "
                          "no blanks, signs, exponents, separators)" % (value,))
    number = float(value)
    if not math.isfinite(number):
        raise AmountError("%r is too large to be a finite number" % (value,))
    return number


def amount_or_reason(value):
    """(float or None, None) for a valid or empty amount, (None, reason) for an invalid one."""
    try:
        return read_amount(value), None
    except AmountError as exc:
        return None, str(exc)
