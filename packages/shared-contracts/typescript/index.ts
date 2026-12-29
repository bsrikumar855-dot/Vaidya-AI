import type { JobState } from "./contracts";
import machine from "./job-state.json";

export type * from "./contracts";

const transitions = machine.transitions as Record<JobState, JobState[]>;

export const TERMINAL_JOB_STATES = machine.terminal as readonly JobState[];

export function canTransition(from: JobState, to: JobState): boolean {
  return transitions[from].includes(to);
}
