import type { Metadata } from "next";
import Link from "next/link";

import Frame from "@/components/Frame";
import TracePlayer from "@/components/TracePlayer";
import { getTrace, getTraceIndex } from "@/lib/data";
import { railNodes } from "@/lib/replay";

// One static page per exported conversation; any other id is a 404.
export const dynamicParams = false;

export async function generateStaticParams() {
  const index = await getTraceIndex();
  return index.traces.map((trace) => ({ id: trace.id }));
}

export async function generateMetadata({ params }: PageProps<"/replay/[id]">): Promise<Metadata> {
  const trace = await getTrace((await params).id);
  return { title: `Task ${trace.task_id}, try ${trace.trial + 1} · ${trace.setup} · Gatekeeper` };
}

export default async function TracePage({ params }: PageProps<"/replay/[id]">) {
  const trace = await getTrace((await params).id);

  return (
    <div className="pt-10 md:pt-16">
      <Link href="/replay" className="text-sm text-ink-muted hover:text-ink">
        ← All conversations
      </Link>
      <Frame first className="mt-6 p-6 md:p-10">
        <p className="eyebrow">{trace.setup}</p>
        <h1 className="mt-2 font-serif text-[40px] leading-[44px] md:text-[56px] md:leading-[60px]">
          Task {trace.task_id}, try {trace.trial + 1}
        </h1>
        <p className="mt-2 text-ink-muted">
          {trace.reward === 1 ? "Passed" : "Failed"} ·{" "}
          {trace.human_moments === 0
            ? "no human decisions"
            : `${trace.human_moments} human ${trace.human_moments === 1 ? "decision" : "decisions"}`}
        </p>
      </Frame>
      <TracePlayer nodes={railNodes(trace.steps)} />
    </div>
  );
}
