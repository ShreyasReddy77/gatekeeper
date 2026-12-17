import Link from "next/link";

import Frame from "@/components/Frame";
import SetupChart from "@/components/SetupChart";
import { getResults } from "@/lib/data";
import { MONEY_ONLY, NO_MONEY_MISTAKES, REVIEW_ALL, recommend, row } from "@/lib/recommend";

export default async function Home() {
  const rows = await getResults();
  const best = recommend(rows);
  const reviewAll = row(rows, REVIEW_ALL);
  // The hero: reviewing only money actions looks like the safe middle ground, so show what it actually caught.
  const moneyOnly = row(rows, MONEY_ONLY);
  const moneyMistakes = moneyOnly.mistakes_stopped + moneyOnly.mistakes_let_through;
  const clicks = Math.round(reviewAll.human_load);
  const tries = `${best.k} tries`;
  const facts = [
    ["Benchmark", "tau2-bench airline"],
    ["Airline", "fictional"],
    ["Tasks", String(best.tasks)],
    ["Tries each", String(best.k)],
    ["Setups", String(rows.length)],
  ];

  return (
    <div className="py-6 md:py-16">
      <Frame first className="p-6 md:p-10">
        <p className="eyebrow">Airline support agent · real&nbsp;benchmark · fictional&nbsp;airline</p>
        <h1 className="mt-4 max-w-[32ch] font-serif text-balance text-[28px] leading-[32px] md:text-[48px] md:leading-[52px]">
          An AI support agent can cancel bookings and send refunds. Which of its actions should a <em>human</em> approve
          first?
        </h1>
        <p className="mt-4 max-w-[68ch] md:mt-6 md:text-lg md:leading-7">
          Approve everything and someone clicks all day. Approve nothing and the agent&rsquo;s mistakes reach customers.
          I built an airline support agent and ran it under {rows.length} review setups on a public benchmark, to
          measure the trade-off instead of guessing.
        </p>
      </Frame>
      <Frame className="grid md:grid-cols-12">
        <div className="border-b border-line p-6 md:col-span-8 md:border-r md:border-b-0 md:p-10">
          <p className="eyebrow mb-3">Mistakes stopped by reviewing only money actions</p>
          <p className="font-serif text-[clamp(4.5rem,12vw,9rem)] leading-[0.95] tracking-[-0.02em]">
            {moneyOnly.mistakes_stopped} of {moneyMistakes}
          </p>
          <p className="mt-6 max-w-[52ch] text-xl leading-8">
            Money actions look like the obvious place to put a human
            {moneyOnly.mistakes_stopped === 0 && `, but ${NO_MONEY_MISTAKES}`}.
          </p>
          {/* shortcut: worded for the final run's pick (review every write action); rewrite if recommend() changes */}
          <p className="mt-4 max-w-[52ch] text-xl leading-8">
            <span className="font-semibold">What I&rsquo;d deploy:</span> a human approves every action that changes a
            booking. It stopped all {reviewAll.mistakes_stopped} mistakes in its run, for about {clicks} click
            {clicks === 1 ? "" : "s"} per conversation.
          </p>
          <p className="mt-4 max-w-[60ch] text-sm text-ink-muted">
            Each setup is its own run, so the agent made a different number of mistakes in each. The reviewer is
            simulated and never errs.
          </p>
        </div>
        <div className="flex flex-col justify-between gap-10 p-6 md:col-span-4 md:p-10">
          <div>
            <h2 className="eyebrow mb-3 text-ink">How it was tested</h2>
            <dl className="font-mono text-[12px] leading-5 uppercase">
              {facts.map(([term, value]) => (
                <div key={term} className="flex justify-between gap-4 border-b border-line py-2 first:pt-0">
                  <dt className="tracking-[0.08em] text-ink-muted">{term}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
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
          try, fewer human clicks. The chart leaves out mistakes: <em>{best.setup}</em> is recommended as the fewest clicks among
          setups that let no mistake through and score within the 95% interval of reviewing every write action.
        </p>
        <SetupChart rows={rows} recommended={best.setup} />
      </Frame>
    </div>
  );
}
