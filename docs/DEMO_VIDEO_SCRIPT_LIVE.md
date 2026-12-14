# Demo video

## The published cut (the video on the submission)

Status, 2026-12-14: the submission video is https://www.youtube.com/watch?v=iJemeAgalWQ - public on YouTube, on the
Proverb Court channel, 2:16.9 (136.96 s measured), 1440x900, no audio, English on-screen text. Its opening card
carries the disclosure line "Edited from three live takes of the same deployed build", and a "What changed in this
build" card explains the added opponent-tendencies panel and the removed win-probability panel. It is the video line
in docs/DEVPOST_SUBMISSION.md and the URL the Devpost form holds. It was recorded from the synthetic-only build that
the public demo serves, so it carries no Oracle's Elixir screen and no figure measured on that data.

**The scene map below describes the earlier cut**, https://youtu.be/4y2skmVZYpY (2:17.7, recorded 2026-12-12), which
predates the per-series tendencies selector and the GRID licence banner. That cut is still public on the same channel
and is not the submission video. A re-recording against the current build is planned and not yet done.

File: `draftdna-demo-synthetic-v6.mp4`, 137.729 s (2:17.7), 16,134,740 bytes, sha256
`adb0551812b9c8f392e97dbfeb03ecd787422ea9e5d46ae5fa39c2e39efa423b`. Loudness on the file: -18.1 LUFS integrated,
-1.5 dBTP true peak. No music. The narration is synthetic (text-to-speech), disclosed on the title card and on the
end card as well as in the entry text.

It was cut after the look-ahead defect in the recommendation was found and fixed (docs/LEAKAGE_FIX.md), so scenes 5
and 6 were re-shot against the fixed engine: the prep board, the champion list, and the used-champion rejection all
show the numbers the shipped engine produces now. Scene 6 still uses Champion 108, matching its narration.

A two-second still sits at the end of scene 5, on the app's own history-window line, so the claim is visible in the
film rather than only in the docs: "History window: scored from the 32 recorded games dated before 2026-10-13, the
date of this series' first game. Games from this series onward are excluded."

There is no second, un-uploaded cut. This file is the published one.

### Scene boundaries measured on the file

| # | Time | What is on screen |
|---|------|-------------------|
| 1 | 0:00.0-0:09.1 | Title card, synthetic-voice and synthetic-data disclosure |
| 2 | 0:09.1-0:25.4 | Dashboard on the synthetic set, win-rate chart with the games behind each bar |
| 3 | 0:25.4-0:39.4 | Team Radar indices and the side split |
| 4 | 0:39.4-0:51.4 | Macro tendencies with counts and denominators |
| 5 | 0:51.4-1:10.7 | Draft Lab: prep board, then the champion list with the history-window line, then the 2 s still on that line |
| 6 | 1:10.7-1:21.4 | Champion 108 marked used, pick rejected (FEARLESS_LOCKED), legal alternatives with scores |
| 7 | 1:21.4-1:34.8 | Pre-game win probability, EXPERIMENTAL, with the Elo ablation |
| 8 | 1:34.8-1:48.2 | One dataset, labelled synthetic |
| 9 | 1:48.2-2:00.1 | Evidence drill-down to the matches behind a claim |
| 10 | 2:00.1-2:11.4 | The same app on a phone at 390 x 844 |
| 11 | 2:11.4-2:17.7 | End card: submission repository and demo URLs |

### What is on screen, checked on the published file

Checked frame by frame on 2026-12-12: one frame every three seconds across the whole file, plus full-resolution
frames at 0:09, 1:30, 1:35, 1:40 and 2:16.

- Every screen carries the app's own banner: "DEMO DATA: SYNTHETIC - fictional teams, fictional players, champions
  named 'Champion NN'. No third-party ... Oracle's Elixir pro data, which you download yourself and import with one
  command (docs/BACKTEST.md)."
- The win-probability panel is badged `SYNTHETIC - WINPROB_SYN-1` and names the fictional sides Aurora Vale and
  Quillstone (48.0% / 52.0%). Its note prints the holdout result next to the number: 38.9% accuracy against a 61.1%
  blue-side baseline, Brier 0.2572, log loss 0.6990, and the Elo-only ablation at +0.0pp.
- Team win rates print their denominator on each bar (Tidebreak 58% - 26 games, Ironfen 57% - 28 games).
- The end card reads "Data shown: a synthetic demo set (fictional teams and champions). No third-party match data is
  bundled or served." and "Narration is synthetic (Google Gemini TTS voice)".
- No frame shows Oracle's Elixir data, a real team name, or any figure measured on Oracle's Elixir data.

### How the picture was made

Screen captures of the running app on the synthetic demo set, recorded on 2026-12-12 from the shipped build, with the
title card, the phone slide and the end card as held stills. The Oracle's Elixir slice and GRID appear in no frame,
because neither is bundled or served.

## The earlier cut (still public, not the submission video)

https://youtu.be/xkaHa1teKNM - 2:18, public on the same channel. It was recorded before the Oracle's Elixir slice was
removed from the repository and from the deployed demo (2026-12-11), on a deployment that still served that slice, so
it shows real-team screens the current demo no longer serves. It is not the video on the submission form, and nothing
in the submitted text is measured from it. It is kept public rather than deleted, and it is disclosed in the
submission text and in DATA_LICENSES.md.

Its picture was captured from the demo deployment that still served the real slice, in a real browser (headless
Chrome, 1920x1080, 4 frames per second per scene, encoded to 30 fps), one fresh page per scene so a remount could not
leave a stale frame; the title card, the phone slide and the end card were held stills. Two picture defects were
found and fixed before that delivery: a stale capture had left a 3.5 s flash of the synthetic demo set inside scene 8,
and the end-card source recording began on the Evidence page and reappeared when the clip was looped, so the card was
rebuilt from a clean still. Its narration was not touched for either.

### Scene map of the earlier cut

| # | Time | Picture |
|---|------|---------|
| 1 | 0:00-0:09.1 | Title card: project name, one line on what it is, the synthetic-voice disclosure and the independence line |
| 2 | 0:09.1-0:26.1 | Dashboard on the real Oracle's Elixir slice: the win-rate chart with Cloud9 first, the games behind each bar printed on it and the exclusion caption under it |
| 3 | 0:26.1-0:40.0 | Team Radar on Cloud9: the 7-axis fingerprint, then the side split with the games behind it and the first-blood row saying when the slice has no recorded events |
| 4 | 0:40.0-0:52.1 | Macro tendencies: objective share, first take and conversion, games and patches behind each row |
| 5 | 0:52.1-1:13.1 | Draft Lab on the real slice: the precomputed-snapshot notice with the engine still starting, the engine taking over ("computed just now"), the restart on a different opponent, a champion marked used |
| 6 | 1:13.1-1:23.8 | Pick check: the used champion comes back rejected and the alternatives are listed by champion name with their scores |
| 7 | 1:23.8-1:33.7 | Pre-game win probability, labelled EXPERIMENTAL, with the Elo-only ablation and the trained-on-real-data clause in the panel note |
| 8 | 1:33.7-1:47.7 | Draft Lab on the real slice with the honest-limits banner: Oracle's Elixir records each team's own order, not the interleaved one, so the standard sequence is assumed and the app says so on screen |
| 9 | 1:47.7-2:01.1 | Evidence: match report, draft sequence in each team's recorded order, player stat lines, and objective and gold panels that say "no events recorded" where the source has none |
| 10 | 2:01.1-2:12.4 | The same app on a phone, 390 x 844, three screens |
| 11 | 2:12.4-2:18.2 | End card: repository URL, live demo URL, data note, synthetic-voice disclosure |

## Claims deliberately not made, in either cut

- No GRID footage, no GRID statistics and no GRID series in any recorded material.
- No series-format claim from data that does not carry one. Oracle's Elixir publishes no format, so the Fearless
  ruleset is named as the app's own assumption, on screen and in the narration.
- No draft-order claim: Oracle's Elixir publishes no per-event draft order, and the app assumes the standard
  competitive sequence and says so on screen.
- No win-probability or draft-impact claim: the panel is labelled EXPERIMENTAL and the narration says the Elo-only
  model scores the same.
- No JetBrains IDE footage and no claim of IDE usage in the video.

## Still to do

Nothing on the video side: the cut is published, the form's video field points at it, and the scene map above was
re-checked against the published file.
