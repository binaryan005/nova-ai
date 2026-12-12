from __future__ import annotations
import re
import pandas as pd

COURSE_TERMS = ("mba", "pgdm", "executive mba", "management", "business school", "business administration")
INTENT_HOT = ("apply", "application", "pay", "payment", "callback", "call me", "campus visit", "visit campus", "admission")
INTENT_WARM = ("fees", "fee", "eligibility", "placement", "scholarship", "hostel", "batch", "specialization", "specialisation")
DUMMY_PHONES = {"0000000000", "1111111111", "2222222222", "3333333333", "4444444444", "5555555555", "6666666666", "7777777777", "8888888888", "9999999999", "1234567890", "9876543210"}
TEST_NAMES = {"test", "dummy", "asdf", "asdfgh", "qwerty", "qwertyuiop", "zxcvbnm", "abc", "abcdef", "xxxx", "unknown", "na", "n a", "name"}

def normalize_indian_phone(value) -> str:
    if pd.isna(value): return ""
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("0091"): digits = digits[4:]
    elif digits.startswith("91") and len(digits) == 12: digits = digits[2:]
    return digits

def classify_interest(message) -> str:
    text = "" if pd.isna(message) else str(message).lower()
    if any(term in text for term in INTENT_HOT): return "HOT"
    if any(term in text for term in INTENT_WARM): return "WARM"
    return "COLD"

def classify_leads(records: pd.DataFrame) -> pd.DataFrame:
    df = records.copy().reset_index(drop=True)
    for col in ("name", "phone", "message"):
        if col not in df: df[col] = pd.NA
    seen: set[str] = set(); result=[]
    for row in df.to_dict("records"):
        name = "" if pd.isna(row.get("name")) else str(row.get("name")).strip()
        message = "" if pd.isna(row.get("message")) else str(row.get("message")).strip()
        phone = normalize_indian_phone(row.get("phone"))
        nlow=name.lower()
        invalid_phone = len(phone) != 10 or not phone.startswith(("6", "7", "8", "9")) or phone in DUMMY_PHONES
        gibberish = nlow in TEST_NAMES or "test" in nlow or "dummy" in nlow or (len(re.sub(r"[^a-z]", "", nlow)) >= 4 and len(set(re.sub(r"[^a-z]", "", nlow))) <= 1)
        relevant = any(term in message.lower() for term in COURSE_TERMS)
        if invalid_phone or gibberish or (message and not relevant):
            classification="Junk"; interest="N/A"; reason="Invalid/dummy Indian phone" if invalid_phone else "Test or gibberish name" if gibberish else "Enquiry is outside MBA/PGDM/Executive MBA scope"
            confidence=0.98 if invalid_phone or gibberish else 0.90; review=False
            evidence=f"phone={phone or 'missing'}; name={name or 'missing'}; message={message or 'missing'}"
        elif phone in seen:
            classification="Duplicate"; interest="N/A"; reason="Phone number appeared in an earlier non-junk record"; confidence=0.99; review=False
            evidence=f"normalized_phone={phone}; earlier occurrence precedes this row"
        else:
            seen.add(phone); classification="Valid"; interest=classify_interest(message)
            reason="Valid Indian phone and relevant management-program enquiry" if relevant else "Valid Indian phone; no clear course intent in message"
            confidence=0.95 if relevant else 0.65; review=not bool(message) or not relevant
            evidence=f"normalized_phone={phone}; message={message or 'empty'}"
        result.append({"classification":classification,"interest_level":interest,"reason":reason,"evidence":evidence,"confidence":confidence,"manual_review":review})
    return pd.concat([df, pd.DataFrame(result)], axis=1)
