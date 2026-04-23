"""
Train XGBoost cyber risk model on prepared dataset.
Saves model + metadata to models/ directory.
"""

import json
import pickle
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
from xgboost import XGBClassifier

from training.prepare import prepare

MODELS_DIR = Path(__file__).parent.parent / "models"
MODELS_DIR.mkdir(exist_ok=True)

FEATURES = [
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

MODEL_VERSION = "1.0.0"


def train():
    df = prepare()

    X = df[FEATURES].values
    y = df["breach_risk_label"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc = scaler.transform(X_test)

    model = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
    )
    model.fit(X_train_sc, y_train, eval_set=[(X_test_sc, y_test)], verbose=False)

    y_pred = model.predict(X_test_sc)
    y_prob = model.predict_proba(X_test_sc)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_prob)

    print(f"\nAccuracy : {accuracy:.4f}")
    print(f"AUC-ROC  : {auc:.4f}")
    print(classification_report(y_test, y_pred))

    # Feature importance
    importance = dict(zip(FEATURES, model.feature_importances_.tolist()))
    top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)
    print("\nTop features:")
    for feat, imp in top_features[:5]:
        print(f"  {feat}: {imp:.4f}")

    # Save
    with open(MODELS_DIR / "model.pkl", "wb") as f:
        pickle.dump(model, f)
    with open(MODELS_DIR / "scaler.pkl", "wb") as f:
        pickle.dump(scaler, f)

    metadata = {
        "model_version": MODEL_VERSION,
        "algorithm": "XGBoostClassifier",
        "training_samples": len(X_train),
        "accuracy": round(accuracy, 4),
        "auc_roc": round(auc, 4),
        "features": FEATURES,
        "feature_importance": {k: round(v, 4) for k, v in importance.items()},
    }
    with open(MODELS_DIR / "metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    print(f"\nModel saved to {MODELS_DIR}/")
    return metadata


if __name__ == "__main__":
    train()
