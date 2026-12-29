import Link from "next/link";
import { Header } from "@/components/shell/header";
import { EvidencePath } from "@/components/visualization/evidence-path";
import { getPlatform } from "@/lib/platform";

const RULES = [
  ["No evidence, no conclusion.", "When retrieval finds nothing, the answer is that nothing was found."],
  ["Disagreement stays visible.", "Conflicting sources are shown side by side, never averaged away."],
  ["A person decides.", "Findings stay marked as unreviewed until a reviewer approves them."],
] as const;

export default async function Home() {
  const platform = await getPlatform();
  return (
    <>
      <Header />
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-6xl px-4 outline-none md:px-10">
        <div className="grid gap-x-20 gap-y-12 py-12 md:py-20 lg:grid-cols-[minmax(0,1fr)_24rem]">
          <div>
            <h1 className="text-5xl leading-[1.04] font-semibold tracking-[-0.035em] md:text-[3.75rem]">
              Intelligence backed by evidence
            </h1>
            <p className="mt-6 max-w-xl text-lg text-muted">
              Vaidya AI is being built to read medical documents, images and literature, and to turn
              them into findings you can trace to their source. Every finding will have to pass the
              same path before a person reviews it.
            </p>
            <p className="mt-4 max-w-xl text-lg text-muted">
              The project is at its foundation stage. The application shell runs; no medical
              analysis exists yet.
            </p>
            <Link
              href="/dashboard"
              className="mt-8 inline-block rounded-md bg-primary px-5 py-2.5 font-medium text-on-primary hover:underline"
            >
              Open the workspace
            </Link>

            <dl className="mt-14 max-w-xl space-y-5">
              {RULES.map(([term, detail]) => (
                <div key={term}>
                  <dt className="font-semibold">{term}</dt>
                  <dd className="text-muted">{detail}</dd>
                </div>
              ))}
            </dl>
          </div>

          <section aria-labelledby="path">
            <h2 id="path" className="text-xl font-semibold tracking-tight">
              The path of a finding
            </h2>
            <p className="mt-1 mb-6 text-muted">
              {platform.reachable
                ? "Live from the platform. A hollow stage cannot run yet."
                : "The backend is unreachable, so stage status is unknown."}
            </p>
            <EvidencePath platform={platform} animate />
          </section>
        </div>
      </main>
    </>
  );
}
