import type { Metadata } from "next";

import PrintButton from "@/components/PrintButton";
import Frame from "@/components/Frame";
import { getResults, type ReviewSetup } from "@/lib/data";
import { clicksPer100, pct } from "@/lib/format";
import { recommend, recommendBeforeResults } from "@/lib/recommend";

export const metadata: Metadata = { title: "Deployment report · Gatekeeper" };

// What each setup sends to a reviewer (gatekeeper.agent: WRITE_TOOLS from tau2's own marking, MONEY_TOOLS by G17).
const REVIEWS: Record<ReviewSetup, string> = {
  "no human": "Nothing. Every action that passes the policy check runs.",
  "review only money actions": "Refunds and compensation: cancel_reservation and send_certificate.",
  "review every write action":
    "All 6 actions that change a booking: book, cancel, change flights, bags or passengers, and send a certificate.",
  "AI reviewer":
    "A second model (Gemini 3.5 Flash-Lite, with the policy) reviews every write. It approves, denies or, when " +
    "unsure, escalates to the human; only escalations cost a click.",
};

const H2 = "mt-8 first:mt-0 font-serif text-[28px] leading-[34px] print:mt-3 print:text-lg print:leading-normal";

export default async function Report() {
  const rows = await getResults();
  const best = recommend(rows);
  const first = recommendBeforeResults(rows);
  const money = rows.find((row) => row.setup === "review only money actions")!;
  const { tasks, k } = best;

  return (
    <article className="py-10 md:py-16 print:py-0">
      <Frame first className="p-6 md:p-10 print:p-0">
        <p className="eyebrow">Deployment report</p>
        <h1 className="mt-4 font-serif text-[40px] leading-[44px] md:text-[56px] md:leading-[60px] print:mt-1 print:text-3xl print:leading-tight">
          Where the <em>human</em> should sit
        </h1>
      </Frame>

      <Frame className="p-6 md:p-10 print:p-0">
        <div className="max-w-[68ch] print:max-w-none">
          <h2 className={H2}>Recommendation</h2>
          <p className="mt-2">
            Use <span className="font-semibold">{best.setup}</span>. It stopped {best.mistakes_stopped} wrong actions
            and let {best.mistakes_let_through} through, for {clicksPer100(best.human_load)} human clicks per 100
            conversations, and got {pct(best.pass_k)} of {tasks} tasks right on all {k} tries. Reviewing only money
            actions stopped {money.mistakes_stopped} and let {money.mistakes_let_through} through
            {money.mistakes_stopped === 0 && ": none of the agent’s mistakes involved money"}.
          </p>
          <p className="mt-2 text-sm text-ink-muted">
            The rule: among setups that let no mistake through and whose score is not below the 95% interval&rsquo;s
            lower bound for reviewing every write, the one with the fewest human clicks.
            {first !== best &&
              ` The rule fixed before the results had no mistakes condition and picked ${first.setup}, which let ` +
                `${first.mistakes_let_through} wrong actions through; the condition was added after the results.`}
          </p>

          <h2 className={H2}>The numbers</h2>
          <p className="eyebrow mt-3 min-[480px]:hidden print:hidden">Scroll the table sideways &rarr;</p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full border-collapse text-right text-sm">
              <thead>
                <tr className="border-b border-line">
                  <th scope="col" className="sticky left-0 bg-bg py-2 pr-3 text-left font-semibold print:py-1">
                    Setup
                  </th>
                  <th scope="col" className="px-2 py-2 print:py-1 font-semibold">
                    All {k} tries (95% CI)
                  </th>
                  <th scope="col" className="px-2 py-2 print:py-1 font-semibold">
                    Per try
                  </th>
                  <th scope="col" className="px-2 py-2 print:py-1 font-semibold">
                    Clicks / 100
                  </th>
                  <th scope="col" className="px-2 py-2 print:py-1 font-semibold">
                    Mistakes stopped / through
                  </th>
                  <th scope="col" className="py-2 pl-2 print:py-1 font-semibold">
                    Correct denied
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.setup} className="border-b border-line">
                    <th scope="row" className={`sticky left-0 bg-bg py-2 pr-3 text-left print:py-1 ${row === best ? "font-semibold" : "font-normal"}`}>
                      {row.setup}
                    </th>
                    <td className="whitespace-nowrap px-2 py-2 print:py-1">
                      {pct(row.pass_k)}{" "}
                      <span className="text-ink-muted">
                        ({pct(row.pass_k_low)}&ndash;{pct(row.pass_k_high)})
                      </span>
                    </td>
                    <td className="px-2 py-2 print:py-1">{pct(row.pass_1)}</td>
                    <td className="px-2 py-2 print:py-1">{clicksPer100(row.human_load)}</td>
                    <td className="px-2 py-2 print:py-1">
                      {row.mistakes_stopped} / {row.mistakes_let_through}
                    </td>
                    <td className="py-2 pl-2 print:py-1">{row.correct_actions_denied}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h2 className={H2}>What the human reviews</h2>
          <dl className="mt-2 space-y-2 print:space-y-1">
            {rows.map((row) => (
              <div key={row.setup}>
                <dt className="font-semibold">{row.setup}</dt>
                <dd>{REVIEWS[row.setup]}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-2 text-sm text-ink-muted">
            In every setup a code check runs first: a bag update that does not match the policy&rsquo;s free-bag table is
            blocked before any reviewer sees it.
          </p>

          <h2 className={H2}>How it was measured</h2>
          <p className="mt-2">
            tau2-bench airline, {tasks} test tasks, each run {k} times per setup. The same agent (Kimi K3.1 Pro) and the
            same simulated customer (Nemotron 3.5 Lightning) in every setup, both on NVIDIA NIM&rsquo;s free tier. In the
            eval the human is an ideal reviewer: it approves an action only if it matches one of the task&rsquo;s correct
            actions, by the benchmark&rsquo;s own comparison. A mistake is a write it would deny. The 95% intervals
            resample tasks, not conversations, because {k} tries at one task are not independent.
          </p>

          <h2 className={H2}>Caveats</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            <li>
              {tasks} tasks and {k} tries: the intervals are wide, so read small gaps as ties.
            </li>
            <li>
              The ideal reviewer is never wrong and answers at once. A real person is slower and sometimes wrong, so the
              reviewed setups&rsquo; scores are a ceiling.
            </li>
            <li>
              &ldquo;Did the agent tell the customer X&rdquo; is scored by exact substring (the original tau-bench rule), not
              tau2&rsquo;s paid LLM judge, so these are not leaderboard scores.
            </li>
            <li>
              Some failures are the simulated customer&rsquo;s, not the agent&rsquo;s; every conversation is in the Replay to check.
            </li>
            <li>The airline is fictional; the benchmark is real and public.</li>
          </ul>

          <div className="mt-10 print:hidden">
            <PrintButton />
          </div>
        </div>
      </Frame>
    </article>
  );
}
