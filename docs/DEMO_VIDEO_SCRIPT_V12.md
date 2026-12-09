# Demo video v12 script (INTERNAL DRAFT, not uploaded; Ahmed reviews before any YouTube upload)

Limits: under 3:00 (target 2:45), English, generated Charon voice (disclosed), no music, no third-party logos, no PyCharm footage. Public YouTube only after Ahmed approves.

GRID footage rules (license S4(b) + Cloud9 staff forum answers, verified Dec 7): derived stats, charts and per-game draft records only. No raw event JSON, no downloadable data, no bulk excerpts. Local build `VITE_GRID_DEMO=1` is used for capture only; it is never deployed. Visible badge: "REAL - GRID LOCAL DEMO". Series format, Fearless status and player roles are unknown in GRID: never claim them on screen or in narration. GRID publishes no draft order either, so no pick/ban sequence is shown or claimed.

## Silent cut v12 (captured 2026-12-09, real screen footage)

File: `draftdna-v12-silent-cut.mp4`, 1920x1080, 30 fps, 2:28, no audio yet. Each scene is a scripted real interaction recorded in headless Chrome against the built app (GRID local build on port 4180 for scenes 1-2, the Oracle's Elixir public build on port 4181 for scenes 3-6, the public repo for scene 7, a rendered end card for scene 8).

| # | Cut length | Visual (what the footage shows) | Narration line (for the Charon read) |
|---|-----------|----------------------------------|--------------------------------------|
| 1 | 0:00-0:10 (10 s) | GRID-local dashboard: 728 series, 1,697 games, 44 teams, dataset-health strip, REAL - GRID LOCAL DEMO badge | "Draft prep still lives in spreadsheets. DraftDNA turns real pro League of Legends records into a scouting brief. This is the official GRID hackathon data, run locally under its license: seven hundred twenty-eight series." |
| 2 | 0:10-0:35 (25 s) | Team Radar on a GRID team: 7-axis tactical fingerprint, then the macro-tendency table with objective shares and first-take rates | "Every axis comes from recorded matches: objectives taken, first-blood timing, side bias, win rate. Each number shows its sample size, and the macro table links back to the games behind it." |
| 3 | 0:35-0:52 (17 s) | Oracle's Elixir public build: Cloud9 fingerprint on the real OE slice | "The public demo runs on Oracle's Elixir: one thousand sixty-eight Cloud9 games across thirteen seasons, and the 2026 slice alone is one hundred seven." |
| 4 | 0:52-1:16 (24 s) | Counter-strategy panel for an opponent vs Cloud9: sample size, game-1 pick rates, Fearless-era games 3-5 comfort picks | "The counter-strategy panel counts what an opponent actually did against Cloud9: their game-one picks, their comfort picks in later games, and how they respond when a champion is banned. Counts, not models." |
| 5 | 1:16-1:59 (43 s) | Draft Lab on a real Bo3 series: mark Aatrox used, save, ask the engine to check Aatrox, blocked with CH-AATROX: pick rejected (FEARLESS_LOCKED) plus legal alternatives, then undo | "Draft Lab enforces the Fearless ruleset. Mark a champion as used, ask the engine whether it is legal, and it blocks the pick, names the reason, and lists the legal alternatives. Every recommendation is a heuristic index with its evidence, never a win probability." |
| 6 | 1:59-2:15 (16 s) | Pre-game win probability panel: EXPERIMENTAL label, the ablation line (Elo-only 64.0%, full model 64.0%), the paired-bootstrap note | "Our win forecast is experimental, and the panel says so. On eighty-three thousand pro games, an Elo-only model scores sixty-four percent, and the full model scores the same. The draft features add nothing yet." |
| 7 | 2:15-2:26 (11 s) | audit_evidence page in the public repo: Junie session folders, prompts and logs | "The Junie sessions that wrote and extended the test suite are in the repository: prompts, logs and review notes, under human review." |
| 8 | 2:26-2:29 (3 s) | End card: DraftDNA, "Read the opponent. Rewrite the game.", Riot boilerplate | "DraftDNA. Read the opponent. Rewrite the game." |

Notes on the cut:
- Scene 5 runs long (43 s) because the in-browser engine takes about 15 s to warm up after Create session; that dead time is at the start of the clip and can be trimmed to about 30 s once the narration length is known.
- Scene 8 at 3 s is shorter than a spoken end line; hold the card or lengthen it once the last narration line is measured.
- Scenes are trimmed or slightly slowed to match the final narration durations; nothing in the footage is synthetic or re-staged.
- Scene 7 gets Air footage only after a genuine Air session.

## Still to do before this is a review cut
1. Charon narration: eight WAV lines matching the table above (speech generation is a main-agent action here, so the lines above are the handoff).
2. Retime clips to the narration, mix at -1.3 dB before AAC (as with v11), keep true peak under -1 dBTP.
3. Visual check of the whole cut at speed, then hand the mp4 to Ahmed. No upload.

## Claims deliberately not made in v12
- No pick/ban order. Oracle's Elixir does not publish per-event draft order and GRID publishes no draft order at all; the app assumes the standard competitive sequence and says so on screen. An earlier draft of this script said "real pick and ban order" in scene 2; that claim was false and is removed.
- No series format from GRID. GRID publishes no format metadata, so the Draft Lab series label now reads "3 games recorded" instead of "Bo3" on the GRID dataset (DraftLab.tsx), and the label stays "Bo3" only where the format is real metadata (Oracle's Elixir, synthetic).
- No Fearless claim about GRID series. The Fearless checkbox is a planning choice the user makes, not a statement about how the recorded series was played.
- No win-probability or draft-impact claim; the panel states the Elo-only ablation.
