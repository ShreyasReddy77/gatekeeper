import type { Metadata } from "next";
import type { ReactNode } from "react";

import Frame from "@/components/Frame";
import { getResults, type SetupResult } from "@/lib/data";
import { clicksPer100, pct } from "@/lib/format";
import { recommend, recommendBeforeResults } from "@/lib/recommend";

export const metadata: Metadata = { title: "Results · Gatekeeper" };

type Column = {
  label: string;
  value: (row: SetupResult) => number;
  show: (row: SetupResult) => ReactNode;
  better: "higher" | "lower";
};

const COLUMNS: Column[] = [
  {
    label: "Right on all tries (pass^k, 95% CI)",
    value: (row) => row.pass_k,
    // The interval stays muted, so "best" marks only the score itself.
    show: (row) => (
      <>
        {pct(row.pass_k)}{" "}
        <span className="font-normal text-ink-muted">
          ({pct(row.pass_k_low)} to {pct(row.pass_k_high)})
        </span>
      </>
    ),
    better: "higher",
  },
  { label: "Right per try (pass^1)", value: (row) => row.pass_1, show: (row) => pct(row.pass_1), better: "higher" },
  {
    label: "Human clicks per 100 conversations",
    value: (row) => row.human_load,
    show: (row) => clicksPer100(row.human_load),
    better: "lower",
  },
  {
    label: "Mistakes stopped",
    value: (row) => row.mistakes_stopped,
    show: (row) => String(row.mistakes_stopped),
    better: "higher",
  },
  {
    label: "Mistakes let through",
    value: (row) => row.mistakes_let_through,
    show: (row) => String(row.mistakes_let_through),
    better: "lower",
  },
  {
    label: "Correct actions denied",
    value: (row) => row.correct_actions_denied,
    show: (row) => String(row.correct_actions_denied),
    better: "lower",
  },
  {
    label: "Tokens per conversation",
    value: (row) => row.tokens_per_conversation,
    show: (row) => Math.round(row.tokens_per_conversation).toLocaleString("en-US"),
    better: "lower",
  },
  {
    label: "Cost per conversation",
    value: (row) => row.cost_usd_per_conversation,
    show: (row) => `$${row.cost_usd_per_conversation.toFixed(2)}`,
    better: "lower",
  },
];

/** The best value in a column is ink 600 (brief section 5); a column where every setup ties has no best. */
function isBest(column: Column, rows: SetupResult[], row: SetupResult): boolean {
  const values = rows.map(column.value);
  const best = column.better === "higher" ? Math.max(...values) : Math.min(...values);
  return new Set(values).size > 1 && column.value(row) === best;
}

export default async function Results() {
  const rows = await getResults();
  const best = recommend(rows);
  const first = recommendBeforeResults(rows);
  const { tasks, k } = best;
  const tone = (column: Column, row: SetupResult) =>
    isBest(column, rows, row) ? "font-semibold text-ink" : "text-ink-muted";

  return (
    <div className="py-10 md:py-16">
      <Frame first className="p-6 md:p-10">
        <p className="eyebrow">Results</p>
        <h1 className="mt-4 font-serif text-[40px] leading-[44px] md:text-[56px] md:leading-[60px]">
          Four setups, one <em>agent</em>
        </h1>
        <p className="mt-4 max-w-[68ch]">
          Each setup ran the same {tasks} test tasks {k} times. &ldquo;Right on all tries&rdquo; counts a task only if all{" "}
          {k} tries got it right. The recommended setup ({best.setup}) is marked with a bar: the fewest human clicks
          among setups that let no mistake through and whose score is not below the 95% interval&rsquo;s lower bound
          for reviewing every write action.
          {first !== best && (
            <>
              {" "}
              The rule fixed before the results had no mistakes condition and picked {first.setup}, which let{" "}
              {first.mistakes_let_through} wrong actions through; the condition was added after the results.
            </>
          )}
        </p>
      </Frame>

      <Frame className="p-6 md:p-10">
        <p className="eyebrow hidden min-[480px]:block lg:hidden">Scroll the table sideways &rarr;</p>
        <div className="mt-2 hidden overflow-x-auto min-[480px]:block lg:mt-0">
          <table className="w-full border-collapse text-right text-sm">
            <thead className="bg-sunk">
              <tr>
                <th scope="col" className="sticky left-0 bg-sunk px-3 py-2 text-left font-semibold">
                  Setup
                </th>
                {COLUMNS.map((column) => (
                  <th key={column.label} scope="col" className="px-3 py-2 align-bottom font-semibold">
                    {column.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.setup} className="border-b border-line">
                  <th
                    scope="row"
                    className={`sticky left-0 bg-bg px-3 py-3 text-left font-semibold ${row === best ? "border-l-3 border-vivid" : ""}`}
                  >
                    {row.setup}
                    {row === best && <span className="eyebrow block">recommended</span>}
                  </th>
                  {COLUMNS.map((column) => (
                    <td key={column.label} className={`whitespace-nowrap px-3 py-3 ${tone(column, row)}`}>
                      {column.show(row)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <ul className="space-y-4 min-[480px]:hidden">
          {rows.map((row) => (
            <li
              key={row.setup}
              className={`border border-line bg-surface p-4 ${row === best ? "border-l-3 border-l-vivid" : ""}`}
            >
              <h2 className="font-semibold">{row.setup}</h2>
              {row === best && <p className="eyebrow">recommended</p>}
              <dl className="mt-3 space-y-1 text-sm">
                {COLUMNS.map((column) => (
                  <div key={column.label} className="flex justify-between gap-4">
                    <dt className="text-ink-muted">{column.label}</dt>
                    <dd className={`whitespace-nowrap text-right ${tone(column, row)}`}>{column.show(row)}</dd>
                  </div>
                ))}
              </dl>
            </li>
          ))}
        </ul>

        <p className="mt-6 max-w-[68ch] text-sm text-ink-muted">
          Cost is $0.00 because every model ran on a free tier; tokens per conversation are the real cost driver. With{" "}
          {tasks} tasks the intervals are wide, so read small gaps as ties.
        </p>
      </Frame>
    </div>
  );
}
