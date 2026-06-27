# polaris-contracts

The typed inter-layer interface for the Polaris stack — **Substrate → Research →
Discovery → Strategy**. This is the standalone, neutral home for the contracts
(owned by no single layer); each layer depends on it as a package.

ADR: `Decisions/2026-06-26-multi-repo-shared-contracts-package` (EPIC-60 / MPM-664).
Architecture: `Decisions/2026-06-26-layered-stack-contracts-agent-tier`.

## The model
JSON Schema is the **single source of truth** (`polaris_contracts/schemas/*.schema.json`).
Python consumers use this package directly; the TS client (for Polaris) is
**generated** from the same schemas — never hand-maintained. Deterministic
services emit contract artifacts (with content hashes); cold-path LLM agents
narrate/opine over a **fixed** artifact and may never change facts or rankings.

## Schemas
- **evidence_bundle** — Substrate→Research. One (security, day): scalar features +
  as-of catalysts/filings/insider/short/peers + base-rates. Carries
  `bundle_id` + `bundle_hash` = the auditable fixed-bundle boundary.
- **discovery_candidate** — Discovery output. One market-wide mover: deterministic
  move/signature + attributed `cause` + `rank` + `candidate_id`/`run_id`. Optional
  `narration` (agent prose, no re-rank).
- **research_answer** — Research agent output. Grounded narrative +
  `evidence_bundle_ref`/`evidence_bundle_hash` (must match the bundle narrated →
  proves no-invention) + `claim_confidence` + `faithfulness`.
- **strategy_candidate** — Strategy (stub). Long-only opinion over a discovery_candidate.

## Use it

**Python** (`polaris_contracts/`):
```python
from polaris_contracts import schema, validate, SCHEMA_NAMES
validate(my_evidence_bundle, "evidence_bundle")   # raises on violation
```
Install (editable, from a consumer's venv): `pip install -e /path/to/polaris-contracts`

**TypeScript** (`ts/`, `@jacob/polaris-contracts`) — generated from the same schemas:
```ts
import { validate, isValid, type EvidenceBundle } from '@jacob/polaris-contracts';
validate(bundle, 'evidence_bundle');   // throws ContractValidationError on violation
```
Build: `cd ts && pnpm install && pnpm run build`. `pnpm run generate` regenerates
`src/generated/{types,schemas}.ts` from `../polaris_contracts/schemas/*.schema.json`
(committed; never hand-edit). Consume from Polaris via a `file:`/git dependency.

## Verify
- Validate golden fixtures: `polaris-contracts-validate` (or `python -m polaris_contracts.validate`)
- Tests: `python -m pytest tests/ -q`

The **emit↔schema drift guard** (runs each producer's emit code live against these
schemas) lives WITH each emitter (e.g. the argus graph test suite), not here —
this package stays pure (schemas + jsonschema only).

## Generated clients
- **Python** — this package (hand-written thin wrapper over the schemas).
- **TypeScript** — `ts/` (`@jacob/polaris-contracts`); types + inlined schemas
  generated from `schemas/*.schema.json` via json-schema-to-typescript, runtime
  validation via ajv. Polaris consumes this (MPM-663).

## Queued schema follow-ups (Codex)
date-time timestamps · typed `base_rates` · stable `$id` URIs + semver.
