"use client";

/** The report's "Download PDF": the browser's print dialog, where "Save as PDF" is one of the printers. */
export default function PrintButton() {
  return (
    <button
      type="button"
      onClick={() => window.print()}
      className="bg-vivid px-5 py-3 font-semibold text-bg"
    >
      Download PDF
    </button>
  );
}
