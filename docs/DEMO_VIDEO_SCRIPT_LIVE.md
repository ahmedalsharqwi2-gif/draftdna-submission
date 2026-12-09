# Demo video script (recorded from the live public demo)

Status: the recording exists as a silent screen capture; narration is not recorded yet, so there is no finished video file and nothing is uploaded. The video line in docs/DEVPOST_SUBMISSION.md stays PENDING until the owner approves a finished cut and uploads it from his own account.

## What was recorded

- Source: the live public demo, https://ahmedalsharqwi2-gif.github.io/draftdna/, driven in a real browser (headless Chrome, 1920x1080, 30 fps).
- Content: the public build only. Oracle's Elixir real slice and the labelled synthetic demo set. No GRID data and no GRID footage: the GRID slice is local-only and never appears in anything recorded from the public site.
- Length: 1:53 silent. File: `draftdna-demo-live-oe.mp4` (H.264, 1920x1080, 30 fps, 4.5 MB), kept outside the repo.
- Real interactions in the take: dataset health and dashboard, Team Radar on Cloud9 with the 7-axis fingerprint and the macro table, Draft Lab on a real Bo3 series (OE-S-2023-03-30-C9-FLY), Aatrox marked as used and then rejected by the engine with FEARLESS_LOCKED plus legal alternatives, undo, the EXPERIMENTAL win panel with the Elo-only ablation, the Evidence page, and the labelled dataset switch to SYNTHETIC and back.

## Narration lines (for the voice read)

| Window | Line |
|--------|------|
| 0:06-0:16 | "This is DraftDNA, a scouting and draft tool for League of Legends coaches. Everything you see runs on real professional match data." |
| 0:16-0:36 | "Team Radar turns a team's recorded games into a fingerprint: how early they fight, how they control objectives, which side they favour. Here, Cloud9 across thirteen seasons. Every axis is a documented heuristic, not a probability." |
| 0:36-0:48 | "Below it, macro tendencies with the sample size behind each number, and the patches those games came from." |
| 0:48-1:06 | "Draft Lab plans a series under Fearless rules. I mark Aatrox as already used in this series, then ask the engine whether it can be picked again." |
| 1:06-1:18 | "Blocked: pick rejected, Fearless locked, and here are the legal alternatives with their scores. The engine explains every rejection instead of silently refusing." |
| 1:18-1:30 | "The win forecast is labelled experimental, and the panel is blunt about it: an Elo-only model scores the same, so the draft features add nothing yet. That is our own ablation, shown to judges." |
| 1:30-1:41 | "Both datasets are labelled on every screen: the real Oracle's Elixir slice, and a synthetic demo set for the panels that need champion tags." |
| 1:41-1:53 | "Evidence drill-down, sample sizes, and an open repository behind it. DraftDNA. Read the opponent. Rewrite the game." |

## Still to do

1. Generate the voice read (Charon, disclosed as synthetic) for the lines above. Speech generation is a main-agent action, so the lines and windows are the handoff.
2. Retime the picture to the audio, mix at -1.3 dB before AAC, keep true peak under -1 dBTP, no music.
3. Owner review, then he uploads it as Public from his own account and the Devpost video line becomes that URL.

## Claims deliberately not made

- No GRID footage, no GRID statistics and no GRID series in any recorded material.
- No draft order: Oracle's Elixir publishes no per-event draft order and the app assumes the standard competitive sequence, saying so on screen.
- No series format from data that does not carry one, no Fearless claim about how a recorded series was played, no win-probability or draft-impact claim.
