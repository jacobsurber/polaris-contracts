# Polaris Lens Protocol — integration guide for consumers (Argus first)

**Audience:** anyone wiring Argus (or Cabal/Nightwatch) to consume Polaris discovery.
**Status:** contracts shipped & stable (`lens_request`, `lens_descriptor`, `discovery_candidate`). HTTP serving surface is **planned** (see [Transport](#transport)); the contract is final and you can build against it now.
**Governing ADR:** `Decisions/2026-06-28-lens-request-protocol-discovery-not-edge` · refines `2026-06-28-polaris-lens-library-argus-owns-strategy`.

---

## 1. The one thing to internalize: discovery ≠ edge

Polaris is a **discovery engine**, not an edge engine. A Polaris *lens* surfaces **salience** — "this name is unusual / information-rich right now, on this axis" — ranked by **surprise-vs-baseline**, **target-free**. It is **never told what to find**, and it makes **no claim that trading it makes money**.

Whether a lens (or a combination of lenses) has **edge** is **your** question, Argus. You answer it in your own strategy/backtest layer. Polaris will not, and *cannot*, tell you a lens is profitable:

> **Hard rule, machine-enforced:** a `lens_descriptor.graded_by` can only contain salience/faithfulness metrics. The enum has **no** `sharpe`/`return`/`pnl` member. A descriptor that tries to claim a return grade fails contract validation at registration. So if you're looking to Polaris for "is this the edge," you're on the wrong side of the seam.

Practical consequence for Argus: treat every lens as a **candidate generator + characterizer**, never as a signal. Pull candidates, then run *your* edge validation. A lens that doesn't beat a baseline in your tests is a *finding about that lens*, not a Polaris defect.

## 2. Ownership boundary

| Concern | Owner |
|---|---|
| PIT survivorship-free universe / eligibility | **Polaris** |
| Selection lenses — `select(as_of, params) → ranked candidates` | **Polaris** |
| Characterization — attributed cause, risk class, precedent/hazard | **Polaris** |
| Leakage-safety + honest salience calibration of every lens | **Polaris** |
| Which lens(es) to use; thresholds; combination/weighting | **Argus** |
| Sizing, entries/exits, the trade decision | **Argus** |
| "Does trading lens L make money" — edge validation | **Argus** |

You order from the menu (and can commission new dishes). Polaris does not cook the strategy.

## 3. The three contracts

All schemas are canonical JSON Schema in `polaris_contracts/schemas/*.schema.json`; clients are generated for Python (`polaris_contracts`) and TS (`@jacob/polaris-contracts`).

- **`lens_request`** — *you → Polaris*. Either `invoke` an existing lens, or `propose` a new one to be built.
- **`lens_descriptor`** — *Polaris → you*. One entry on the menu: what a lens surfaces, its params schema, PIT/survivorship flags, and its `graded_by` salience metrics.
- **`discovery_candidate`** — *Polaris → you*. One ranked, characterized name returned by `invoke`. (Pre-existing contract; lens output validates against it.)

## 4. How you consume it

### a. Read the menu
`GET` the lens registry → `lens_descriptor[]`. This tells you every lens you can order and its params. Browse `salience_axis` to understand what each surfaces; `params_schema` for what you may tune; `status` (`registered` = live, `proposed` = requested-not-built).

### b. Invoke a lens
Send a `lens_request{kind:"invoke"}`; get back `discovery_candidate[]`, ranked by salience (deterministic, PIT, on the survivorship-free universe).

```json
{
  "request_id": "argus-2026-06-26-rvol-smallcap-001",
  "requested_by": "argus",
  "kind": "invoke",
  "as_of": "2026-06-23",
  "lens_id": "relative_strength",
  "params": { "baseline_sessions": 20 },
  "universe": { "scope": "rh_tradeable", "max_results": 50 }
}
```

`invoke` rules (enforced by contract + the registry): `lens_id` + `as_of` are required for `kind:"invoke"`. `universe.scope` is an **eligibility filter, not a target** (`"all"`, `"small_cap"`, `"rh_tradeable"`…). `max_results` truncates **after** the deterministic rank.

A returned `discovery_candidate` (shape — fields beyond ticker carry the salience):

```json
{
  "candidate_id": "FCUV|2026-06-23|relative_strength",
  "run_id": "lens|relative_strength|2026-06-23|1.0.0",
  "ticker": "FCUV",
  "day": "2026-06-23",
  "move": { "intraday": 0.0, "overnight": null },
  "signature": { "lens_score": 24.56, "abs_rs": 0.886, "rs_z": 24.56, "dollar_vol": 375914619.1 },
  "attribution": { "cause": "volume spike", "explained": false, "channels": {}, "headline": null },
  "rank": 1,
  "classification": null,
  "risk_note": null,
  "candidate_hash": "…"
}
```

Read it as: **`signature.lens_score` is the salience** (higher = more unusual on this lens's axis), `rank` is the deterministic position, the lens-specific raw stats (`abs_rs`, `rs_z`, …) ride alongside, and `attribution`/`classification`/`risk_note` are *characterization* (what/why-context), **not** a buy/sell call. Note `move.intraday` is `0.0` for pure salience lenses by design — a lens does not rank by realized move.

### c. Propose a new lens
If the salience axis you want isn't on the menu, **commission it** with `kind:"propose"`. You describe the axis + the strategy hypothesis driving the ask (recorded for context — it does **not** make the lens an edge claim). Polaris owns whether/how to build it (PIT, leakage-safe, salience-graded); it lands as a `lens_descriptor` with `status:"proposed"` → `"registered"`.

```json
{
  "request_id": "argus-2026-06-28-propose-gamma-pin-001",
  "requested_by": "argus",
  "kind": "propose",
  "proposed_lens": {
    "name": "gamma_pin_proximity",
    "salience_axis": "distance from the nearest high-OI strike vs the strike's gamma weight",
    "inputs": ["options open interest by strike", "spot price", "minute bars"],
    "salience_definition": "surprise = how tightly price is pinned vs the name's own trailing pin-distance distribution",
    "rationale": "Argus wants to test gamma-pin mean-reversion into expiry; needs the salience lens first.",
    "priority": 2
  }
}
```

`propose` requires `proposed_lens`. Keep `salience_axis` **target-free** (a surprise measure), not "find me X that goes up."

## 5. Validate in code

Don't hand-roll shapes — import the package and validate.

**Python** (`pip/uv install -e ~/Dev/polaris-contracts`):
```python
from polaris_contracts import validate
validate(my_request, "lens_request")        # raises jsonschema.ValidationError on mismatch
for c in candidates:
    validate(c, "discovery_candidate")
```

**TypeScript** (`@jacob/polaris-contracts`):
```ts
import { SCHEMAS, validate } from "@jacob/polaris-contracts";
validate(myRequest, "lens_request");
```

## 6. The grading contract (what `graded_by` means for you)

`graded_by` is how Polaris measures the *lens itself* — and it's the discovery≠edge guarantee in machine-readable form. Allowed members only:

`coverage` · `calibration` · `orthogonality` · `faithfulness` · `base_rate_precision_at_k` · `novelty` · `stability` · `leakage_safety`

None of these is a return metric, and none ever will be. **What this means for Argus:** a lens advertising `base_rate_precision_at_k` is telling you "names I rank high hit a base-rate-defined salient outcome more often than chance" — *not* "they make money." Your edge validation is the missing, Argus-owned step. Also check `pit_safe`/`survivorship_free`/`leakage_audited` before trusting a lens in a backtest.

## 7. Current menu

9 lenses live (`status: registered`), all `pit_safe`. (Generate fresh: `polaris-research/discovery_dashboard.py`, or read the registry via `lenses.list_descriptors()`.)

| lens_id | surfaces (salience axis) | graded_by |
|---|---|---|
| `inplay_salience` | as-of intraday range — the validated in-play seed | base_rate_precision_at_k, stability, coverage |
| `range_salience` | intraday range vs the day's cross-section | base_rate_precision_at_k, stability, coverage |
| `eligibility_salience` | dollar-volume vs the day's eligible cross-section | coverage, stability |
| `relative_strength` | \|open→close vs SPY\| vs the name's own trailing \|rs\| baseline | base_rate_precision_at_k, stability, coverage, orthogonality |
| `capital_pressure` | capital-structure stress (financing+short+reverse-split) vs the day's cross-section | base_rate_precision_at_k, novelty, orthogonality, coverage |
| `capital_stress` | capital-structure stress vs the name's own peer pond | base_rate_precision_at_k, orthogonality, novelty, coverage, stability |
| `short_pressure` | daily short_ratio vs the name's OWN trailing baseline | base_rate_precision_at_k, novelty, orthogonality, stability, coverage |
| `graph_anomaly` | insider-filing cluster density vs the name's quiet baseline | novelty, orthogonality, base_rate_precision_at_k, coverage |
| `attribution_salience` | attributed-channel character + rvol surprise vs the day's cross-section | faithfulness, coverage, calibration |

**Data-coverage note:** the live lenses (`inplay`, `range`, `eligibility`, `relative_strength`) read Polygon as-of the date. The panel-backed lenses (`capital_*`, `short_pressure`, `graph_anomaly`, `attribution_salience`) are bounded by precomputed parquet windows — an `invoke` for a date past coverage returns `[]` until those panels are backfilled. Don't read empty as "nothing salient."

## 8. Transport {#transport}

- **Today:** the lens layer is a Python library in `~/Dev/polaris-research` (`lenses/`): `list_descriptors()`, `invoke(request)`, `register(...)`. There is **no HTTP server up yet** for it.
- **Planned (deferred):** a thin lens-serving surface so you reach it the way Argus already reaches Polaris (`http://127.0.0.1:7822`). Target endpoints — **not yet live**:
  - `GET  /lenses` → `lens_descriptor[]` (the menu)
  - `POST /lenses/invoke` ← `lens_request{kind:invoke}` → `discovery_candidate[]`
  - `POST /lenses/propose` ← `lens_request{kind:propose}` → `lens_descriptor` (`status:proposed`)
- **Build now regardless:** the contract is final. Code Argus against `lens_request`/`discovery_candidate`/`lens_descriptor` (import the package for types + validation); swap in the HTTP client when the serving surface lands. Argus does **not** import `polaris-research` internals — it speaks the contract.

## 9. Where things live

| | |
|---|---|
| Canonical schemas | `~/Dev/polaris-contracts/polaris_contracts/schemas/*.schema.json` |
| Python client | `polaris_contracts` (`schema`, `validate`, `SCHEMA_NAMES`) |
| TS client | `@jacob/polaris-contracts` (`ts/`; regen: `cd ts && pnpm run generate`) |
| Golden fixtures | `~/Dev/polaris-contracts/fixtures/` (incl. `lens_request.*`, `lens_descriptor.*`) |
| Lens implementations | `~/Dev/polaris-research/lenses/` |
| Discovery dashboard (human view) | `~/Dev/polaris-research/discovery_dashboard.py` |

Tracking: EPIC-63 (lens library + protocol). Open consumer work: MPM-698 (Argus client) · the lens serving surface (deferred).
