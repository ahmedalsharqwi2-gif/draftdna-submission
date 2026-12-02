# @draftdna/contracts

TypeScript contracts for the DraftDNA API and data model, **generated** from the
frozen Pydantic schemas (`analytics/schemas.py`) and the API DTOs in
`apps/api/main.py`.

`src/index.ts` is a generated file. Do not edit it by hand.

## Regenerate

```sh
python3 packages/contracts/generate_ts.py   # or: npm run generate
```

Run this after any schema change, then commit the result. `schemas.py` and
`providers/base.py` are frozen: if a type mismatch shows up in a consumer, fix
the consumer, not the schemas.

## Typecheck

```sh
npm install
npm run typecheck
```

## Notes for consumers

- Enums are string union types (`Role = "top" | "jungle" | ...`).
- Numeric constraints from the Pydantic models (`ge`, `le`, ...) are documented
  in JSDoc only; TypeScript cannot enforce them. Validate at the boundary.
- Fields with a server-side default are marked optional (`?`). `Optional[...]`
  fields are `| null` - the API sends explicit nulls, never silent zeros.
- `DataSourceType` values from user data are labeled; bundled demo data is
  always `"synthetic"`.
