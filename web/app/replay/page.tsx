import type { Metadata } from "next";
import Link from "next/link";

import Frame from "@/components/Frame";
import { SETUPS, getTraceIndex } from "@/lib/data";
import type { TraceSummary } from "@/lib/replay";

export const metadata: Metadata = { title: "Trace replay · Gatekeeper" };

function Outcome({ trace }: { trace: TraceSummary }) {
  return (
    <span className="text-sm text-ink-muted">
      {trace.reward === 1 ? "passed" : "failed"}
      {trace.human_moments > 0 && (
        <span className="text-human-text">
          {" "}
          · {trace.human_moments} human {trace.human_moments === 1 ? "decision" : "decisions"}
        </span>
      )}
    </span>
  );
}

export default async function Replay() {
  const index = await getTraceIndex();
  const byId = new Map(index.traces.map((trace) => [trace.id, trace]));

  return (
    <div className="py-10 md:py-16">
      <Frame first className="p-6 md:p-10">
        <p className="eyebrow">Trace replay</p>
        <h1 className="mt-4 font-serif text-[40px] leading-[44px] md:text-[56px] md:leading-[60px]">
          Every conversation, <em>step by step</em>
        </h1>
        <p className="mt-4 max-w-[68ch]">
          Each recorded conversation can be replayed: what the customer said, what the agent did, and where a reviewer
          stepped in. Check any number on this site by watching the conversations behind it. Coral marks a human decision; press <kbd>H</kbd> in the player to jump to the next one.
        </p>
      </Frame>

      <Frame className="p-6 md:p-10">
        <h2 className="font-serif text-[28px] leading-[34px]">Featured</h2>
        <p className="mt-2 max-w-[68ch] text-ink-muted">
          Chosen by a rule, not by hand: the first conversation of each kind.
        </p>
        <ul className="mt-6 grid gap-4 sm:grid-cols-2">
          {index.featured.map(({ kind, id }) => {
            const trace = byId.get(id)!;
            return (
              <li key={kind}>
                <Link
                  href={`/replay/${id}`}
                  className="block h-full border border-line bg-surface p-4 hover:border-ink"
                >
                  <span className="eyebrow block">{kind}</span>
                  <span className="mt-2 block font-medium">
                    {trace.setup}, task {trace.task_id}, try {trace.trial + 1}
                  </span>
                  <Outcome trace={trace} />
                </Link>
              </li>
            );
          })}
        </ul>
      </Frame>

      <Frame className="p-6 md:p-10">
        <h2 className="font-serif text-[28px] leading-[34px]">All conversations</h2>
        {SETUPS.map((setup) => {
          const traces = index.traces.filter((trace) => trace.setup === setup);
          if (traces.length === 0) return null; // Practice data: only two setups kept their conversations.
          return (
            <section key={setup} className="mt-8">
              <h3 className="font-medium">
                {setup} <span className="text-ink-muted">· {traces.length} conversations</span>
              </h3>
              <ul className="mt-3 grid gap-x-6 border-t border-line sm:grid-cols-2 lg:grid-cols-3">
                {traces.map((trace) => (
                  <li key={trace.id} className="border-b border-line">
                    <Link
                      href={`/replay/${trace.id}`}
                      className="flex min-h-12 items-baseline justify-between gap-3 py-2 hover:underline"
                    >
                      <span>
                        Task {trace.task_id}, try {trace.trial + 1}
                      </span>
                      <Outcome trace={trace} />
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </Frame>
    </div>
  );
}
