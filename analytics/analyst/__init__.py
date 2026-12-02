"""AI-analyst layer (brief 22-23). Rule-based by default; nothing requires an AI service."""
from analytics.analyst.claims import Claim, Explanation, RULE_BASED, LLM_USER_KEY
from analytics.analyst.explainer import explain
from analytics.analyst.citations import check_claims, check_raw_output
from analytics.analyst.byok import LLMSettings, analyse, mode_label
