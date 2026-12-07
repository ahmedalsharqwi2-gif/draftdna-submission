# Data licenses
| Source | Status | Notes |
|---|---|---|
| Synthetic generator (analytics/providers/synthetic.py) | Bundled, MIT | Fictional teams, players, champions. Not real results. |
| Oracle's Elixir yearly match data 2014-2026 (oracleselixir.com) | Bundled slice, REAL (1,068 pro games involving Cloud9 across 13 seasons) | Free public download for analysts and fans under Riot's fan content policy; non-commercial use only; no endorsement by Oracle's Elixir, Riot Games or Cloud9 implied. Source and terms: https://oracleselixir.com/tools/downloads (read 2026-12-07). Imported unmodified; provenance and assumptions in DATA_PROVENANCE.md and data/real/c9_2014_2026/REAL_DATA_NOTICE.txt. |
| GRID official esports data | NOT USED yet | Hackathon Resources page lists "Official Esports Data GRID Hackathon Data Access" as optional. Access terms unverified. Raw GRID data must never be committed or redistributed. |
| Riot Games API | NOT USED | Riot policy requires the product to be registered and audited on the Developer Portal, to use supported services for ingestion, and to carry the non-endorsement notice. No scraping, no rate-limit bypass. |
| User-provided files | Supported by design (Phase 2) | User must hold rights. Originals preserved, never redistributed. |
Source pages read 2026-12-02: https://cloud9.devpost.com/resources , https://cloud9.devpost.com/rules , https://developer.riotgames.com/policies/general
Riot notice to display when relevant: "DraftDNA isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc."

Verification note: the Riot statements above come from the policy page fetched 2026-12-02 (https://developer.riotgames.com/policies/general). The 'one All Products Pack code and one AI Ultimate code per registrant' claim is quoted from https://cloud9.devpost.com/rules section on tools, 'while supplies last'.
