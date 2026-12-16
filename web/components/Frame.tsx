import type { ReactNode } from "react";

/** A coloured square where two hairlines cross; hidden in print. */
export function Cross({ at, color }: { at: string; color: "coral" | "violet" }) {
  return <span aria-hidden className={`cross print:hidden ${at} ${color === "coral" ? "bg-vivid" : "bg-violet"}`} />;
}

/**
 * A hairline box with squares at its corners (G23, variant A). Frames stack: every frame after the first drops its
 * top border and draws only its bottom squares, so the squares sit where the lines cross.
 */
export default function Frame({
  first = false,
  className = "",
  children,
}: {
  first?: boolean;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section className={`relative border border-line print:border-0 ${first ? "" : "border-t-0"} ${className}`}>
      {first && (
        <>
          <Cross at="left-0 top-0" color="coral" />
          <Cross at="left-full top-0" color="violet" />
        </>
      )}
      <Cross at="left-0 top-full" color="violet" />
      <Cross at="left-full top-full" color="coral" />
      {children}
    </section>
  );
}
