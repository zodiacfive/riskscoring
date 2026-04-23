from typing import Literal
from pydantic import BaseModel, Field


class CompanyProfile(BaseModel):
    company_name: str
    department: Literal[
        "Operations", "Sales", "IT", "Finance", "HR", "Engineering", "Legal", "Other"
    ]
    access_level: Literal["low", "medium", "high", "admin"]
    login_attempts_24h: int = Field(ge=0)
    failed_logins_24h: int = Field(ge=0)
    remote_access: bool
    vpn_usage: bool
    data_download_gb: float = Field(ge=0)
    unusual_file_access: bool
    privileged_actions_count: int = Field(ge=0)
    device_trust_score: float = Field(ge=0, le=100)
    security_patch_delay_days: int = Field(ge=0)
    anomaly_behavior_score: float = Field(ge=0, le=100)
    external_ip_flag: bool
    policy_violation_count: int = Field(ge=0)
