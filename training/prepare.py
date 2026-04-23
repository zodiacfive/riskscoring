"""
Prepare the Kaggle Enterprise Cloud Data Breach dataset for training.
Maps raw dataset columns to our CompanyProfile feature space.
"""

import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
OUT_PATH = DATA_DIR / "prepared.csv"


def prepare():
    df = pd.read_csv(
        DATA_DIR / "Enterprise_Cloud_Data_Breach_Risk_Prediction_Dataset.csv"
    )

    # Map department to numeric
    dept_map = {
        "Operations": 0,
        "Sales": 1,
        "IT": 2,
        "Finance": 3,
        "HR": 4,
        "Engineering": 5,
        "Legal": 6,
        "Other": 7,
    }
    df["department_enc"] = df["department"].map(dept_map).fillna(7)

    # Map access_level to numeric
    access_map = {"low": 0, "medium": 1, "high": 2, "admin": 3}
    df["access_level_enc"] = df["access_level"].map(access_map).fillna(0)

    features = [
        "department_enc",
        "access_level_enc",
        "login_attempts_24h",
        "failed_logins_24h",
        "remote_access_flag",
        "vpn_usage_flag",
        "data_download_gb",
        "unusual_file_access",
        "privileged_actions_count",
        "device_trust_score",
        "security_patch_delay_days",
        "anomaly_behavior_score",
        "external_ip_flag",
        "policy_violation_count",
    ]

    prepared = df[features + ["breach_risk_label"]].copy()
    prepared.to_csv(OUT_PATH, index=False)
    print(f"Prepared {len(prepared)} rows → {OUT_PATH}")
    print(f"Breach rate: {prepared['breach_risk_label'].mean():.2%}")
    return prepared


if __name__ == "__main__":
    prepare()
