from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


# ─── AUTH ────────────────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    access: str
    refresh: str


class RefreshRequest(BaseModel):
    refresh: str


class TokenAccessResponse(BaseModel):
    access: str


# ─── USER / PROFILE ──────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    phone_number: Optional[str] = ""
    location: Optional[str] = ""
    zone: Optional[str] = "West"



class ProfileUpdateRequest(BaseModel):
    phone_number: Optional[str] = None
    location: Optional[str] = None
    username: Optional[str] = None


class ProfileOut(BaseModel):
    phone_number: str = ""
    location: str = ""
    system_id: str = ""
    zone: str = "West"
    last_login: Optional[str] = None



class UserOut(BaseModel):
    id: str
    username: str
    email: str
    profile: ProfileOut
    is_staff: bool = False
    is_superuser: bool = False
    last_login: Optional[str] = None


# ─── ISSUE REPORTS ───────────────────────────────────────────────────────────

class IssueReportIn(BaseModel):
    node_id: Optional[str] = ""
    description: str


class IssueReportOut(BaseModel):
    id: str
    node_id: str = ""
    description: str
    status: str = "Pending"
    created_at: str


class IssueReportAdminOut(BaseModel):
    id: str
    node_id: str = ""
    description: str
    status: str = "Pending"
    created_at: str
    reported_by_username: str = ""
    reported_by_email: str = ""
    reported_by_phone: str = "-"
    reported_by_location: str = "-"


class IssueStatusUpdate(BaseModel):
    status: str


# ─── DASHBOARD ───────────────────────────────────────────────────────────────

class AlertOut(BaseModel):
    id: str
    message: str
    time: str


class EnergySavingsOut(BaseModel):
    percentage: float
    change: float


class ScheduleItemOut(BaseModel):
    time: str
    level: int


class LightStatusOut(BaseModel):
    unknown: int
    fault: int
    disconnected: int


class InventoryOut(BaseModel):
    light: int
    ccms: int


class DashboardOut(BaseModel):
    energySavings: EnergySavingsOut
    smartSchedule: List[ScheduleItemOut]
    lightStatus: LightStatusOut
    alerts: List[AlertOut]
    deviceLifespan: int
    inventory: InventoryOut


# ─── ENERGY ──────────────────────────────────────────────────────────────────

class EnergyDataPoint(BaseModel):
    time: str
    R: float
    Y: float
    B: float


class EnergyHistoryItem(BaseModel):
    id: str
    time: str
    total_kw: float
    vln: float
    vll: float
    pf: float
    ret_temp: float
    duct_temp: float
    status: str
    status_color: str


# ─── RESIDENTS ───────────────────────────────────────────────────────────────

class ResidentStatOut(BaseModel):
    id: str
    username: str
    email: str
    phone_number: str = ""
    location: str = ""
    system_id: str = ""
    units: float
    cost: float
    pf: float
    status: str
