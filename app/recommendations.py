"""
GPT-4o powered recommendations. Falls back to rule-based if Azure OpenAI unavailable.
"""

import json
from schemas.requests import CompanyProfile
from schemas.responses import Recommendation


def generate_recommendations(
    profile: CompanyProfile,
    risk_score: float,
    top_factors: list[str],
) -> list[Recommendation]:
    try:
        return _llm_recommendations(profile, risk_score, top_factors)
    except Exception:
        return _rule_based_recommendations(profile)


def _llm_recommendations(
    profile: CompanyProfile,
    risk_score: float,
    top_factors: list[str],
) -> list[Recommendation]:
    from app.config import get_llm
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = get_llm()
    prompt = f"""You are a cyber security risk analyst. Based on the following company risk profile, provide 4 specific, actionable security recommendations.

Company: {profile.company_name}
Department: {profile.department}
Risk Score: {risk_score}/100
Top Risk Factors: {', '.join(top_factors)}
Profile details:
- Access level: {profile.access_level}
- Failed logins (24h): {profile.failed_logins_24h}
- Security patch delay: {profile.security_patch_delay_days} days
- Policy violations: {profile.policy_violation_count}
- Anomaly score: {profile.anomaly_behavior_score}
- Remote access: {profile.remote_access}
- External IP flag: {profile.external_ip_flag}

Return ONLY a JSON array of 4 recommendations:
[
  {{
    "area": "string",
    "priority": "low" | "medium" | "high" | "critical",
    "action": "specific actionable recommendation",
    "estimated_risk_reduction_pct": <float 0-30>
  }}
]"""

    messages = [
        SystemMessage(
            content="You are a cyber security risk analyst. Return only valid JSON."
        ),
        HumanMessage(content=prompt),
    ]
    response = llm.invoke(messages)
    text = response.content.strip()
    if "```" in text:
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    raw = json.loads(text.strip())
    return [Recommendation(**r) for r in raw]


def _rule_based_recommendations(profile: CompanyProfile) -> list[Recommendation]:
    recs = []

    if profile.failed_logins_24h > 5:
        recs.append(
            Recommendation(
                area="Authentication",
                priority="high",
                action="Enforce MFA and investigate failed login attempts immediately.",
                estimated_risk_reduction_pct=20.0,
            )
        )
    if profile.security_patch_delay_days > 30:
        recs.append(
            Recommendation(
                area="Patch Management",
                priority="critical",
                action=f"Apply overdue security patches immediately ({profile.security_patch_delay_days} days delayed).",
                estimated_risk_reduction_pct=25.0,
            )
        )
    if profile.policy_violation_count > 3:
        recs.append(
            Recommendation(
                area="Policy Compliance",
                priority="high",
                action="Review and remediate policy violations. Schedule compliance training.",
                estimated_risk_reduction_pct=15.0,
            )
        )
    if profile.anomaly_behavior_score > 70:
        recs.append(
            Recommendation(
                area="Behavioural Analytics",
                priority="critical",
                action="Investigate anomalous behaviour pattern. Consider temporary access restriction.",
                estimated_risk_reduction_pct=30.0,
            )
        )
    if profile.access_level in ("high", "admin") and not profile.vpn_usage:
        recs.append(
            Recommendation(
                area="Access Control",
                priority="medium",
                action="Enforce VPN usage for high-privilege accounts accessing corporate resources.",
                estimated_risk_reduction_pct=10.0,
            )
        )

    if not recs:
        recs.append(
            Recommendation(
                area="General",
                priority="low",
                action="Continue monitoring and maintain current security posture.",
                estimated_risk_reduction_pct=5.0,
            )
        )

    return recs[:4]
