# Demo video script (recording-ready)

Hard limits (official rules, cloud9.devpost.com/rules, checked 2026-12-02):

- Under 3:00. Judges are not required to watch beyond 3:00. Target 2:40-2:50.
- Public on YouTube; link goes on the submission form. Check the link while logged out.
- Shows the project functioning on the device it was built for (the web app, in a browser).
- No third-party trademarks (no Riot, Cloud9 or JetBrains logos, art or champion names) and no copyrighted music. **Decision: no music at all.**
- The video must match what the project really does ("must function as depicted in the video"). Every scene below is a built, tested feature at the recording commit. Recorded and assembled at commit 2f616c9 (v8); v9 (Dec 7 2026) re-captures the radar and evidence scenes with 1.35x/1.5x CSS zoom at commit a61235e for 720p readability after the room review scored 7.8/10 (item 8). v10 (Dec 7 2026, commit c5032a6) inserts one new scene after the synthetic dashboard: 23 s of REAL Oracle's Elixir Cloud9 2026 footage (dashboard + Cloud9 fingerprint with the on-screen no-data reasons) plus 14 s on the public audit_evidence/junie/ repo page with one factual Junie narration line; new end card names both labelled datasets. All v9 scenes, narration and timings unchanged; runtime 117.6 s; true peak -0.9 dBTP, integrated -19.1 LUFS. v11 (Dec 7 2026) moves the REAL footage to the front (first real frame at ~2 s): title, then 17.5 s of REAL Oracle's Elixir Cloud9 2026 footage recaptured at the deploy where all 7 planned fingerprint axes populate from real data (dataset fingerprint 510cfd56, after the TeamMatchStats work from Junie session 2), then 15.5 s on the public audit_evidence/junie2/ repo page with a new factual two-task Junie narration line, then the v9 synthetic scenes sped 1.25-1.4x, then the v10 end card; runtime 98.25 s; true peak -3.9 dBTP, integrated -19.0 LUFS. Scenes 4-6 (Evidence, Draft Lab, report) re-captured at 2f616c9 after the Draft Lab rounding fix; title, dashboard, radar, analyst and end-card captures are from the pre-fix build and are visually unaffected by that change (no Draft Lab scores on them).

Honesty rules for every frame:

- The SYNTHETIC badge stays visible in the header on every data screen.
- Fictional names only: Aurora Vale, Quillstone, Ironfen..., "Champion NN".
- Say "heuristic index", never "win probability" or "prediction".
- Say "rule-based analyst", never "AI-powered" or "LLM".
- Say the fingerprint has "7 of 10 planned axes". Do not claim the other 3 are shown disabled: the app only lists 2 unsupported metrics (position heatmaps, ward clears), which are not fingerprint axes.
- The JetBrains scene (7) is recorded only from Ahmed's real PyCharm session. If it does not exist by recording day, cut scene 7; the video is still compliant, because the requirement is to show the project functioning, and the JetBrains evidence then lives in the repository (.idea, write-up).

## Scenes

| # | Time | Visual (real software) | Narration (voiceover) |
|---|------|------------------------|------------------------|
| 1 | 0:00-0:12 | Original title card (no logos): scattered spreadsheet rows dissolving into the DraftDNA wordmark | "Pre-match prep for a draft series still lives in spreadsheets. DraftDNA replaces them." |
| 2 | 0:12-0:30 | Dashboard: quality gate PASS, 59 games / 24 series / 6 teams / 120 champions, SYNTHETIC badge | "DraftDNA loads a labelled match dataset and validates it before anything else. Quality gate: pass. This demo runs on synthetic, clearly-labelled data. Fifty-nine games, twenty-four series." |
| 3 | 0:30-1:00 | Team Radar for Aurora Vale: fingerprint radar, pick-style bars, macro table | "Team Radar turns recorded matches into an opponent profile: a tactical fingerprint on seven of ten planned axes, plus pick style and macro tendencies. All computed from the record, not predicted." |
| 4 | 1:00-1:20 | Click an evidence id; Evidence page for M0001: objective timeline, gold curve, draft sequence, player stats | "Every number carries its sample size and its source matches. One click drills into any match: objectives, the gold curve, the draft sequence, player stat lines." |
| 5 | 1:20-1:55 | Draft Lab: create a Fearless session, mark two champions used; "Try a pick" on a locked champion shows the rejection reason and legal alternatives; undo | "Draft Lab plans a Fearless series. Used champions lock for the rest of the series. Try a locked pick and the engine tells you why it is illegal, and what you can play instead. Recommendations are heuristic indices with caveats and evidence links, never a win probability." |
| 6 | 1:55-2:15 | Team Radar scrolled: Analyst (rule-based) panel, then the 12-section report opened from the live API, CSV link | "A rule-based analyst explains each tendency in plain language with citations. No language model, no black box. The full pre-match briefing exports as a printable report and CSV." |
| 7 | 2:15-2:35 | Ahmed's real PyCharm footage: Test Runner green (183), breakpoint in `unavailable_reason`, Code Inspection results | "Built and verified in PyCharm: one hundred eighty-three tests in the test runner, a live breakpoint in the draft engine, and code inspection across the project." (Only with real footage. Cut otherwise.) |
| 8 | 2:35-2:45 | End card: "DraftDNA. Read the opponent. Rewrite the game." + footer line | "DraftDNA. Read the opponent. Rewrite the game." End card text: "Independent hackathon project. Not affiliated with or endorsed by Cloud9, JetBrains or Riot Games." |

Optional if time allows (max +5 s, scene 4): "The same analysis also runs offline, inside the browser, with a precomputed fallback when the server is unreachable."

## Recording checklist

- [x] Record the app at the final commit; SHA at the top of this file and in the submission text (2f616c9, mixed captures as noted).
- [ ] 1080p, 16:9, full-screen browser, no personal tabs or bookmarks bar.
- [ ] SYNTHETIC badge visible in every data shot.
- [ ] No Riot/Cloud9/JetBrains marks; fictional names only.
- [ ] No music, or original/licensed music with written proof attached to the audit package.
- [ ] Voiceover: Ahmed's voice or a generated voice we have rights to; note which in the submission.
- [ ] Runtime under 3:00 (target 2:40-2:50).
- [ ] YouTube set to Public; open the link in a logged-out browser to confirm.
- [ ] Scene 7 uses only real footage from Ahmed's own PyCharm session; otherwise it is cut.
