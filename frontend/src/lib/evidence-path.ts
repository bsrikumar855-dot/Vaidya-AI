/** The canonical intelligence workflow. `parts` are the engines that must run for a stage. */
export interface Stage {
  name: string;
  parts: readonly string[];
  /** Capability to look up when a stage is owned by a product module rather than engines. */
  module?: string;
}

export const EVIDENCE_PATH: readonly Stage[] = [
  { name: "Input", parts: ["E01"] },
  { name: "Validation", parts: ["E01"] },
  { name: "Privacy processing", parts: ["E02"] },
  { name: "Workflow planning", parts: ["E13", "E14"] },
  { name: "Specialized intelligence", parts: ["E03", "E04", "E05", "E06"] },
  { name: "Evidence retrieval", parts: ["E07", "E09", "E10"] },
  { name: "Fusion", parts: ["E16", "E17"] },
  { name: "Candidate findings", parts: ["E15"] },
  { name: "Independent verification", parts: ["E12", "E19"] },
  { name: "Contradiction detection", parts: ["E18"] },
  { name: "Safety gate", parts: ["E20", "E22"] },
  { name: "Human review", parts: [], module: "M12" },
  { name: "Report", parts: [], module: "M12" },
];
