"use client";

import { useEffect, useLayoutEffect, useRef, useState } from "react";

import type { ReviewSetup, SetupResult } from "@/lib/data";
import { clicksPer100, pct } from "@/lib/format";

const HEIGHT = 320;
const PAD = { top: 32, right: 24, bottom: 48, left: 44 };
const NARROW = 560; // below this width the dots carry numbers and a numbered list under the chart names them

// Setups measured at the same point share one dot and one label.
type Dot = { x: number; y: number; rows: SetupResult[]; numbers: number[] };

/** The x axis top (clicks per 100 conversations) and a tick step that gives at most 5 steps. */
function xAxis(maxClicks: number): { top: number; step: number } {
  const step = [10, 25, 50, 100, 200, 500].find((candidate) => maxClicks / candidate <= 5) ?? 1000;
  return { top: Math.max(step, Math.ceil(maxClicks / step) * step), step };
}

function summary(row: SetupResult): string {
  return (
    `${row.setup}: pass^${row.k} ${pct(row.pass_k)} (95% CI ${pct(row.pass_k_low)} to ${pct(row.pass_k_high)}), ` +
    `pass^1 ${pct(row.pass_1)}, ${clicksPer100(row.human_load)} human clicks per 100 conversations, ` +
    `${row.conversations} conversations`
  );
}

/** Home page scatter (brief section 5): x = human clicks per 100 conversations, y = pass^k from 0. */
export default function SetupChart({ rows, recommended }: { rows: SetupResult[]; recommended: ReviewSetup }) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640); // the prerendered width; measured after the page loads
  const [active, setActive] = useState<number | null>(null);
  const tip = useRef<HTMLDivElement>(null);
  const [below, setBelow] = useState(false); // tooltip under the dot when above it would leave the screen

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  const narrow = width < NARROW;
  const { top, step } = xAxis(Math.max(...rows.map((row) => row.human_load * 100)));
  const plotWidth = width - PAD.left - PAD.right;
  const plotHeight = HEIGHT - PAD.top - PAD.bottom;
  const INSET = 12; // keeps a dot at 0 clicks off the y axis numbers
  const sx = (clicks: number) => PAD.left + INSET + (clicks / top) * (plotWidth - INSET);
  const sy = (fraction: number) => PAD.top + (1 - fraction) * plotHeight;

  const dots: Dot[] = [];
  rows.forEach((row, index) => {
    const [x, y] = [sx(row.human_load * 100), sy(row.pass_k)];
    const same = dots.find((dot) => dot.x === x && dot.y === y);
    if (same) {
      same.rows.push(row);
      same.numbers.push(index + 1);
    } else dots.push({ x, y, rows: [row], numbers: [index + 1] });
  });

  // The best points: walking right (more clicks), keep a dot only if it is higher (smaller y) than every dot before it.
  const pareto: Dot[] = [];
  for (const dot of [...dots].sort((a, b) => a.x - b.x || a.y - b.y)) {
    if (dot.y < (pareto.at(-1)?.y ?? Infinity)) pareto.push(dot);
  }

  const winner = dots.find((dot) => dot.rows.some((row) => row.setup === recommended))!;
  const leftOf = (x: number) => x > PAD.left + plotWidth * 0.6; // labels near the right edge go to the dot's left
  const shown = active === null ? null : dots[active];
  const k = rows[0].k;
  const shownY = shown?.y;
  const noteLift = narrow ? 36 : 16; // on a narrow chart the dashed line climbs steeply under the note
  const tipWidth = Math.min((shown?.rows.length ?? 1) * 240, width - 16);

  // Measured before paint, so a tall tooltip (3 setups on one dot) never flashes off a short landscape screen.
  useLayoutEffect(() => {
    if (shownY === undefined || !tip.current) return;
    setBelow(box.current!.getBoundingClientRect().top + shownY - 14 - tip.current.offsetHeight < 0);
  }, [shownY]);

  return (
    <div ref={box} className="relative mt-8">
      {/* Until the width is measured, the viewBox scales the prerendered 640px chart down instead of overflowing. */}
      <svg
        viewBox={`0 0 ${width} ${HEIGHT}`}
        height={HEIGHT}
        className="block w-full overflow-visible"
        role="group"
        aria-label={`pass^${k} against human clicks for the four review setups`}
      >
        <g className="fill-ink-muted font-mono text-[12px]">
          {[0, 0.25, 0.5, 0.75, 1].map((fraction) => (
            <g key={fraction}>
              <line x1={PAD.left} x2={width - PAD.right} y1={sy(fraction)} y2={sy(fraction)} className="stroke-line" />
              <text x={PAD.left - 8} y={sy(fraction) + 4} textAnchor="end">
                {fraction * 100}
              </text>
            </g>
          ))}
          {Array.from({ length: top / step + 1 }, (_, index) => index * step).map((clicks) => (
            <text key={clicks} x={sx(clicks)} y={HEIGHT - PAD.bottom + 20} textAnchor="middle">
              {clicks}
            </text>
          ))}
          <text x={PAD.left - 8} y={PAD.top - 16}>
            % of tasks right on all {k} tries
          </text>
          <text x={PAD.left + plotWidth / 2} y={HEIGHT - 6} textAnchor="middle">
            human clicks per 100 conversations
          </text>
        </g>

        {pareto.length > 1 && (
          <polyline
            points={pareto.map((dot) => `${dot.x},${dot.y}`).join(" ")}
            className="reveal-line fill-none stroke-ink-muted"
            strokeWidth={1}
            strokeDasharray="4 4"
          />
        )}

        {dots.map((dot, index) => {
          const isWinner = dot === winner;
          const label = narrow ? dot.numbers.join(", ") : dot.rows.map((row) => row.setup).join(", ");
          // A label that would run into a nearby dot at about the same height goes under its own dot instead.
          // shortcut: 7.5 px per character estimates 13px Inter; measure with getBBox if labels ever change font.
          const crowded = dots.some(
            (other) => other.x > dot.x && other.x - dot.x < 12 + label.length * 7.5 && Math.abs(other.y - dot.y) < 16,
          );
          const under = crowded && dot.y + 24 < PAD.top + plotHeight;
          return (
            <g
              key={dot.numbers.join()}
              className={`cursor-pointer outline-none ${isWinner ? "reveal-vivid" : "reveal-neutral"}`}
              tabIndex={0}
              role="button"
              aria-label={dot.rows.map(summary).join("; ")}
              onMouseEnter={() => setActive(index)}
              onMouseLeave={() => setActive(null)}
              onFocus={() => setActive(index)}
              onBlur={() => setActive(null)}
              onClick={() => setActive(index)}
            >
              <circle cx={dot.x} cy={dot.y} r={22} className="fill-transparent" />
              <circle
                cx={dot.x}
                cy={dot.y}
                r={6}
                className={`${isWinner ? "fill-vivid" : "fill-chart-neutral"} ${active === index ? "stroke-ink" : ""}`}
                strokeWidth={2}
              />
              <text
                x={under ? dot.x - 6 : leftOf(dot.x) ? dot.x - 12 : dot.x + 12}
                // A label left of its dot sits a little above it, clear of the dashed line arriving from the left
                // (not the winner's, whose note is already there).
                y={under ? dot.y + 24 : leftOf(dot.x) && !isWinner ? dot.y - 10 : dot.y + 4}
                textAnchor={leftOf(dot.x) ? "end" : "start"}
                className="halo fill-ink text-[13px]"
              >
                {label}
              </text>
            </g>
          );
        })}

        <text
          x={winner.x}
          y={winner.y - noteLift < PAD.top + 16 ? winner.y + 30 : winner.y - noteLift}
          textAnchor={leftOf(winner.x) ? "end" : "start"}
          className="reveal-note halo fill-ink font-serif text-[18px] italic"
        >
          {recommended === "no human" ? "no human needed here" : "the human sits here"}
        </text>
      </svg>

      {shown && (
        <div
          ref={tip}
          className={`pointer-events-none absolute grid -translate-x-1/2 grid-cols-[repeat(auto-fit,minmax(13rem,1fr))] gap-3 border border-line bg-surface p-3 text-sm shadow-sm ${below ? "" : "-translate-y-full"}`}
          // 240 px per setup, side by side when the chart is wide enough, so a shared dot's tooltip stays short on a
          // landscape phone; the +8 margins keep it inside the chart's sides.
          style={{
            width: tipWidth,
            left: Math.min(Math.max(shown.x, tipWidth / 2 + 8), width - tipWidth / 2 - 8),
            top: below ? shown.y + 14 : shown.y - 14,
          }}
        >
          {shown.rows.map((row) => (
            <dl key={row.setup}>
              <dt className="font-semibold">{row.setup}</dt>
              <dd>
                pass^{row.k} {pct(row.pass_k)}{" "}
                <span className="text-ink-muted">
                  (95% CI {pct(row.pass_k_low)} to {pct(row.pass_k_high)})
                </span>
              </dd>
              <dd>pass^1 {pct(row.pass_1)}</dd>
              <dd>{clicksPer100(row.human_load)} human clicks per 100 conversations</dd>
              <dd className="text-ink-muted">{row.conversations} conversations</dd>
            </dl>
          ))}
        </div>
      )}

      {narrow && (
        <ol className="mt-4 space-y-1 text-sm">
          {rows.map((row, index) => (
            <li key={row.setup}>
              <span className="font-mono">{index + 1}</span> {row.setup}: {pct(row.pass_k)} on all {row.k} tries,{" "}
              {clicksPer100(row.human_load)} clicks per 100
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
