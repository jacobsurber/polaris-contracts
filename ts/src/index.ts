// polaris-contracts (TS client) — mirrors the Python package: typed interfaces,
// the canonical schemas, and a runtime validate(). The JSON Schemas are the single
// source of truth; everything under ./generated/ is derived (pnpm run generate).
import { Ajv2020 } from 'ajv/dist/2020.js';
import _addFormats from 'ajv-formats';
import type { ErrorObject, ValidateFunction } from 'ajv';

import { SCHEMAS, SCHEMA_NAMES, type ContractName } from './generated/schemas.js';

export * from './generated/types.js';
export { SCHEMAS, SCHEMA_NAMES, type ContractName };

// ajv-formats ships its plugin only as a CJS default export; unwrap it for NodeNext.
const addFormats = ((_addFormats as any).default ?? _addFormats) as (ajv: Ajv2020) => Ajv2020;

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats(ajv);
const validators = Object.fromEntries(
  SCHEMA_NAMES.map((name) => [name, ajv.compile(SCHEMAS[name])]),
) as Record<ContractName, ValidateFunction>;

export class ContractValidationError extends Error {
  constructor(
    public readonly contract: ContractName,
    public readonly errors: ErrorObject[],
  ) {
    super(`artifact does not conform to contract '${contract}': ${ajv.errorsText(errors)}`);
    this.name = 'ContractValidationError';
  }
}

/** Validate an artifact against a named contract. Throws ContractValidationError on violation. */
export function validate(artifact: unknown, name: ContractName): void {
  const check = validators[name];
  if (!check) throw new Error(`unknown contract '${name}'; known: ${SCHEMA_NAMES.join(', ')}`);
  if (!check(artifact)) throw new ContractValidationError(name, check.errors ?? []);
}

/** Non-throwing variant: true if the artifact conforms. */
export function isValid(artifact: unknown, name: ContractName): boolean {
  return Boolean(validators[name]?.(artifact));
}
