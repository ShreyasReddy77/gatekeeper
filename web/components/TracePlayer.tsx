"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

import { humanMoments, nextMoment, type RailNode, type Review, type ToolCall } from "@/lib/replay";

const PLAY_MS = 800; // one step per beat when playing
const FAST_MS = 60; // brief section 6: trace steps stagger 60 ms, so H fast-plays at that pace

const DECISION: Record<Review["decision"], { word: string; mark: string; tone: string }> = {
  approve: { word: "Approved", mark: "✓", tone: "text-ok" },
  deny: { word: "Denied", mark: "✕", tone: "text-deny" },
  escalate: { word: "Asked the human", mark: "↑", tone: "text-amber-text" },
};

/** The agent writes **bold** in its replies; everything else shows as written. */
function withBold(text: string): ReactNode {
  return text.split(/\*\*(.+?)\*\*/g).map((part, index) => (index % 2 ? <strong key={index}>{part}</strong> : part));
}

function callText(call: ToolCall): string {
  return `${call.name}(${JSON.stringify(call.arguments)})`;
}

function ReviewBody({ node }: { node: Extract<RailNode, { kind: "review" }> }) {
  return (
    <ul className="mt-2 space-y-3">
      {node.reviews.map((review, index) => {
        const decision = DECISION[review.decision];
        return (
          <li key={index}>
            <p className={`font-medium ${decision.tone}`}>
              <span aria-hidden>{decision.mark}</span> {decision.word}{" "}
              <span className="font-normal text-ink-muted">
                by {review.by === "human" ? "the human" : "the AI reviewer"}
              </span>
            </p>
            <p className="font-mono text-xs leading-5 break-all text-ink-muted">{callText(review.action)}</p>
          </li>
        );
      })}
      {node.blocked > 0 && (
        <li className="text-deny">
          The policy check blocked {node.blocked} proposed {node.blocked === 1 ? "action" : "actions"} before any
          review.
        </li>
      )}
    </ul>
  );
}

function MessageBody({ node }: { node: Extract<RailNode, { kind: "message" }> }) {
  const customer = node.role === "user";
  return (
    <>
      {node.text && (
        <div
          className={`mt-2 rounded-2xl px-4 py-3 whitespace-pre-wrap break-words ${
            customer ? "rounded-tl-sm bg-sunk" : "rounded-tl-sm border border-line bg-surface"
          }`}
        >
          {withBold(node.text)}
        </div>
      )}
      {node.calls.map(({ call, result }) => (
        <details key={call.id} className="mt-2 rounded-md border border-line bg-surface">
          <summary className="cursor-pointer px-3 py-2 font-mono text-xs leading-5 break-all">
            {call.name}(…){result?.error && <span className="text-deny"> · error</span>}
          </summary>
          <pre className="max-h-64 overflow-auto border-t border-line px-3 py-2 font-mono text-xs leading-5 whitespace-pre-wrap break-all">
            {JSON.stringify(call.arguments, null, 1)}
            {result && `\n\n→ ${result.text}`}
          </pre>
        </details>
      ))}
    </>
  );
}

/** Replay player (brief section 5, wow #3): a step rail, sticky controls, amber ticks where a human decided, H to jump. */
export default function TracePlayer({ nodes }: { nodes: RailNode[] }) {
  const last = nodes.length - 1;
  const moments = humanMoments(nodes);
  const [current, setCurrent] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [fastTo, setFastTo] = useState<number | null>(null);
  const refs = useRef<(HTMLLIElement | null)[]>([]);
  const moved = useRef(false); // no scrolling on page load, only after the reader moves

  // Playing and H both walk one step per timer tick; H is faster and stops at its moment.
  useEffect(() => {
    const goal = fastTo ?? (playing ? last : current);
    if (current >= goal) return;
    const timer = setTimeout(() => setCurrent((step) => step + 1), fastTo === null ? PLAY_MS : FAST_MS);
    return () => clearTimeout(timer);
  }, [current, playing, fastTo, last]);

  useEffect(() => {
    if (!moved.current) return;
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    refs.current[current]?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
  }, [current]);

  function go(step: number) {
    moved.current = true;
    setPlaying(false);
    setFastTo(null);
    setCurrent(Math.max(0, Math.min(last, step)));
  }

  function togglePlay() {
    moved.current = true;
    setFastTo(null);
    if (playing && current < last) return setPlaying(false);
    if (current >= last) setCurrent(0);
    setPlaying(true);
  }

  function jump() {
    const target = nextMoment(moments, current);
    if (target === undefined) return;
    // Backwards (wrapping) or reduced motion: go straight there; forwards: fast-play the steps in between.
    if (target < current || matchMedia("(prefers-reduced-motion: reduce)").matches) return go(target);
    moved.current = true;
    setPlaying(false);
    setFastTo(target);
  }

  // Latest handlers for the one window listener.
  const keys = useRef({ go, jump, current });
  useEffect(() => {
    keys.current = { go, jump, current };
  });
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement;
      if (event.altKey || event.ctrlKey || event.metaKey || target.closest("input, textarea, select")) return;
      const { go, jump, current } = keys.current;
      if (event.key === "ArrowLeft") go(current - 1);
      else if (event.key === "ArrowRight") go(current + 1);
      else if (event.key.toLowerCase() === "h") jump();
      else return;
      event.preventDefault();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const running = (playing || fastTo !== null) && current < (fastTo ?? last);
  const node = nodes[current];
  const status =
    node.kind === "review" && node.human
      ? `Step ${current + 1}: ${node.reviews.map((review) => `${DECISION[review.decision].word} ${review.action.name}`).join(", ")}`
      : `Step ${current + 1} of ${nodes.length}`;

  return (
    <div className="mt-8">
      <ol className="relative max-w-[72ch] before:absolute before:top-4 before:bottom-4 before:left-[15px] before:w-px before:bg-line">
        {nodes.map((node, index) => {
          const future = index > current;
          const human = node.kind === "review" && node.human;
          const dot =
            index === current
              ? "border-ink bg-ink text-bg"
              : human
                ? "border-amber-edge bg-amber-soft text-amber-text"
                : "border-line bg-bg text-ink-muted";
          const label =
            node.kind === "review"
              ? human
                ? "Human review"
                : node.reviews.length
                  ? "AI review"
                  : "Policy check"
              : node.role === "user"
                ? "Customer"
                : "Agent";
          return (
            <li
              key={index}
              ref={(element) => {
                refs.current[index] = element;
              }}
              className={`relative pb-6 pl-12 transition-opacity duration-200 ease-enter motion-reduce:transition-none ${future ? "opacity-40" : ""}`}
            >
              <button
                type="button"
                onClick={() => go(index)}
                aria-label={`Go to step ${index + 1}`}
                className={`absolute top-0 left-0 grid size-8 place-items-center rounded-full border font-mono text-xs ${dot} ${human ? "ring-4 ring-amber/30" : ""}`}
              >
                {index + 1}
              </button>
              <p className={`eyebrow leading-8 ${human ? "text-amber-text" : ""}`}>{label}</p>
              {node.kind === "review" ? (
                // The decision opens when the replay reaches it (wow #3); a grid row from 0fr to 1fr animates the height.
                <div
                  className={`grid transition-[grid-template-rows] duration-200 ease-enter motion-reduce:transition-none ${future ? "grid-rows-[0fr]" : "grid-rows-[1fr]"}`}
                >
                  <div className="overflow-hidden" inert={future}>
                    <ReviewBody node={node} />
                  </div>
                </div>
              ) : (
                <MessageBody node={node} />
              )}
            </li>
          );
        })}
      </ol>

      <p className="sr-only" aria-live="polite">
        {status}
      </p>

      <div className="sticky bottom-0 -mx-4 box-content flex h-14 items-center gap-2 border-t border-line bg-bg px-4 pb-[env(safe-area-inset-bottom)] sm:-mx-6 sm:px-6">
        <button
          type="button"
          onClick={togglePlay}
          aria-label={running ? "Pause" : "Play"}
          className="grid size-11 shrink-0 place-items-center rounded-full bg-ink text-bg"
        >
          <svg viewBox="0 0 16 16" className="size-4" aria-hidden fill="currentColor">
            {running ? <path d="M4 2h3v12H4zM9 2h3v12H9z" /> : <path d="M4 2l10 6-10 6z" />}
          </svg>
        </button>
        {(
          [
            ["Previous step", -1, "M10 3 5 8l5 5"],
            ["Next step", 1, "M6 3l5 5-5 5"],
          ] as const
        ).map(([label, delta, d]) => (
          <button
            key={label}
            type="button"
            onClick={() => go(current + delta)}
            aria-label={label}
            className="grid size-11 shrink-0 place-items-center rounded-full text-ink hover:bg-sunk"
          >
            <svg viewBox="0 0 16 16" className="size-4" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d={d} />
            </svg>
          </button>
        ))}
        <div className="relative min-w-0 flex-1">
          <input
            type="range"
            min={0}
            max={last}
            value={current}
            onChange={(event) => go(Number(event.target.value))}
            aria-label="Step"
            aria-valuetext={`Step ${current + 1} of ${nodes.length}`}
            className="block w-full accent-ink"
          />
          {/* Amber ticks where a human decided, placed along the track the thumb (about 16px) travels. */}
          {moments.map((moment) => (
            <span
              key={moment}
              aria-hidden
              className="pointer-events-none absolute -top-2 h-2 w-0.5 -translate-x-1/2 bg-amber"
              style={{ left: `calc(8px + (100% - 16px) * ${last ? moment / last : 0})` }}
            />
          ))}
        </div>
        <span className="hidden w-[7ch] shrink-0 text-right font-mono text-xs text-ink-muted sm:inline">
          {current + 1}/{nodes.length}
        </span>
        {moments.length > 0 && (
          <button
            type="button"
            onClick={jump}
            className="flex h-11 shrink-0 items-center gap-2 rounded-full border border-amber-edge bg-amber-soft px-3 text-sm text-amber-text"
          >
            <span aria-hidden className="size-2 rounded-full bg-amber" />
            <span className="sr-only sm:not-sr-only">Next human decision</span>
            <kbd>H</kbd>
          </button>
        )}
      </div>
    </div>
  );
}
