# GRID hackathon data (local-only)

The official Cloud9 x GRID starter data (github.com/cloud9esports/stl-hackathon-2026-grid-starter)
is proprietary and licensed ONLY for building this hackathon project during the
hackathon period. Summary of the binding terms (read its LICENSE.md; it wins over this note):

- Never commit the data or any extract/cache/database derived from it - committing
  IS redistribution, even in a private repo. The pre-commit guard
  (scripts/check_no_grid_data.sh, installed into .git/hooks) blocks known shapes.
- Never upload or publish the data or derived datasets anywhere outside this machine:
  the public GitHub repo and the GitHub Pages demo stay Oracle's-Elixir/synthetic only.
- Judges and organizers may be shown derived outputs (screens, stats, charts), and
  small excerpts may be included in the submission to demonstrate the project.
- No commercial use. Models trained on GRID data must not be used after the hackathon
  or outside the project (our public winprob model is trained on Oracle's Elixir only).

Layout:
- The data repo is cloned OUTSIDE this repo (default ../stl-hackathon-2026-grid-starter,
  override with STL_DATA_DIR).
- Derived entity JSONs from scripts/import_grid.py go to data/local/grid_lol/ (git-ignored).
- Load them with the existing JsonDirProvider; engine, tests and UI are unchanged.
