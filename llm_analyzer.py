"""Optional natural-language campaign explanations.

Rule-based metrics, classifications, recommendations, and approval decisions
are never sent to the LLM for authority. Without a configured key this module
returns an explicitly labeled deterministic fallback.
"""
from pydantic import BaseModel, Field, ValidationError
import json
import re
from urllib.request import Request, urlopen
import config

class Explanation(BaseModel):
    explanation: str = Field(min_length=1)

class MarketingReport(BaseModel):
    summary: str = Field(min_length=1)
    observations: list[str] = Field(default_factory=list,max_length=6)
    recommendation_notes: list[str] = Field(default_factory=list,max_length=6)

def validate_explanation(raw: str) -> Explanation:
    return Explanation.model_validate(json.loads(raw))

def validate_marketing_report(raw: str) -> MarketingReport:
    cleaned=re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    return MarketingReport.model_validate(json.loads(cleaned))

def _call_local(prompt: str) -> str:
    payload=json.dumps({"model":config.LOCAL_LLM_MODEL,"messages":[{"role":"user","content":prompt}],"temperature":0.2,"max_tokens":700}).encode()
    request=Request(config.LOCAL_LLM_BASE_URL+"/chat/completions",data=payload,headers={"Content-Type":"application/json"},method="POST")
    with urlopen(request,timeout=config.LLM_TIMEOUT_SECONDS) as response:
        result=json.loads(response.read().decode())
    return result["choices"][0]["message"]["content"].strip()

def _model_text(prompt: str) -> str:
    provider=config.LLM_PROVIDER
    if provider in {"local","llama_cpp","llama.cpp"}:
        return _call_local(prompt)
    if provider=="groq":
        if not config.GROQ_API_KEY: raise ValueError("GROQ_API_KEY is not configured")
        from groq import Groq
        return Groq(api_key=config.GROQ_API_KEY).chat.completions.create(model=config.GROQ_MODEL,messages=[{"role":"user","content":prompt}],temperature=0.2,max_tokens=700).choices[0].message.content.strip()
    if provider=="openai":
        if not config.OPENAI_API_KEY: raise ValueError("OPENAI_API_KEY is not configured")
        from openai import OpenAI
        return OpenAI(api_key=config.OPENAI_API_KEY).chat.completions.create(model=config.OPENAI_MODEL,messages=[{"role":"user","content":prompt}],temperature=0.2,max_tokens=700).choices[0].message.content.strip()
    if provider=="gemini":
        if not config.GEMINI_API_KEY: raise ValueError("GEMINI_API_KEY is not configured")
        import google.generativeai as genai
        genai.configure(api_key=config.GEMINI_API_KEY)
        return genai.GenerativeModel(config.GEMINI_MODEL).generate_content(prompt).text.strip()
    raise ValueError("No LLM provider is configured")

def _rule_report(snapshot: dict) -> dict:
    totals=snapshot.get("totals",{})
    campaigns=snapshot.get("campaigns",[])
    recommendations=snapshot.get("recommendations",[])
    summary=(f"Report for {len(campaigns)} uploaded campaign(s): "
             f"{totals.get('clicks','N/A')} clicks, {totals.get('platform_leads','N/A')} platform leads, "
             f"spend {totals.get('spend','N/A')}. CRM attribution: {totals.get('lead_attribution','unavailable')}.")
    observations=[]
    for item in campaigns:
        clicks=item.get("clicks"); leads=item.get("leads")
        if clicks is not None and leads == 0:
            observations.append(f"{item.get('campaign_name','Campaign')}: clicks recorded with zero platform leads; verify tracking.")
    notes=[f"{item.get('campaign_name','Campaign')}: {item.get('explanation','Review available campaign evidence.') }" for item in recommendations[:6]]
    return {"source":"Rule-generated fallback","summary":summary,"observations":observations,"recommendation_notes":notes}

def generate_marketing_report(snapshot: dict) -> dict:
    """Create a data-bounded narrative; rules remain responsible for actions."""
    fallback=_rule_report(snapshot)
    try:
        prompt=("You are a marketing reporting assistant. Use only facts and numbers in the JSON input. "
                "Do not invent metrics, causes, outcomes, or campaign details. Treat forecasts as uncertain trends. "
                "Do not change or create bid/budget actions; only explain the supplied deterministic recommendations. "
                "Return JSON with exactly: summary (string), observations (array of up to 6 strings), "
                "recommendation_notes (array of up to 6 strings). Keep it concise.\nINPUT:\n"+
                json.dumps(snapshot,ensure_ascii=False,allow_nan=False))
        report=validate_marketing_report(_model_text(prompt))
        return {"source":"LLM-generated","summary":report.summary,"observations":report.observations,"recommendation_notes":report.recommendation_notes}
    except Exception:
        return fallback

def explain_campaign(campaign: dict) -> dict:
    provider=config.LLM_PROVIDER
    key=config.llm_credentials_available()
    evidence=f"{campaign.get('campaign_name','Campaign')}: {campaign.get('clicks','unavailable')} clicks, {campaign.get('leads','unavailable')} platform leads, spend {campaign.get('spend','unavailable')}."
    if not key: return {"source":"Rule-generated","explanation":evidence+" Add an optional LLM provider key for a natural-language explanation."}
    prompt="Return only JSON with one string field explanation. Explain these supplied marketing metrics without adding facts: "+evidence
    try:
        if provider=="groq":
            from groq import Groq
            raw=Groq(api_key=config.GROQ_API_KEY).chat.completions.create(model=config.GROQ_MODEL,messages=[{"role":"user","content":prompt}],temperature=0).choices[0].message.content
        elif provider=="openai":
            from openai import OpenAI
            raw=OpenAI(api_key=config.OPENAI_API_KEY).chat.completions.create(model=config.OPENAI_MODEL,messages=[{"role":"user","content":prompt}],temperature=0).choices[0].message.content
        elif provider=="gemini":
            import google.generativeai as genai
            genai.configure(api_key=config.GEMINI_API_KEY)
            raw=genai.GenerativeModel(config.GEMINI_MODEL).generate_content(prompt).text
        elif provider in {"local","llama_cpp","llama.cpp"}:
            raw=_call_local(prompt)
        else: raise ValueError("Unknown LLM provider")
        return {"source":"LLM-generated","explanation":validate_explanation(raw).explanation}
    except (Exception, ValidationError):
        return {"source":"Rule-generated fallback","explanation":evidence+" The optional LLM response was unavailable or invalid."}
