# Demo video script (recorded from the live public demo)

Status: a finished cut exists with narration, mixed and verified, and it is NOT uploaded. The owner uploads it from his own account; until then the video line in docs/DEVPOST_SUBMISSION.md stays PENDING.

Final file: `draftdna-demo-narrated-v4.mp4`, 1:49.9 (109.93 s), 1920x1080, 30 fps, H.264 + AAC 192 kb/s 48 kHz mono, 5.7 MB, no music. Kept outside the repo.

## Structure

| Time | Picture | Narration |
|------|---------|-----------|
| 0:00-0:05 | Title card: project name, one line on what it is, synthetic-voice disclosure, independence line | none |
| 0:11-0:19 | Dashboard on the real Oracle's Elixir slice | "This is DraftDNA, a scouting and draft tool for League of Legends coaches, built on real professional match data." |
| 0:19-0:35 | Team Radar on Cloud9: 7-axis fingerprint | "Team Radar turns a team's recorded games into a fingerprint: how early they fight, how they take objectives, which side they favour. This is Cloud9 across thirteen seasons. Every axis is a documented heuristic, not a probability." |
| 0:36-0:43 | Macro tendencies with games and patches behind each row | "Below it, macro tendencies, each with the number of games behind it and the patches those games came from." |
| 0:44-0:59 | Draft Lab, real series OE-S-2023-03-30-C9-FLY, Aatrox marked used | "Draft Lab sets up a series under Fearless rules. That is the app's own assumption, not something the data states. This series has three recorded games. I mark Aatrox as used, then ask the engine whether it can be picked again." |
| 0:59-1:08 | Pick rejected, FEARLESS_LOCKED, legal alternatives listed | "Blocked. The engine says the pick is rejected, Fearless locked, and lists the legal alternatives with their scores." |
| 1:09-1:20 | Pre-game win probability panel, labelled EXPERIMENTAL, Elo-only ablation | "The win forecast is labelled experimental, and it is blunt: an Elo-only model scores the same, so these draft features add nothing yet." |
| 1:21-1:30 | Dataset switch, real and synthetic both labelled on screen | "Both datasets are labelled on every screen: a real Oracle's Elixir slice, and a synthetic set for panels that need champion tags." |
| 1:32-1:42 | Evidence drill-down on a real OE match, sample sizes, open repo | "Evidence drill-down, sample sizes, and an open repository behind it. DraftDNA. Read the opponent. Rewrite the game." |
| 1:43-1:49 | End card: repo URL, live demo URL, data note, synthetic-voice disclosure | none |

Measured speech onsets in the final file: 11.3, 19.5, 36.5, 44.1, 59.6, 69.3, 81.3, 92.3 s. Mean level -21.5 dB, sample peak -1.5 dBFS.

## How the picture was made

- Recorded from the live public demo, https://ahmedalsharqwi2-gif.github.io/draftdna/, in a real browser (headless Chrome, 1920x1080, 30 fps). Page order and dwell are driven by absolute targets, not fixed sleeps, so the recording lands on the narration windows.
- Dead air cut at 14.8-17.3, 41.6-45.5, 61.0-66.4 and 76.1-78.0 s of the raw take, keeping a short breath before each line.
- Public build only: the Oracle's Elixir slice and the labelled synthetic demo set. No GRID data and no GRID footage, because the GRID slice is local-only.
- Real interactions in the take: dataset health and dashboard, Team Radar on Cloud9, Draft Lab on OE-S-2023-03-30-C9-FLY (3 games recorded), Aatrox marked used and rejected with FEARLESS_LOCKED plus legal alternatives, undo, the EXPERIMENTAL win panel with the Elo-only ablation, the Evidence page on a real match, and the labelled dataset switch.
- Narration: synthetic voice (Charon), disclosed on the title card and the end card as well as in the entry text.

## Claims deliberately not made

- No GRID footage, no GRID statistics and no GRID series in any recorded material.
- No series format from data that does not carry one. Oracle's Elixir publishes no format, so the line says "three recorded games", and Fearless is named as the app's own assumption rather than a fact about how the series was played.
- No draft order claim: Oracle's Elixir publishes no per-event draft order, and the app assumes the standard competitive sequence and says so on screen.
- No win-probability or draft-impact claim: the panel is labelled EXPERIMENTAL and the narration says the Elo-only model scores the same.
- No JetBrains IDE footage and no claim of IDE usage in the video.

## Still to do

1. Owner review of this cut, then he uploads it as Public from his own account and the Devpost video line becomes that URL.
