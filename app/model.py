"""
XGBoost model loading and prediction.
"""

import json
import pickle
from pathlib import Path
from functools import lru_cache

import numpy as np

from schemas.requests import CompanyProfile

MODELS_DIR = Path(__file__).parent.parent / "models"

DEPT_MAP = {
    "Operations": 0,
    "Sales": 1,
    "IT": 2,
    "Finance": 3,
    "HR": 4,
    "Engineering": 5,
    "Legal": 6,
    "Other": 7,
}
ACCESS_MAP = {"low": 0, "medium": 1, "high": 2, "admin": 3}


@lru_cache(maxsize=1)
def load_model():
    model_path = MODELS_DIR / "model.pkl"
    scaler_path = MODELS_DIR / "scaler.pkl"
    meta_path = MODELS_DIR / "metadata.json"

    if not model_path.exists():
        raise FileNotFoundError("Model not found. Run: python -m training.train")

    with open(model_path, "rb") as f:
        model = pickle.load(f)
    with open(scaler_path, "rb") as f:
        scaler = pickle.load(f)
    with open(meta_path) as f:
        metadata = json.load(f)

    return model, scaler, metadata


def _profile_to_features(profile: CompanyProfile) -> np.ndarray:
    return np.array(
        [
            [
                DEPT_MAP.get(profile.department, 7),
                ACCESS_MAP.get(profile.access_level, 0),
                profile.login_attempts_24h,
                profile.failed_logins_24h,
                int(profile.remote_access),
                int(profile.vpn_usage),
                profile.data_download_gb,
                int(profile.unusual_file_access),
                profile.privileged_actions_count,
                profile.device_trust_score,
                profile.security_patch_delay_days,
                profile.anomaly_behavior_score,
                int(profile.external_ip_flag),
                profile.policy_violation_count,
            ]
        ]
    )


def _risk_tier(score: float) -> str:
    if score < 25:
        return "low"
    elif score < 50:
        return "moderate"
    elif score < 75:
        return "high"
    return "critical"


def _top_risk_factors(
    profile: CompanyProfile, model, scaler, features: list[str]
) -> list[str]:
    X = _profile_to_features(profile)
    X_sc = scaler.transform(X)
    importances = model.feature_importances_

    # Weight importance by feature value (normalized)
    X_norm = X_sc[0]
    weighted = importances * np.abs(X_norm)
    top_idx = np.argsort(weighted)[::-1][:5]

    readable = {
        "department_enc": "Department risk profile",
        "access_level_enc": "High access level",
        "login_attempts_24h": "Elevated login attempts",
        "failed_logins_24h": "Failed login attempts",
        "remote_access_flag": "Remote access enabled",
        "vpn_usage_flag": "VPN usage pattern",
        "data_download_gb": "High data download volume",
        "unusual_file_access": "Unusual file access detected",
        "privileged_actions_count": "Privileged actions count",
        "device_trust_score": "Low device trust score",
        "security_patch_delay_days": "Security patch delay",
        "anomaly_behavior_score": "Anomalous behavior detected",
        "external_ip_flag": "External IP access",
        "policy_violation_count": "Policy violations",
    }
    return [readable.get(features[i], features[i]) for i in top_idx]


def predict(profile: CompanyProfile) -> dict:
    model, scaler, metadata = load_model()
    X = _profile_to_features(profile)
    X_sc = scaler.transform(X)

    breach_prob = float(model.predict_proba(X_sc)[0][1])
    risk_score = round(breach_prob * 100, 2)
    tier = _risk_tier(risk_score)
    top_factors = _top_risk_factors(profile, model, scaler, metadata["features"])
    confidence = float(np.max(model.predict_proba(X_sc)[0]))

    return {
        "risk_score": risk_score,
        "risk_tier": tier,
        "breach_probability": round(breach_prob, 4),
        "top_risk_factors": top_factors,
        "confidence": round(confidence, 4),
        "model_version": metadata["model_version"],
    }
