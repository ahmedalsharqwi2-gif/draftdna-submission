# Demo video script (recorded from the live public demo)

Note (2026-12-11): the live demo now serves the SYNTHETIC dataset only - the Oracle's Elixir slice was removed from the repository and from the deployed demo (see DATA_LICENSES.md). This script and the published cut describe the build that still served that slice, which is what the video was recorded on. The film has not been re-cut.

Status: published. The cut is live at https://youtu.be/xkaHa1teKNM - public, 2:18, on the Proverb Court channel - and the video line in docs/DEVPOST_SUBMISSION.md points at it.

## The replacement cut is built and not yet uploaded

`draftdna-demo-synthetic-v6.mp4`: 137.729 s (2:17.7), 16,134,740 bytes, sha256
`adb0551812b9c8f392e97dbfeb03ecd787422ea9e5d46ae5fa39c2e39efa423b`. Recorded from the
synthetic-only build that the public demo serves, so it carries no Oracle's Elixir screen and no figure
measured on that data; the app's own banner on screen discloses that the backtest was run on that data
and that its figures are not published. Loudness measured on the file: -18.1 LUFS integrated, -1.5 dBTP
true peak.

It was cut after the look-ahead defect in the recommendation was found and fixed (docs/LEAKAGE_FIX.md),
so scenes 5 and 6 were re-shot against the fixed engine: the prep board, the champion list, and the
used-champion rejection all show the numbers the shipped engine produces now. Scene 6 still uses
Champion 108, matching its narration.

A two-second still sits at the end of scene 5, on the app's own history-window line, so the claim is
visible in the film rather than only in the docs: "History window: scored from the 32 recorded games
dated before 2026-10-13, the date of this series' first game. Games from this series onward are
excluded."

Scene boundaries measured on the file:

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

## The published cut (freeze-v2)

Final file: `draftdna-demo-freeze-v2.mp4`, 2:18.240 (138.240 s), 4,147 frames, 1920x1080, 30 fps, H.264 High crf 20 + AAC 192 kb/s, 48 kHz mono, 7,676,975 bytes, no music. Kept outside the repo. sha256 `18de82aabfc0c6f015fcb77a6af16ca73770de079c78de89d09697947f2b8c3b`. This is the working cut, and it is not the assembly that is published: checked on the published video, 1:35 and 1:40 show Draft Lab on the real slice with the honest-limits banner (scene 8 below), while this file shows the Dashboard on the real slice at 1:35 and the SYNTHETIC demo dashboard at 1:40. The timings below therefore describe the published cut, not this file.

Recorded against tag `freeze-demo-v2` (commit `35e89355b56cc63e3a4f1aecbefa11910fca76fa`), published as `assets/index-C8DnLnDs.js` from gh-pages `c89daf82666e195c422d3f183105eafee854088b`, at the demo URL of the working repository, https://ahmedalsharqwi2-gif.github.io/draftdna/ - that repository, not this submission repository, is where this cut was recorded.

Which build is authoritative: the cut was recorded against tag `freeze-demo-v2` (commit `35e89355b56cc63e3a4f1aecbefa11910fca76fa`, gh-pages `c89daf82666e195c422d3f183105eafee854088b`, serving `assets/index-C8DnLnDs.js`), and that is the build every frame of the video shows. The demo URL now serves tag `freeze-demo-v3` (commit `0bb2098754a8422a6615f5f631783487875db1dc`, gh-pages `42dccd1d219a66764e796cb33407088b1d26fa2d`, serving `assets/index-D8LRzAh8.js`). Between the two the app changed in one place: the Coaching Brief panel on Team Radar, below the fold, used to render nothing when the static demo had no precomputed briefing for a team, and now renders one sentence saying so. That sentence appears in no frame of the video and no other code changed between the two tags. The commit range also carries one documentation-only commit (`b6843c3`) that is not part of the build.

Audio continuity, measured on the final file rather than assumed: `ffmpeg silencedetect` at -40 dB with a 0.8 s threshold finds no silence anywhere in the 138.240 s, and the longest run of non-speech frames at -50 dB over the whole file is 0.82 s. The 93.9-111.83 s stretch that a reviewer flagged on an early cut is speech in this file (mean -33.1 dB RMS, normal gaps between words), and the last eight seconds carry narration at -18.4 dB RMS. There is no silent tail. Narration clip durations total 134.24 s inside a 138.24 s file, which is the 4 s of air at the head and tail.

## Structure

Eleven scenes, one per narration clip. Each scene's picture runs for its clip plus 0.4 s of air, so no clip is cut and each scene lands as its clip ends. Times are the boundaries measured on the final file.

| # | Time | Picture | Clip |
|---|------|---------|------|
| 1 | 0:00-0:09.1 | Title card: project name, one line on what it is, the synthetic-voice disclosure and the independence line | 8.68 s |
| 2 | 0:09.1-0:26.1 | Dashboard on the real Oracle's Elixir slice: the win-rate chart with Cloud9 first, the games behind each bar printed on it and the exclusion caption under it | 16.56 s |
| 3 | 0:26.1-0:40.0 | Team Radar on Cloud9: the 7-axis fingerprint, then the side split with the games behind it and the first-blood row saying when the slice has no recorded events | 13.56 s |
| 4 | 0:40.0-0:52.1 | Macro tendencies: objective share, first take and conversion, games and patches behind each row | 11.64 s |
| 5 | 0:52.1-1:13.1 | Draft Lab on the real slice: the precomputed-snapshot notice with the engine still starting, the engine taking over ("computed just now"), the restart on a different opponent, a champion marked used | 20.60 s |
| 6 | 1:13.1-1:23.8 | Pick check: the used champion comes back rejected and the alternatives are listed by champion name with their scores | 10.28 s |
| 7 | 1:23.8-1:33.7 | Pre-game win probability, labelled EXPERIMENTAL, with the Elo-only ablation and the trained-on-real-data clause in the panel note | 9.48 s |
| 8 | 1:33.7-1:47.7 | Draft Lab on the real slice with the honest-limits banner: Oracle's Elixir records each team's own order, not the interleaved one, so the standard sequence is assumed and the app says so on screen | 13.60 s |
| 9 | 1:47.7-2:01.1 | Evidence: match report, draft sequence in each team's recorded order, player stat lines, and objective and gold panels that say "no events recorded" where the source has none | 12.96 s |
| 10 | 2:01.1-2:12.4 | The same app on a phone, 390 x 844, three screens | 10.88 s |
| 11 | 2:12.4-2:18.2 | End card: repository URL, live demo URL, data note, synthetic-voice disclosure | 6.00 s |

## Narration

Eleven clips, rendered before the picture was cut, with the picture built to them: 8.68, 16.56, 13.56, 11.64, 20.60, 10.28, 9.48, 13.60, 12.96, 10.88 and 6.00 s. That is 134.24 s of speech plus 10 x 0.4 s of air = 138.24 s. No clip was re-rendered, re-worded, trimmed or stretched.

The voice is synthetic (text-to-speech), stated on the title card and the end card as well as in the entry text, and no voice name is given on screen.

What the clips say, in order: what the project is and that every number comes from recorded pro games; the real slice, the 20-game floor and the count behind each bar; indices rather than probabilities, and the sample behind the side split; objectives counted rather than estimated; the precomputed snapshot and the engine taking over behind it; the rejection and the alternatives by name; the forecast is experimental and an Elo-only model scores the same; the two labelled datasets and what switching changes; every claim drilling to the matches behind it, with the assumed draft order named; the phone layout measured on the live build; a close.

Measured on the final file: sample peak -1.4 dBFS, mean level (RMS) -17.4 dBFS. No silent gap over a second at a -40 dB threshold; four pauses of about 1.0-1.06 s sit at scene joins (39.1, 92.8, 106.9 and 131.5 s) and are the clips' own natural pauses plus the 0.4 s of air. The last picture frame ends at 138.233 s and the audio at 138.240 s, so the film ends on the last word.

## How the picture was made

- Captured from the live public demo, https://ahmedalsharqwi2-gif.github.io/draftdna-submission/, in a real browser (headless Chrome, 1920x1080, 4 frames per second per scene, encoded to 30 fps), one fresh page per scene so a remount cannot leave a stale frame.
- Captures run against the served static build with the precomputed real-data snapshot. The in-browser engine is shown warming and taking over inside the Draft Lab scene; it is never presented as instant.
- The title card, the phone slide and the end card are stills held for the length of their scene; the other eight scenes are captures of the running app.
- Scenes were built to the clip durations, not the other way round, and every scene had enough captured footage: none was stretched or slowed.
- Two picture defects were found and fixed before delivery: a stale capture had left a 3.5 s flash of the synthetic demo set inside scene 8 (the real page is identical across that scene, so the surrounding real frames were used), and the end-card source recording began on the Evidence page, which reappeared when the clip was looped, so the card was rebuilt from a clean still. The narration was not touched for either.
- Public build only: the Oracle's Elixir slice and the labelled synthetic demo set. No GRID data and no GRID footage, because the GRID slice is local-only.

## Claims deliberately not made

- No GRID footage, no GRID statistics and no GRID series in any recorded material.
- No series-format claim from data that does not carry one. Oracle's Elixir publishes no format, so the Fearless ruleset is named as the app's own assumption, on screen and in the narration.
- No draft-order claim: Oracle's Elixir publishes no per-event draft order, and the app assumes the standard competitive sequence and says so on screen.
- No win-probability or draft-impact claim: the panel is labelled EXPERIMENTAL and the narration says the Elo-only model scores the same.
- No JetBrains IDE footage and no claim of IDE usage in the video.

## Still to do

1. Owner review of this cut, then he uploads it as Public from his own account and the Devpost video line becomes that URL.
