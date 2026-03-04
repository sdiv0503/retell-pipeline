# scripts/models.py
from pydantic import BaseModel, Field, validator, root_validator, StrictStr, StrictInt
from typing import List, Optional, Dict, Any
from datetime import time
import re

TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')  # HH:MM

def parse_hhmm(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    v = value.strip()
    if ":" not in v:
        # allow "9" -> "09:00" or "9:30" normalized
        if v.isdigit():
            return f"{int(v):02d}:00"
        return v
    # normalize 9:0 -> 09:00, 9.30 -> 09:30
    v = v.replace('.', ':')
    parts = v.split(':')
    if len(parts) != 2:
        return v
    h, m = parts
    try:
        hh = f"{int(h):02d}"
        mm = f"{int(m):02d}"
        return f"{hh}:{mm}"
    except Exception:
        return v

class BusinessHours(BaseModel):
    days: List[StrictStr] = Field(default_factory=list)
    start: Optional[StrictStr] = None  # normalized "HH:MM"
    end: Optional[StrictStr] = None    # normalized "HH:MM"
    timezone: Optional[StrictStr] = None

    @validator('start', 'end', pre=True, always=True)
    def normalize_time(cls, v):
        return parse_hhmm(v)

    @root_validator
    def check_start_end(cls, values):
        s = values.get('start')
        e = values.get('end')
        if s and not TIME_RE.match(s):
            raise ValueError(f"business_hours.start must be HH:MM, got {s}")
        if e and not TIME_RE.match(e):
            raise ValueError(f"business_hours.end must be HH:MM, got {e}")
        return values

class RoutingRule(BaseModel):
    order: Optional[int] = None
    contact: Optional[StrictStr] = None
    phone: Optional[StrictStr] = None
    team: Optional[StrictStr] = None
    hours: Optional[StrictStr] = None

    @validator('phone')
    def phone_simple_clean(cls, v):
        if v is None:
            return v
        s = re.sub(r"[^\d+]", "", v)
        if len(s) < 7:
            raise ValueError("phone looks too short")
        return v

class CallTransferRules(BaseModel):
    timeout_seconds: Optional[int] = 30
    retries: Optional[int] = 2
    if_fail_message: Optional[StrictStr] = None

    @validator('timeout_seconds', 'retries')
    def non_negative(cls, v):
        if v is None:
            return v
        if v < 0:
            raise ValueError("must be non-negative")
        return v

class AccountMemo(BaseModel):
    account_id: StrictStr
    company_name: Optional[StrictStr] = None
    business_hours: BusinessHours = Field(default_factory=BusinessHours)
    office_address: Optional[StrictStr] = None
    services_supported: List[StrictStr] = Field(default_factory=list)
    emergency_definition: List[StrictStr] = Field(default_factory=list)
    emergency_routing_rules: List[RoutingRule] = Field(default_factory=list)
    non_emergency_routing_rules: List[RoutingRule] = Field(default_factory=list)
    call_transfer_rules: CallTransferRules = Field(default_factory=CallTransferRules)
    integration_constraints: List[StrictStr] = Field(default_factory=list)
    after_hours_flow_summary: Optional[StrictStr] = None
    office_hours_flow_summary: Optional[StrictStr] = None
    questions_or_unknowns: List[StrictStr] = Field(default_factory=list)
    notes: Optional[StrictStr] = None
    meta: Dict[str, Any] = Field(default_factory=dict)

    @validator('account_id')
    def account_id_format(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("account_id must be a non-empty string")
        if ' ' in v:
            raise ValueError("account_id must not contain spaces")
        return v

    @root_validator
    def minimal_contact_or_questions(cls, values):
        # Ensure we either have at least one routing rule or a question
        emergency = values.get('emergency_routing_rules') or []
        non_emergency = values.get('non_emergency_routing_rules') or []
        questions = values.get('questions_or_unknowns') or []
        if not emergency and not non_emergency and not questions:
            # it's acceptable but we want to create a warning on the caller side;
            # we will not raise, because transcripts often omit these.
            values.setdefault('meta', {})
            values['meta']['validation_warnings'] = ["no routing rules present; check transcript"]
        return values