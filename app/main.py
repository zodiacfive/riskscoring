from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.model import load_model, predict
from app.recommendations import generate_recommendations
from schemas.requests import CompanyProfile
from schemas.responses import FastRiskScoreResponse, ModelInfo, RiskScoreResponse

load_dotenv()

app = FastAPI(
    title="Cyber Risk Scoring API",
    description="ML-powered cyber breach risk scoring using XGBoost trained on real breach data. GPT-4o powered recommendations.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/model/info", response_model=ModelInfo)
def model_info():
    try:
        _, _, metadata = load_model()
        return ModelInfo(
            model_version=metadata["model_version"],
            algorithm=metadata["algorithm"],
            training_samples=metadata["training_samples"],
            accuracy=metadata["accuracy"],
            auc_roc=metadata["auc_roc"],
            features=metadata["features"],
        )
    except FileNotFoundError as e:
        raise HTTPException(503, detail=str(e))


@app.post("/score", response_model=RiskScoreResponse)
def score(profile: CompanyProfile):
    """Full risk scoring with GPT-4o powered recommendations."""
    try:
        result = predict(profile)
    except FileNotFoundError as e:
        raise HTTPException(503, detail=str(e))

    recommendations = generate_recommendations(
        profile,
        result["risk_score"],
        result["top_risk_factors"],
    )

    return RiskScoreResponse(
        company_name=profile.company_name,
        recommendations=recommendations,
        **result,
    )


@app.post("/score/fast", response_model=FastRiskScoreResponse)
def score_fast(profile: CompanyProfile):
    """Fast risk scoring — no GPT-4o, returns score and factors only."""
    try:
        result = predict(profile)
    except FileNotFoundError as e:
        raise HTTPException(503, detail=str(e))

    return FastRiskScoreResponse(
        company_name=profile.company_name,
        **result,
    )
