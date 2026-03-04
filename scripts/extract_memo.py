# scripts/extract_memo.py
"""
Extractor (spaCy + heuristics)

- Uses spaCy NER when available to extract ORG, GPE, LOC, FAC (for company/address).
- Uses phonenumbers when available to locate phone numbers.
- Robust time normalization for business hours.
- Builds AccountMemo using the pydantic models in scripts/models.py
- Writes outputs/accounts/<account_id>/v1/memo.json
"""
import re
import json
import os
from pathlib import Path
from typing import List

# pydantic models (from scripts/models.py). When running from project root:
from models import AccountMemo, BusinessHours, CallTransferRules

# Optional heavy deps
try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
except Exception:
    _nlp = None

try:
    import phonenumbers
except Exception:
    phonenumbers = None

# Patterns
HOURS_PATTERN = r"(?P<start>\d{1,2}[:.]?\d{0,2})\s*(?:am|pm|AM|PM)?\s*(?:to|-)\s*(?P<end>\d{1,2}[:.]?\d{0,2})\s*(?:am|pm|AM|PM)?"
ADDRESS_HINTS = ["street", "st.", "road", "rd", "drive", "dr", "avenue", "ave", "lane", "blvd", "park", "industrial", "suite", "floor", "bengaluru", "chicago", "il", "ny", "ca"]


def normalize_time_str(s: str):
    """Normalize a time-like string into HH:MM (robust)."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    s = s.replace('.', ':')
    if s.endswith(':'):
        s = s + "00"
    if ':' in s:
        parts = s.split(':')[:2]
        hh = parts[0].zfill(2)
        mm = parts[1].zfill(2) if len(parts) > 1 and parts[1] != "" else "00"
        try:
            h = int(hh)
            m = int(mm)
        except:
            return None
        h = max(0, min(23, h)); m = max(0, min(59, m))
        return f"{h:02d}:{m:02d}"
    else:
        if s.isdigit():
            h = int(s)
            h = max(0, min(23, h))
            return f"{h:02d}:00"
        return s


def extract_company_with_spacy(text: str):
    if not _nlp:
        return None
    doc = _nlp(text)
    # prefer ORG entities near the top
    orgs = [ent.text.strip() for ent in doc.ents if ent.label_ == "ORG"]

    if orgs:
        name = orgs[0]
        # remove trailing words like "Company"
        name = name.replace("\n", " ").strip()
        name = re.sub(r'\bCompany\b$', '', name).strip()
        return name
    # fallback to PERSON or GPE if they look like an org line
    gpes = [ent.text.strip() for ent in doc.ents if ent.label_ in ("GPE","LOC","FAC")]
    if gpes:
        return gpes[0]
    return None


def extract_addresses_with_spacy_and_heuristic(text: str) -> List[str]:
    addresses = []
    if _nlp:
        doc = _nlp(text)
        # spaCy doesn't have a dedicated "ADDRESS" label in en_core_web_sm,
        # but addresses often contain GPE, LOC or FAC tokens. We'll assemble candidate spans.
        for ent in doc.ents:
            if ent.label_ in ("GPE", "LOC", "FAC"):
                span = ent.text.strip()
                # include only if it contains an address hint or comma (likely address)
                low = span.lower()
                if any(h in low for h in ADDRESS_HINTS) or "," in span:
                    addresses.append(span)
    # heuristic: lines starting with "address" or containing address hints
    for line in text.splitlines():
        if re.search(r'address[:\-]', line, re.IGNORECASE):
            candidate = line.split(':', 1)[1].strip() if ':' in line else line.strip()

    # reject obvious non-address patterns
        if "company" not in candidate.lower():
            addresses.append(candidate)
        else:
            low = line.lower()
            if any(h in low for h in ADDRESS_HINTS) and len(line.split()) > 2:
                addresses.append(line.strip())
    # dedupe while preserving order
    seen = set(); out = []
    for a in addresses:
        if a and a not in seen:
            seen.add(a); out.append(a)
    return out


def extract_phone_numbers(text: str) -> List[str]:
    phones = []
    if phonenumbers:
        # find numbers with phonenumbers library
        for match in phonenumbers.PhoneNumberMatcher(text, None):
            phones.append(phonenumbers.format_number(match.number, phonenumbers.PhoneNumberFormat.E164))
    else:
        # fallback regex (naive)
        for m in re.finditer(r'(\+?\d[\d\-\s]{7,}\d)', text):
            phones.append(m.group(1).strip())
    # dedupe
    out = []
    for p in phones:
        if p not in out:
            out.append(p)
    return out


def find_business_hours(text: str):
    m = re.search(HOURS_PATTERN, text)
    if not m:
        return None
    start_raw = (m.group("start") or "").strip()
    end_raw = (m.group("end") or "").strip()
    start = normalize_time_str(start_raw)
    end = normalize_time_str(end_raw)
    return {"days": ["Mon","Tue","Wed","Thu","Fri"], "start": start, "end": end, "timezone": "Asia/Kolkata"}


def find_services(text: str):
    services = []
    mapping = {
        "HVAC": ["hvac", "heating", "cooling", "air conditioning"],
        "Plumbing": ["plumb", "plumbing", "sewer", "drain"],
        "Electrical": ["electric", "electrical", "power", "outage"],
        "Landscaping": ["landscap", "lawn", "garden"],
        "General Maintenance": ["maintenance", "maintenance team", "general maintenance"]
    }
    low = text.lower()
    for svc, keywords in mapping.items():
        for k in keywords:
            if k in low:
                services.append(svc)
                break
    return services


def find_emergency_triggers(text: str):
    triggers = []
    candidates = ["gas leak", "leak", "flood", "active flooding", "fire", "no heat", "major leak", "electrical fire"]
    low = text.lower()
    for c in candidates:
        if c in low:
            triggers.append(c)
    return triggers


def find_routing_rules(text: str) -> List[dict]:
    rules = []
    phones = extract_phone_numbers(text)
    # If onboarding or transcript contains "emergency contact" lines, pick them
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    order = 1
    for line in lines:
        if re.search(r'emergency contact|on[- ]?call|on call|escalat', line, re.IGNORECASE) and phones:
            for p in phones:
                rules.append({"order": order, "contact": "Emergency Contact", "phone": p})
                order += 1
            # found emergency routing lines
        elif re.search(r'contact[:\-]', line, re.IGNORECASE):
            # extract trailing phone or email
            # phone if present
            phs = extract_phone_numbers(line)
            contact_name = line.split(':', 1)[0].strip()
            if phs:
                rules.append({"order": order, "contact": contact_name, "phone": phs[0]})
                order += 1
    # fallback: if we have phones but no labeled rule, put the first phone as emergency contact
    if phones and not rules:
        rules.append({"order": 1, "contact": "Primary Contact", "phone": phones[0]})
    return rules


def find_office_address(text: str):
    addrs = extract_addresses_with_spacy_and_heuristic(text)
    return addrs[0] if addrs else None


def extract_memo_from_text(account_id: str, text: str):
    # company (prefer spaCy ORG)
    company = extract_company_with_spacy(text) or None
    # business hours (regex normalized)
    hours = find_business_hours(text)
    questions = []
    if not company:
        # try fallback: first non-empty line
        first_lines = [l.strip() for l in text.splitlines() if l.strip()]
        if first_lines:
            maybe = first_lines[0]
            if len(maybe.split()) <= 6:
                company = maybe
    if not company:
        questions.append("company_name not found in transcript")
    if not hours:
        questions.append("business_hours not found in transcript")
        hours = {"days": [], "start": None, "end": None, "timezone": None}
    services = find_services(text)
    emergency_triggers = find_emergency_triggers(text)
    phones = extract_phone_numbers(text)
    routing = find_routing_rules(text)
    office_address = find_office_address(text)
    memo = AccountMemo(
        account_id=account_id,
        company_name=company,
        business_hours=BusinessHours(**hours),
        office_address=office_address,
        services_supported=services,
        emergency_definition=emergency_triggers,
        emergency_routing_rules=[r for r in routing],
        non_emergency_routing_rules=[],
        call_transfer_rules=CallTransferRules(timeout_seconds=30, retries=2, if_fail_message="We couldn't reach the team; we will open a ticket and call you back."),
        integration_constraints=[],
        after_hours_flow_summary=None,
        office_hours_flow_summary=None,
        questions_or_unknowns=questions,
        notes="Generated by spaCy+heuristic extractor"
    )
    return memo


def write_memo(memo, outputs_dir: str = "outputs", version: str = "v1"):
    out_dir = Path(outputs_dir) / "accounts" / memo.account_id / version
    out_dir.mkdir(parents=True, exist_ok=True)
    memo_path = out_dir / "memo.json"
    memo_path.write_text(memo.json(indent=2, ensure_ascii=False), encoding="utf-8")
    return memo_path


def process_demo_file(filepath: Path, account_id: str, outputs_dir: str = "outputs"):
    text = filepath.read_text(encoding="utf-8")
    memo = extract_memo_from_text(account_id, text)
    memo_path = write_memo(memo, outputs_dir, version="v1")
    print(f"Wrote {memo_path}")
    return memo_path


def main(dataset_dir: str = "dataset", mapping_csv: str = None, outputs_dir: str = "outputs"):
    ds = Path(dataset_dir)
    if mapping_csv:
        import csv
        map_path = Path(mapping_csv)
        if not map_path.exists():
            print("Mapping CSV not found:", map_path)
            return
        with map_path.open(encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                filename = row.get("filename")
                account_id = row.get("account_id")
                typ = (row.get("type") or "demo").strip().lower()
                if not filename or not account_id:
                    print("Skipping invalid mapping row:", row)
                    continue
                fpath = ds / filename
                if not fpath.exists():
                    print("Transcript missing:", fpath)
                    continue
                if typ == "demo":
                    process_demo_file(fpath, account_id, outputs_dir)
                else:
                    print(f"Found onboarding file for account {account_id} at {fpath} (will process later)")
    else:
        for t in sorted(ds.glob("demo_*.txt")):
            account_id = f"acct_{t.stem}"
            process_demo_file(t, account_id, outputs_dir)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="dataset", help="dataset directory")
    parser.add_argument("--mapping", default="dataset/account_map.csv", help="mapping CSV path")
    parser.add_argument("--outputs", default="outputs", help="outputs directory")
    args = parser.parse_args()
    main(args.dataset, args.mapping, args.outputs)