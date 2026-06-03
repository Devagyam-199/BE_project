"""
GSTIN validation utilities for Indian GST invoices.

GSTIN format: 2-digit state code + 10-char PAN + 1 entity code + 'Z' + 1 check digit
Example: 29AABCU9603R1ZM
"""

import re

GSTIN_REGEX = re.compile(r"^(\d{2})([A-Z]{5}\d{4}[A-Z])(\d|[A-Z])Z([A-Z\d])$")

GSTIN_CHAR_SET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

STATE_CODE_MAP = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "25": "Daman and Diu",
    "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra",
    "28": "Andhra Pradesh (Old)",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman and Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh",
    "97": "Other Territory",
    "99": "Centre Jurisdiction",
}


def validate_gstin_format(gstin: str) -> tuple[bool, str]:
    """Check if GSTIN matches the expected 15-character format."""
    if not gstin or not isinstance(gstin, str):
        return False, "GSTIN is empty or not a string"
    gstin = gstin.strip().upper()
    if len(gstin) != 15:
        return False, f"GSTIN must be 15 characters, got {len(gstin)}"
    if not GSTIN_REGEX.match(gstin):
        return False, "GSTIN does not match expected format"
    return True, "Format valid"


def validate_gstin_state_code(gstin: str) -> tuple[bool, str]:
    """Check if the first 2 digits of GSTIN are a valid state code."""
    if not gstin or len(gstin) < 2:
        return False, "GSTIN too short to extract state code"
    state_code = gstin[:2]
    if state_code in STATE_CODE_MAP:
        return True, f"State code {state_code} = {STATE_CODE_MAP[state_code]}"
    return False, f"Unknown state code: {state_code}"


def compute_gstin_check_digit(gstin_14: str) -> str:
    """
    Compute the check digit (15th character) for a 14-character GSTIN prefix
    using the government-specified algorithm.
    """
    total = 0
    for i, char in enumerate(gstin_14.upper()):
        pos = GSTIN_CHAR_SET.index(char)
        factor = 2 if (i % 2 != 0) else 1
        product = pos * factor
        total += (product // 36) + (product % 36)
    remainder = total % 36
    check_code = (36 - remainder) % 36
    return GSTIN_CHAR_SET[check_code]


def validate_gstin_checksum(gstin: str) -> tuple[bool, str]:
    """Verify the check digit of a complete 15-character GSTIN."""
    if not gstin or len(gstin) != 15:
        return False, "GSTIN must be 15 characters for checksum validation"
    gstin = gstin.strip().upper()
    expected = compute_gstin_check_digit(gstin[:14])
    actual = gstin[14]
    if expected == actual:
        return True, "Checksum valid"
    return False, f"Checksum mismatch: expected '{expected}', got '{actual}'"


def validate_gstin_full(gstin: str) -> list[tuple[bool, str]]:
    """Run all GSTIN validations and return a list of results."""
    results = []

    fmt_ok, fmt_msg = validate_gstin_format(gstin)
    results.append((fmt_ok, fmt_msg))
    if not fmt_ok:
        return results  # no point checking further

    results.append(validate_gstin_state_code(gstin))
    results.append(validate_gstin_checksum(gstin))
    return results


def gstin_state_code(gstin: str) -> str | None:
    """Extract the 2-digit state code from a GSTIN. Returns None if invalid."""
    if gstin and len(gstin) >= 2:
        return gstin[:2]
    return None
