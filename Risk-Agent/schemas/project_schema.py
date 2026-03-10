from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

    budget: float = Field(..., gt=0)
    spent_to_date: float = Field(default=0.0, ge=0)
    projected_cost: Optional[float] = None

    start_date: Optional[datetime] = None
    expected_end_date: Optional[datetime] = None
    delay_days: int = Field(default=0, ge=0)

    team_size: int = Field(default=1, ge=1)
    key_roles_filled: int = Field(default=0, ge=0)
    recent_resignations: int = Field(default=0, ge=0)

    industry: Optional[str] = None
    market_region: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None

    budget: Optional[float] = Field(None, gt=0)
    spent_to_date: Optional[float] = Field(None, ge=0)
    projected_cost: Optional[float] = None

    start_date: Optional[datetime] = None
    expected_end_date: Optional[datetime] = None
    delay_days: Optional[int] = Field(None, ge=0)

    team_size: Optional[int] = Field(None, ge=1)
    key_roles_filled: Optional[int] = Field(None, ge=0)
    recent_resignations: Optional[int] = Field(None, ge=0)

    industry: Optional[str] = None
    market_region: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    budget: float
    spent_to_date: float
    projected_cost: Optional[float]
    start_date: Optional[datetime]
    expected_end_date: Optional[datetime]
    delay_days: int
    team_size: int
    key_roles_filled: int
    recent_resignations: int
    industry: Optional[str]
    market_region: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
