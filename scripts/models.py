from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class BusinessHours(BaseModel):
    days: List[str] = Field(default_factory=list)
    start: Optional[str] = None  # HH:MM
    end: Optional[str] = None    # HH:MM
    timezone: Optional[str] = None

class RoutingRule(BaseModel):
    order: Optional[int] = None
    contact: Optional[str] = None
    phone: Optional[str] = None
    team: Optional[str] = None
    hours: Optional[str] = None

class CallTransferRules(BaseModel):
    timeout_seconds: Optional[int] = 30
    retries: Optional[int] = 2
    if_fail_message: Optional[str] = None

class AccountMemo(BaseModel):
    account_id: str
    company_name: Optional[str] = None
    business_hours: BusinessHours = BusinessHours()
    office_address: Optional[str] = None
    services_supported: List[str] = Field(default_factory=list)
    emergency_definition: List[str] = Field(default_factory=list)
    emergency_routing_rules: List[RoutingRule] = Field(default_factory=list)
    non_emergency_routing_rules: List[RoutingRule] = Field(default_factory=list)
    call_transfer_rules: CallTransferRules = CallTransferRules()
    integration_constraints: List[str] = Field(default_factory=list)
    after_hours_flow_summary: Optional[str] = None
    office_hours_flow_summary: Optional[str] = None
    questions_or_unknowns: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    meta: Dict[str, Any] = Field(default_factory=dict)