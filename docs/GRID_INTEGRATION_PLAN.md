# GRID data integration plan

Scope: how DraftDNA uses the official Cloud9 x GRID starter data
(github.com/cloud9esports/stl-hackathon-2026-grid-starter) within its license
(LICENSE.md in that repo; verified verbatim Dec 7, 2026).

## What the license allows and forbids (clause references)

- Grant (S2): access, download, store, decompress, copy, analyze, transform and
  create works based on the Data, during the Hackathon Period only, solely to
  build, test, demonstrate, submit and have judged the Project.
- S3(a): no redistribution of the Data "or any part or derivative of it" to any
  third party - includes committing to any public or shared repository, dataset
  hub, file-sharing service, package registry or website.
- S3(b): no commercial use. S3(c): no use after the Hackathon Period (judging
  ends Feb 3, 2027). S3(d): no ML model trained on it may be made available
  outside the Project or used after the Hackathon Period.
- S4(b): derived outputs (results, statistics, charts) may be shown to judges
  and organizers and in Hackathon demos/events; the submission may include only
  the small excerpts of the Data reasonably necessary to demonstrate the
  Project; projects should load the Data from the source repo, not bundle it.
- S4(c): AI tools allowed for project work, no redistribution, providers must
  not gain rights to publish/train on the Data.
- S9: license controls over the Official Rules on data questions unless the
  rules expressly say otherwise; other uses need prior written permission from
  Cloud9 via the Hackathon's official organizer channels.

## Design decisions (consequences)

1. LOCAL-ONLY DATA FLOW. The GRID repo is cloned outside this repository
   (STL_DATA_DIR). scripts/import_grid.py converts it into DraftDNA entity
   JSONs written to data/local/ which is git-ignored. Nothing from GRID -
   raw or derived - is ever committed, pushed, or deployed. The pre-commit
   guard scripts/check_no_grid_data.sh blocks known shapes; we never
   git add -A blindly when data files are around.
2. PUBLIC ARTIFACTS STAY GRID-FREE. The public GitHub repo, the GitHub Pages
   demo and the public winprob model (fitted on the synthetic demo set only)
   contain no GRID data or GRID-derived datasets. No public URL serves
   a GRID-derived bundle.
3. JUDGES SEE GRID OUTPUTS THE PERMITTED WAY. Superseded: the submitted
   public video is the synthetic-only cut and carries no GRID footage; the
   GRID-screen video plan described here was not used for this submission, and
   no organizer confirmation was obtained. What follows describes that unused
   plan. GRID-powered screens (real
   draft order, objective timelines, counter-strategy counts) would appear in
   the demo video and submission screenshots as derived statistics/charts (S4(b)).
   Raw data excerpts in the submission stay minimal and only what is
   reasonably necessary to demonstrate the Project (S4(b) second sentence).
   This question did not arise for the submitted video, which is the
   synthetic-only cut and shows no GRID-derived output.
4. NO PERSISTENT ML ON GRID. The public winprob model is fitted on the synthetic demo set only. Any
   GRID-derived features used during the hackathon are discarded/unused after
   the Hackathon Period (S3(c), S3(d), S6).
5. ENGINE UNCHANGED. GRID is a third labelled dataset through the existing
   JsonDirProvider path; analytics, tests and UI carry a DATA label
   ("GRID official hackathon data, local demo") wherever they show it.

## Status

- Converter done on the full local slice; the converted counts are in the judges' evidence sheet, not in this repository (licence: no derived dataset published).
- All 7 fingerprint axes compute on GRID without OE-style fallbacks.
- Remaining: gold-diff-at-10 enrichment. The local-only demo bundle and UI run
  for a GRID video were not used: the submitted public video is the
  synthetic-only cut with no GRID footage, so no public-video confirmation
  under S4(b) was needed or obtained.
