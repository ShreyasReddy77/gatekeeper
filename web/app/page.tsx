import Link from "next/link";

import Frame from "@/components/Frame";
import SetupChart from "@/components/SetupChart";
import { getResults } from "@/lib/data";
import { clicksPer100 } from "@/lib/format";
import { REVIEW_ALL, recommend } from "@/lib/recommend";

export default async function Home() {
  const rows = await getResults();
  const best = recommend(rows);
  const reviewAll = rows.find((row) => row.setup === REVIEW_ALL)!;
  // The hero: the setup most people would pick first, and what it actually caught.
  const money = rows.find((row) => row.setup === "review only money actions")!;
  const moneyMistakes = money.mistakes_stopped + money.mistakes_let_through;
  const tries = `${best.k} tries`;
  const facts = [
    ["Benchmark", "tau2-bench airline"],
    ["Airline", "fictional"],
    ["Tasks", String(best.tasks)],
    ["Tries each", String(best.k)],
    ["Setups", String(rows.length)],
  ];

  return (
    <div className="py-10 md:py-16">
      <Frame first className="grid md:grid-cols-12">
        <div className="border-b border-line p-6 md:col-span-8 md:border-r md:border-b-0 md:p-10">
          <p className="font-serif text-[clamp(4.5rem,12vw,9rem)] leading-[0.95] tracking-[-0.02em]">
            {money.mistakes_stopped} of {moneyMistakes}
          </p>
          <p className="mt-6 max-w-[52ch] text-xl leading-8">
            wrong actions stopped when a human reviews only the agent&rsquo;s money actions
            {money.mistakes_stopped === 0 && ": none of its mistakes involved money"}. Reviewing every write action
            stopped {reviewAll.mistakes_stopped} and let {reviewAll.mistakes_let_through} through, for{" "}
            {clicksPer100(reviewAll.human_load)} human clicks per 100 conversations.
          </p>
        </div>
        <div className="flex flex-col justify-between gap-10 p-6 md:col-span-4 md:p-10">
          <dl className="font-mono text-[12px] leading-5 uppercase">
            {facts.map(([term, value]) => (
              <div key={term} className="flex justify-between gap-4 border-b border-line py-2 first:pt-0">
                <dt className="tracking-[0.08em] text-ink-muted">{term}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <div className="flex flex-wrap items-center gap-6">
            <Link href="/replay" className="bg-vivid px-5 py-3 font-semibold text-bg">
              Watch a replay
            </Link>
            <Link href="/results" className="underline decoration-line underline-offset-4 hover:decoration-ink">
              See the results
            </Link>
          </div>
        </div>
      </Frame>
      <Frame className="p-6 md:p-10">
        <h2 className="font-serif text-[28px] leading-[34px] md:text-5xl md:leading-[52px]">
          Where the <em>human</em> should sit
        </h2>
        <p className="mt-3 max-w-[68ch] text-ink-muted">
          Four review setups, {best.tasks} tasks, {tries} each. Up and to the left is better: more tasks right on every
          try, fewer human clicks. The chart leaves out mistakes: <em>{best.setup}</em> is the setup with the fewest clicks that
          let none through.
        </p>
        <SetupChart rows={rows} recommended={best.setup} />
      </Frame>
    </div>
  );
}
