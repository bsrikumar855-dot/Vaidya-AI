import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import Ajv2020 from "ajv/dist/2020";
import addFormats from "ajv-formats";
import { describe, expect, it } from "vitest";
import bundle from "../typescript/bundle.json";
import { canTransition, TERMINAL_JOB_STATES, type JobStatus } from "../typescript";

const examples = join(__dirname, "../examples");
const read = (path: string) => JSON.parse(readFileSync(join(examples, path), "utf8"));
const kebab = (name: string) => name.replace(/(?<!^)(?=[A-Z])/g, "-").toLowerCase();

const ajv = new Ajv2020({ strict: false, allErrors: true });
addFormats(ajv);
ajv.addSchema({ ...bundle, $id: "bundle" });
const validate = (contract: string, payload: unknown) =>
  ajv.getSchema(`bundle#/$defs/${contract}`)!(payload);

describe("shared contracts in TypeScript", () => {
  it("has one example per contract", () => {
    expect(readdirSync(join(examples, "valid")).sort()).toEqual(
      bundle["x-contracts"].map((c) => `${kebab(c)}.json`).sort(),
    );
  });

  it.each(bundle["x-contracts"])("accepts the shared %s example", (contract) => {
    expect(validate(contract, read(`valid/${kebab(contract)}.json`))).toBe(true);
  });

  it.each(read("invalid/cases.json") as { contract: string; reason: string; override: object }[])(
    "rejects $contract: $reason",
    ({ contract, override }) => {
      const payload = { ...read(`valid/${kebab(contract)}.json`), ...override };
      expect(validate(contract, payload)).toBe(false);
    },
  );

  it("exposes the canonical job state machine", () => {
    const state: JobStatus["state"] = "PROCESSING";
    expect(canTransition(state, "COMPLETED")).toBe(false);
    expect(canTransition("AWAITING_REVIEW", "COMPLETED")).toBe(true);
    expect(TERMINAL_JOB_STATES).toContain("ABSTAINED");
  });
});
