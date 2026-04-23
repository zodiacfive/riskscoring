# Cyber Risk Scoring API

ML-powered API that scores cyber breach risk for enterprise users using XGBoost trained on real breach data, with GPT-4o powered remediation recommendations.

## What it does

- Accepts a company/user risk profile via REST API
- Predicts breach probability using XGBoost (trained on 10,000 real enterprise breach records)
- Returns risk score (0–100), risk tier, top contributing factors
- Generates actionable security recommendations via Azure OpenAI GPT-4o
- Falls back to rule-based recommendations if Azure OpenAI is unavailable

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Pydantic v2 |
| ML Model | XGBoost (scikit-learn pipeline) |
| LLM | Azure OpenAI GPT-4o |
| LLM Orchestration | LangChain (langchain-openai) |
| Data | Kaggle Enterprise Cloud Data Breach Dataset (10,000 rows) |
| Containerisation | Docker |
| Infrastructure | Azure Container Apps (Terraform) |
| Secrets | Azure Key Vault |

## Project Structure

```
cyber-risk-scoring/
  app/
    main.py             # FastAPI app — 4 endpoints
    config.py           # Azure OpenAI client config
    model.py            # XGBoost load, feature engineering, predict
    recommendations.py  # GPT-4o + rule-based recommendations
  schemas/
    requests.py         # CompanyProfile — Pydantic input schema
    responses.py        # RiskScoreResponse, ModelInfo — output schemas
  training/
    prepare.py          # Kaggle dataset → feature engineering
    train.py            # XGBoost training + model persistence
  models/
    model.pkl           # Trained XGBoost model
    scaler.pkl          # StandardScaler
    metadata.json       # Accuracy, AUC, feature importance
  data/
    Enterprise_Cloud_Data_Breach_Risk_Prediction_Dataset.csv
  terraform/            # Azure Container Apps, OpenAI, Key Vault
  Dockerfile
  requirements.txt
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/model/info` | Model version, accuracy, AUC, features |
| POST | `/score` | Full scoring + GPT-4o recommendations |
| POST | `/score/fast` | Score only, no LLM (faster, cheaper) |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Train the model
python3 -m training.train

# 3. Copy and fill env
cp .env.example .env

# 4. Run the API
uvicorn app.main:app --reload

# 5. Open docs
open http://localhost:8000/docs
```

## Sample Request

```bash
curl -X POST http://localhost:8000/score/fast \
  -H "Content-Type: application/json" \
  -d '{
    "company_name": "Acme Corp",
    "department": "Finance",
    "access_level": "high",
    "login_attempts_24h": 12,
    "failed_logins_24h": 7,
    "remote_access": true,
    "vpn_usage": false,
    "data_download_gb": 4.5,
    "unusual_file_access": true,
    "privileged_actions_count": 15,
    "device_trust_score": 42.0,
    "security_patch_delay_days": 45,
    "anomaly_behavior_score": 78.0,
    "external_ip_flag": true,
    "policy_violation_count": 6
  }'
```

## Sample Response

```json
{
  "company_name": "Acme Corp",
  "risk_score": 87.4,
  "risk_tier": "critical",
  "breach_probability": 0.874,
  "top_risk_factors": [
    "Anomalous behavior detected",
    "Security patch delay",
    "High data download volume",
    "Failed login attempts",
    "Elevated login attempts"
  ],
  "model_version": "1.0.0"
}
```

## Model Details

| Metric | Value |
|---|---|
| Algorithm | XGBoost Classifier |
| Training samples | 8,000 |
| Test samples | 2,000 |
| Accuracy | 85.05% |
| Training data | Kaggle Enterprise Cloud Data Breach Dataset |

**Feature importance (top 5):**
- `data_download_gb` — 8.23%
- `device_trust_score` — 8.08%
- `anomaly_behavior_score` — 8.07%
- `remote_access_flag` — 7.94%
- `policy_violation_count` — 7.92%

## Azure Infrastructure (Terraform)

```
rg-cyber-risk (Resource Group)
  ├── Azure OpenAI          → GPT-4o deployment
  ├── Azure Blob Storage    → model artifact storage
  ├── Azure Key Vault       → API keys, connection strings
  └── Azure Container Apps  → FastAPI hosting
```

---

## Interview Tips

### Architecture questions

**Q: Why XGBoost over a neural network?**
XGBoost is interpretable — feature importance tells you exactly which factors drove the score. Insurance/security use cases require explainability for compliance and auditing. Neural networks are black boxes. XGBoost also trains in seconds on tabular data and generalises well with small datasets.

**Q: Why two endpoints — `/score` and `/score/fast`?**
Cost and latency trade-off. GPT-4o recommendations cost ~$0.01-0.03 per call and add 2-3 seconds latency. For bulk scoring or dashboards where recommendations aren't needed, `/score/fast` gives the same ML result instantly for free. The caller decides based on their use case.

**Q: How does the fallback work in recommendations.py?**
`generate_recommendations()` wraps the GPT-4o call in a try/except — if Azure OpenAI is unavailable, rate-limited, or throws any exception, it falls back to `_rule_based_recommendations()` which uses deterministic if/else logic on the profile fields. The API never returns a 500 due to an LLM failure.

**Q: How would you improve the model in production?**
1. Replace synthetic Kaggle data with real incident logs from SIEM/SOAR tools
2. Add time-series features (rolling 7-day anomaly trend)
3. Retrain monthly via Azure ML pipeline triggered by new incident data
4. Add SHAP values per prediction for per-user explainability
5. Monitor for data drift using Azure ML's data drift detection

**Q: How do you handle model versioning?**
`metadata.json` stores version, accuracy, and feature list alongside the model pickle. The `/model/info` endpoint exposes this. In production, models would be versioned in Azure ML model registry — each deployment references a specific version, enabling rollback.

**Q: What is Pydantic doing here beyond basic validation?**
`Field(ge=0, le=100)` constraints mean invalid inputs (negative scores, impossible values) are rejected at the API boundary before hitting the model — the model never sees malformed input. `Literal` types constrain categoricals to the exact values the model was trained on, preventing silent encoding errors.

**Q: How would you add authentication?**
Azure Entra ID OAuth2 — add a `get_current_user` FastAPI dependency that verifies the JWT Bearer token against Azure AD. Each request must carry a valid token from the registered app. This also gives you `user_id` for per-user audit logging.

**Q: Why LangChain for a single LLM call?**
Consistent interface — if we swap Azure OpenAI for another provider (Anthropic, Gemini), only `config.py` changes. LangChain also handles retries, timeouts, and streaming out of the box. For a single call it's lightweight overhead with future flexibility.

### Data questions

**Q: Where does the training data come from?**
Kaggle Enterprise Cloud Data Breach Risk Prediction Dataset — 10,000 enterprise user records with behavioural features (login patterns, file access, patch delay, policy violations) and a binary breach label. Features were selected to match observable signals in real enterprise security tooling.

**Q: How would you handle class imbalance?**
The current dataset is roughly balanced. For real breach data (typically 1-5% positive rate), use `scale_pos_weight` in XGBoost (ratio of negatives to positives), SMOTE oversampling, or adjust the classification threshold based on precision-recall curve rather than accuracy.
