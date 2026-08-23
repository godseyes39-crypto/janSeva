from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import Priority, Role, Status


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------- auth
class RegisterRequest(BaseModel):
    name: str
    mobile: str
    email: str | None = None
    password: str = Field(min_length=6)
    preferred_language: str = "en"
    district: str | None = None
    city: str | None = None
    address: str | None = None


class LoginRequest(BaseModel):
    identifier: str = Field(description="Mobile number or email")
    password: str


class OTPRequest(BaseModel):
    mobile: str


class OTPVerifyRequest(BaseModel):
    mobile: str
    otp: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class UserOut(ORMModel):
    id: str
    name: str
    mobile: str | None
    email: str | None
    role: Role
    preferred_language: str


class ProfileUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    preferred_language: str | None = None
    address: str | None = None
    district: str | None = None
    city: str | None = None
    pincode: str | None = None


# ---------------------------------------------------------------- reference
class DepartmentOut(ORMModel):
    id: str
    name: str
    code: str
    district: str | None = None


class SubcategoryOut(ORMModel):
    id: str
    name: str
    code: str


class CategoryOut(ORMModel):
    id: str
    name: str
    code: str
    department_id: str | None
    subcategories: list[SubcategoryOut] = Field(default_factory=list)


class WardOut(ORMModel):
    id: str
    name: str
    code: str | None
    city: str | None


class OfficerOut(ORMModel):
    id: str
    designation: str | None
    department_id: str
    ward_id: str | None
    escalation_level: int
    is_available: bool


# --------------------------------------------------------------- grievances
class GrievanceCreate(BaseModel):
    text: str = Field(min_length=5, max_length=5000)
    language: str | None = None
    address_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class AttachmentOut(ORMModel):
    id: str
    file_url: str
    file_name: str | None
    file_type: str | None
    ocr_text: str | None
    transcript: str | None
    ai_description: str | None
    uploaded_at: datetime


class AIAnalysisOut(ORMModel):
    detected_language: str | None
    translated_text: str | None
    priority: str | None
    severity: float | None
    urgency_score: float | None
    affected_population: int | None
    location_risk: float | None
    priority_score: float | None
    sentiment: str | None
    summary: str | None
    confidence: float | None
    routing_reason: str | None
    model_name: str | None
    created_at: datetime


class StatusHistoryOut(ORMModel):
    old_status: str | None
    new_status: str
    remarks: str | None
    created_at: datetime


class GrievanceOut(ORMModel):
    id: str
    grievance_number: str
    status: Status
    priority: Priority | None
    severity: float | None
    sentiment: str | None
    original_text: str
    translated_text: str | None
    summary: str | None
    original_language: str | None
    address_text: str | None
    latitude: float | None
    longitude: float | None
    ai_confidence: float | None
    ai_routing_reason: str | None
    duplicate_of_id: str | None
    duplicate_score: float | None
    escalation_level: int
    submitted_at: datetime
    deadline: datetime | None
    resolved_at: datetime | None
    category: CategoryOut | None = None
    subcategory: SubcategoryOut | None = None
    department: DepartmentOut | None = None
    ward: WardOut | None = None
    attachments: list[AttachmentOut] = Field(default_factory=list)


class GrievanceDetail(GrievanceOut):
    history: list[StatusHistoryOut] = Field(default_factory=list)
    analyses: list[AIAnalysisOut] = Field(default_factory=list)
    assigned_officer_name: str | None = None
    related_grievances: list[str] = Field(default_factory=list)


class StatusUpdate(BaseModel):
    status: Status
    remarks: str | None = None


class ReassignRequest(BaseModel):
    department_id: str | None = None
    officer_id: str | None = None
    category_id: str | None = None
    reason: str


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    resolved_successfully: bool = True
    comment: str | None = None


class ReopenRequest(BaseModel):
    reason: str = Field(min_length=5)


class NotificationOut(ORMModel):
    id: str
    title: str
    message: str
    notification_type: str
    is_read: bool
    grievance_id: str | None
    created_at: datetime


# --------------------------------------------------------------------- admin
class RoutingRuleCreate(BaseModel):
    category_id: str | None = None
    subcategory_id: str | None = None
    department_id: str
    ward_id: str | None = None
    priority: str | None = None
    target_officer_id: str | None = None
    priority_order: int = 100


class RoutingRuleOut(ORMModel):
    id: str
    category_id: str | None
    subcategory_id: str | None
    department_id: str
    ward_id: str | None
    priority: str | None
    target_officer_id: str | None
    priority_order: int
    is_active: bool


class SLARuleCreate(BaseModel):
    category_id: str | None = None
    priority: str
    resolution_hours: int = Field(gt=0)
    escalation_hours: int | None = None


class SLARuleOut(ORMModel):
    id: str
    category_id: str | None
    priority: str
    resolution_hours: int
    escalation_hours: int | None
    is_active: bool


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=3)


class TranslateRequest(BaseModel):
    text: str
    source: str | None = None
    target: str = "en"


class CountItem(BaseModel):
    label: str
    count: int


class AnalyticsOverview(BaseModel):
    total: int
    pending: int
    in_progress: int
    resolved: int
    critical: int
    overdue: int
    duplicates: int
    average_resolution_hours: float | None
    resolution_rate: float
    by_status: list[CountItem]
    by_priority: list[CountItem]
    by_department: list[CountItem]
    by_category: list[CountItem]
    ai_accuracy: float | None


class HotspotItem(BaseModel):
    latitude: float
    longitude: float
    count: int
    top_category: str | None
    ward: str | None


TokenResponse.model_rebuild()
