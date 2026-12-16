import Link from "next/link";

import SetupChart from "@/components/SetupChart";
import { getResults } from "@/lib/data";
import { pct } from "@/lib/format";
import { REVIEW_ALL, hero, recommend } from "@/lib/recommend";

export default async function Home() {
  const rows = await getResults();
  const best = recommend(rows);
  const headline = hero(rows);
  const reviewAll = rows.find((row) => row.setup === REVIEW_ALL)!;
  const tries = `${best.k} tries`;

  return (
    <>
      <section className="py-16 md:py-24">
        <p className="eyebrow">Fictional airline · real eval</p>
        <p className="mt-6 font-serif text-[clamp(4.5rem,12vw,9rem)] leading-[0.95]">{pct(headline.value)}</p>
        {headline.kind === "fewer clicks" ? (
          <p className="mt-4 max-w-[68ch] text-xl leading-8">
            fewer human clicks than reviewing every write action. With <em>{best.setup}</em>, the agent got{" "}
            {pct(best.pass_k)} of {best.tasks} tasks right on all {tries}; reviewing every write got{" "}
            {pct(reviewAll.pass_k)}.
          </p>
        ) : (
          <p className="mt-4 max-w-[68ch] text-xl leading-8">
            of {best.tasks} tasks right on all {tries} when a human reviews every write action. No setup with fewer
            human clicks came within its 95% interval.
          </p>
        )}
        <div className="mt-8 flex flex-wrap items-center gap-6">
          <Link href="/replay" className="rounded-full bg-ink px-5 py-3 font-medium text-bg">
            Watch a replay
          </Link>
          <Link href="/results" className="font-medium underline underline-offset-4">
            See the results
          </Link>
        </div>
      </section>
      <section className="border-t border-line py-16 md:py-24">
        <h2 className="font-serif text-[28px] leading-[34px] md:text-4xl md:leading-[42px]">
          Where the <em>human</em> should sit
        </h2>
        <p className="mt-2 max-w-[68ch] text-ink-muted">
          Four review setups, {best.tasks} tasks, {tries} each. Up and to the left is better: more tasks right on every
          try, fewer human clicks.
        </p>
        <SetupChart rows={rows} recommended={best.setup} />
      </section>
    </>
  );
}
