import { getPlatform } from "@/lib/platform";

const KINDS = [
  { kind: "module", label: "Product modules" },
  { kind: "engine", label: "Intelligence engines" },
  { kind: "agent", label: "Runtime agents" },
  { kind: "model", label: "Medical models" },
] as const;

/** Counted from the backend's capability report at request time. */
export async function CapabilityOverview() {
  const platform = await getPlatform();
  if (!platform.reachable) return null;
  const { capabilities } = platform.capabilities;
  return (
    <table className="mt-10 w-full max-w-xl text-left">
      <caption className="pb-3 text-left text-xl font-semibold tracking-tight">
        Available capabilities
      </caption>
      <thead className="border-b border-line text-sm text-muted">
        <tr>
          <th className="py-2 font-normal">Kind</th>
          <th className="py-2 text-right font-normal">Available</th>
          <th className="py-2 text-right font-normal">Registered</th>
        </tr>
      </thead>
      <tbody className="tabular-nums">
        {KINDS.map(({ kind, label }) => {
          const all = capabilities.filter((c) => c.kind === kind);
          return (
            <tr key={kind} className="border-b border-line">
              <th className="py-2 font-medium">{label}</th>
              <td className="py-2 text-right">{all.filter((c) => c.available).length}</td>
              <td className="py-2 text-right text-muted">{all.length}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
