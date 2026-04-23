from typing import Literal
from pydantic import BaseModel, Field


class Recommendation(BaseModel):
    area: str
    priority: Literal["low", "medium", "high", "critical"]
    action: str
    estimated_risk_reduction_pct: float


class RiskScoreResponse(BaseModel):
    company_name: str
    risk_score: float = Field(ge=0, le=100)
    risk_tier: Literal["low", "moderate", "high", "critical"]
    breach_probability: float = Field(ge=0, le=1)
    top_risk_factors: list[str]
    recommendations: list[Recommendation]
    confidence: float = Field(ge=0, le=1)
    model_version: str


class FastRiskScoreResponse(BaseModel):
    company_name: str
    risk_score: float = Field(ge=0, le=100)
    risk_tier: Literal["low", "moderate", "high", "critical"]
    breach_probability: float = Field(ge=0, le=1)
    top_risk_factors: list[str]
    model_version: str


class ModelInfo(BaseModel):
    model_version: str
    algorithm: str
    training_samples: int
    accuracy: float
    auc_roc: float
    features: list[str]
