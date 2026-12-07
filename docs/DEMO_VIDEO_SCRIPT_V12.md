# Demo video v12 script (INTERNAL DRAFT, not uploaded; Ahmed reviews before any YouTube upload)

Limits: under 3:00 (target 2:45), English, generated Charon voice (disclosed), no music, no third-party logos, no PyCharm footage. Public YouTube only after Ahmed approves.

GRID footage rules (license S4(b) + Cloud9 staff forum answers, verified Dec 7): derived stats, charts and per-game draft records only. No raw event JSON, no downloadable data, no bulk excerpts. Local build `VITE_GRID_DEMO=1` is used for capture only; it is never deployed. Visible badge: "REAL - GRID LOCAL DEMO". Series format, Fearless status and player roles are unknown in GRID: never claim them on screen or in narration.

| # | Time | Visual | Narration |
|---|------|--------|-----------|
| 1 | 0:00-0:10 | Title, then GRID-local dashboard: 728 series, 1,697 games, 44 teams, quality pass | "Draft prep still lives in spreadsheets. DraftDNA turns real pro League of Legends records into a scouting brief. This is the official GRID hackathon data: seven hundred twenty-eight series, run locally under its license." |
| 2 | 0:10-0:35 | Team Radar on a GRID team: fingerprint (7 axes), pick/ban order from real draft logs | "Every axis comes from recorded drafts and objectives. Real pick and ban order, not an assumed sequence. Each number shows its sample size and source games." |
| 3 | 0:35-1:00 | OE dataset (public demo): Cloud9 2014-2026 fingerprint | "The public demo runs on Oracle's Elixir: one thousand sixty-eight Cloud9 games across thirteen seasons. The 2026 slice alone is one hundred seven." |
| 4 | 1:00-1:30 | Counter-strategy panel: opponent game-1 picks, Fearless-era tendency | "The counter-strategy panel shows what an opponent opens with and which comfort picks they reach for in later games." |
| 5 | 1:30-2:00 | Draft Lab on real data: locked pick rejection with reason, undo | "Draft Lab enforces Fearless legality and explains every rejection. Recommendations are heuristic indices with evidence links." |
| 6 | 2:00-2:25 | Win-probability panel, label EXPERIMENTAL; ablation line | "Our win forecast is experimental, and we say so. On eighty-three thousand pro games, an Elo-only model scores sixty-four percent, and the full model the same. The extra features add nothing yet. It is a forecast, not a causal claim." |
| 7 | 2:25-2:40 | audit_evidence repo page (Junie sessions; Air session only if real by then) | "Two Junie sessions wrote and extended tests under human review. Prompts, logs and review notes are public in the repository." |
| 8 | 2:40-2:48 | End card + Riot boilerplate line | "DraftDNA. Read the opponent. Rewrite the game." |

Open before recording: scene 7 gets Air footage only after a genuine Air session (Dec 9 tutorial anchor); winprob scene wording to be checked against the Brier/calibration table once added.
