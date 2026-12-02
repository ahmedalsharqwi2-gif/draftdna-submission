# analytics/analyst
- `explainer.explain(ds, team_id)`: rule-based, no model. Each claim has evidence ids and caveats.
- `citations.check_claims / check_raw_output`: reject any claim with no evidence id or an id not in the known set. Same checker for LLM output.
- `safety.py`: dataset strings are data. Sanitised, capped, only passed as quoted JSON. Output length capped.
- `byok.py`: optional stub, off by default. Caller passes a transport function; the key is a call argument and is never stored. Labels: "Rule-based" / "LLM (user key)". Failed checks fall back to rule-based.
Heuristic scores only, never probabilities. Synthetic demo data.
