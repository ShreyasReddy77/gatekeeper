# Gatekeeper: design brief

Stack: Next.js + Tailwind on Vercel, Framer Motion for the few animated parts. Five pages: Home, Live, Trace replay, Results, Deployment report.

## 1. The design idea

**A calm, editorial control room: warm near-black, hairline frames, serif numbers, and one coral accent that also marks every moment a human decides.**

(Rewritten by G23, 16 Dec 2026. The first version was "ink on warm paper, amber only when a human is needed"; he found it plain and generic.)

## 2. References (checked live, Dec 2026)

| Reference | What to borrow |
|---|---|
| [linear.app](https://linear.app) | Real product UI as the hero image, with no illustrations; strict neutral palette with one accent; a dark mode that feels designed, not inverted. |
| [vercel.com](https://vercel.com) | Hairline 1px grid lines that frame sections, and small mono uppercase "eyebrow" labels above headings. |
| [anthropic.com](https://www.anthropic.com) | Warm ivory background, serif headlines next to plain sans body, and generous whitespace that reads as trustworthy. |
| [stripe.press](https://stripe.press) | Editorial book-like typography and keyboard shortcuts shown inline; the model for the Deployment report page. |
| [family.co](https://family.co) | Its transaction-confirm tray: a card that morphs between states instead of swapping. This is the model for the approval card. |
| [raycast.com](https://www.raycast.com) | `kbd` key chips next to actions. Show <kbd>A</kbd> Approve and <kbd>D</kbd> Deny on the approval card. |
| [rauno.me](https://rauno.me) | Small precise feedback, like the "Copied" state on his email link. Every click gets a 150 ms confirmation. |
| [paco.me](https://paco.me) | Text-only restraint: one column, no cards, type does the work. Use it for the Results intro and the Deployment report. |
| [pudding.cool](https://pudding.cool) | Charts with direct labels and a one-line annotation saying what to see, and no legends. |
| [pitch.com](https://pitch.com) | Confident flat color blocks used rarely; the model for the single vibrant touch. |

Where to look for more: Awwwards (SOTD filtered by "Technology"), Land-book, Lapa Ninja "Artificial Intelligence", SiteInspire, Refero and Mobbin (for real chat and inbox flows). Godly now redirects to recent.design. **Not usable:** arc.net is a shutdown notice (Arc ends 22 Dec 2026). Stripe Sessions now redirects to a photo-led 2027 event page with nothing to borrow.

## 3. Color tokens

**Since G23 (16 Dec 2026):** one fixed warm-dark theme (variant A, after primora.xyz), no light/dark switch; print is
always light. The tokens live in `web/app/globals.css`. Contrast is against `bg` (WCAG AA: 4.5:1 text, 3:1 UI).

| Token | Screen | Print | Use | Contrast on `bg` |
|---|---|---|---|---|
| `bg` | `#100E11` | `#FFFFFF` | page | n/a |
| `surface` | `#1A171B` | `#FFFFFF` | cards, agent messages, tooltip | n/a |
| `sunk` | `#1F1B20` | `#F2EEE8` | table header, customer messages | n/a |
| `line` | `#322C33` | `#D9D0C5` | hairline frames (decorative only) | 1.4 |
| `ink` | `#F3EEE8` | `#1A1517` | text, play button | 16.7 |
| `ink-muted` | `#A89FA3` | `#5F5658` | secondary text | 7.5 (6.6 on `sunk`) |
| `human` / `human-edge` | `#F96D57` | `#C2412C` | **human moments**: rail node edge, scrubber ticks, H button | 6.7 |
| `human-text` | `#FB8A78` | `#A3361F` | human words ("Human review") | 8.2 (7.0 on `human-soft`) |
| `human-soft` | `#2C1B19` | `#FBE9E5` | human node and H button fill | n/a |
| `vivid` | `#F96D57` | `#C2412C` | coral accent: primary buttons, italic heading word, recommended setup, focus ring | 6.7 |
| `violet` | `#A565F2` | `#7424C9` | second accent: frame-corner squares only | 5.3 |
| `ok` | `#6FCF97` | `#1E7348` | approved | 10.1 |
| `deny` | `#F2708A` | `#B42830` | denied (rose, with the word and a mark, so not colour alone) | 6.8 |
| `chart-neutral` | `#776E74` | `#93898A` | the other 3 setups | 3.9 (graphic) |

Rules:
- Human moments stay marked (node, tick, label, H button), but coral is no longer reserved for them: it is also the
  site's accent (G23). The word ("Human review") and the H key carry the meaning, not the colour alone.
- Text on a coral fill is `bg` (6.7:1), never white.
- Frames: 1px `line` borders around page sections, 7px coral and violet squares where the lines cross
  (`components/Frame.tsx`); square corners everywhere except chart dots.

## 4. Type

Google Fonts: **Instrument Serif** (display, 400 and italic only), **Inter** (UI and body, 400/500/600), **JetBrains Mono** (traces, tool calls, eyebrow labels, IDs).

| Role | Font | Size / line-height (desktop → mobile) |
|---|---|---|
| Hero number | Instrument Serif | `clamp(4.5rem, 12vw, 9rem)` / 0.95 |
| H1 | Instrument Serif | 56/60 → 40/44 |
| H2 | Instrument Serif | 36/42 → 28/34 |
| H3 | Inter 600 | 20/28 |
| Body | Inter 400 | 17/28 → 16/26, max 68ch |
| Small / table | Inter 400 | 14/20, `tabular-nums` |
| Mono | JetBrains Mono 400 | 13/20; eyebrows 12px uppercase, tracking 0.08em |

Use serif italic for emphasis inside headlines (e.g. "where the *human* should sit"). Every number gets `font-variant-numeric: tabular-nums`.

## 5. Layout and components

**Grid.** Max width 1200px, 12 columns, 24px gutters, 1px `line` hairlines between sections. Vertical rhythm on a 8px base, with 96px between sections on desktop and 64px on mobile.

**Home hero.** (Changed in slice-06c, G25: the question comes before the number, so a stranger knows what it answers.)
- Mono eyebrow (`AIRLINE SUPPORT AGENT · REAL BENCHMARK · FICTIONAL AIRLINE`).
- A serif question headline, then two sentences on why it matters, in first person ("I built...").
- The headline number, which must come from the eval, rendered huge in serif, followed by the finding and "What I'd
  deploy" in Inter at 20px.
- Two buttons: "Watch it live" (ink fill) and "See the results" (text link).
- The 4-setup chart sits right below.

**4-setup chart.**
- Scatter: x = human clicks per 100 conversations, y = task reliability %.
- 4 dots, 12px, each labelled directly with its setup name. No legend.
- The recommended setup is in `vivid`; the other three are `chart-neutral`.
- A dashed 1px Pareto line joins the best points.
- One serif-italic annotation points at the winner ("the human sits here").
- Gridlines in `line` only, axis labels in mono 12px, and no chart frame.
- The y axis starts at a stated value, with the axis break labelled if it is not 0.
- Hover or tap shows a tooltip with the exact numbers and the run count.

**Chat bubble (Live).**
- Customer bubble: `sunk` background, left aligned. Agent bubble: `surface` with a `line` border, right aligned.
- Radius 16px, but 4px on the corner nearest the speaker. Max width 72%.
- Tool calls appear inline as a mono chip (`refund.create(...)`) and never as a bubble.

**Approval card (the signature element).** Lives in the inbox column. Contents:
- Action in mono, the amount in serif at 32px, the customer and the reason.
- The agent's one-line justification, with "View trace" beside it.
- Approve (ink fill) and Deny (outline), each with its `kbd` chip.

States:
| State | Look |
|---|---|
| Pending | `amber-soft` background, 1px `amber-edge` border, a 6px amber dot that breathes (opacity 1→0.4, 2s loop), "Waiting for you · 0:12" age timer in mono |
| Approved | Morphs to `surface`: the border fades to `line`, the dot becomes an `ok` check, and the amount gets a "Refunded" stamp. Height collapses to a one-line receipt after 1.2s |
| Denied | Same morph with a `deny` cross; the amount is struck through; it collapses the same way |

Animation:
- Enter: slide in from y:12 with opacity 0, 240ms.
- State change: a Framer Motion `layout` morph, 200ms.
- Respect `aria-live="polite"`.
- The whole card is reachable by keyboard.

**Trace step timeline (Replay).**
- A vertical rail in `line`, with numbered nodes per step: thought (ink), tool call (mono block with args and result folded), approval (amber node, larger), final answer.
- The active step is ink; future steps are 40% opacity.
- Controls are sticky: play/pause, ← →, and a scrubber with amber ticks where humans acted.

**Results table.**
- Columns: setup, reliability % (with 95% CI), human clicks, wrong actions blocked, cost.
- Numbers right-aligned in `tabular-nums`. The best value per column is ink 600; the others are `ink-muted`.
- The recommended row has a 3px `vivid` left bar.
- No zebra stripes; rows are separated by hairlines.

**Deployment report.** A single column at 68ch, serif headings, print stylesheet, and a "Download PDF" button using `window.print()`.

## 6. Motion rules

- Motion lives only where the agent or a human acts: agent steps, tool calls, approval cards, trace playback, and the hero chart's one-time reveal.
- Durations: 150ms micro (hover, press), 200–240ms state changes, 400ms maximum for anything. Stagger trace steps 60ms.
- Easing: `cubic-bezier(0.2, 0, 0, 1)` for entering and moving, `ease-in` 150ms for exits. No spring bounce, except one soft spring (stiffness 400, damping 30) on the approval morph.
- Never animated: page text, headings, tables, nav, scroll-linked effects, parallax, background, and numbers in the Results table. There is no count-up on the hero number; it is real and stated plainly.
- `prefers-reduced-motion: reduce`: every transition becomes an instant opacity change, the breathing dot becomes static, and trace playback steps without sliding.

## 7. Three "wow" moments (each under 1 day)

1. **The handoff morph (Live).** The agent writes "I'll need approval to refund ₹8,400." Its mono action chip lifts out of the chat and flies into the inbox, where it becomes the amber approval card (Framer Motion shared `layoutId`). The chat shows a quiet "Paused for a human" line. Press <kbd>A</kbd> and the card morphs into a receipt, flies back, and the agent continues. This scene is the whole product in 3 seconds. About 6 hours.
2. **"Where the human sits" chart reveal (Home).** On first view, the 3 neutral dots fade in. Then the `vivid` dot lands, the dashed Pareto line draws itself (SVG `stroke-dashoffset`, 400ms), and the serif-italic annotation appears. It plays once, is CSS only, and needs no library. About 3 hours.
3. **Jump to the human moment (Replay).** The scrubber shows amber ticks wherever a human acted. Press <kbd>H</kbd> and the trace fast-plays to the next amber tick: steps tick past in mono and the approval node opens with the human's decision and the time it took. About 5 hours.

## 8. Anti-patterns

- Purple-to-blue "AI" gradients, aurora meshes or glowing orbs.
- Glassmorphism, frosted panels stacked on blur.
- Stock 3D blobs, robot or brain illustrations, sparkle ✨ icons for "AI".
- More than two accents (coral, violet), or coral and violet mixed in one element.
- Count-up numbers, fake live counters, invented logos or testimonials.
- Scroll-jacking, parallax, cursor followers, marquee text.
- "Hacker" dark styling (neon green, terminal glow). The dark here is warm and editorial (G23).
- Legends on 4-item charts, pie charts, 3D charts, dual axes.
- More than 3 font families or more than 2 weights per family on one screen.

## 9. Mobile rules

- 16px side gutters and no horizontal page scroll at 360px width. Test at 360 and 390.
- Live: chat and inbox become two tabs. A sticky amber pill reading "1 approval waiting" opens the inbox tab. Approve and Deny buttons are full width with 48px tap targets.
- Chart: same scatter at 100% width with labels kept. If labels collide, they move below the chart as a numbered list.
- Results table: the first column sticks and the rest scroll inside the table container only. Below 480px it switches to one card per setup.
- Trace controls dock to the bottom as a 56px bar, respecting `env(safe-area-inset-bottom)`.
- Minimum body text 16px. Hide `kbd` chips on touch devices (`@media (hover: none)`).
