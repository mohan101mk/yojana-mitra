---
name: Yojana Mitra
description: An unofficial, bilingual Karnataka scholarship finder; Ilkal indigo shell, cotton ground, kasuti thread for state.
colors:
  ink-950: "oklch(0.19 0.055 266)"
  ink-900: "oklch(0.25 0.075 266)"
  ink-850: "oklch(0.29 0.08 266)"
  ink-800: "oklch(0.33 0.085 266)"
  ink-700: "oklch(0.42 0.08 266)"
  ink-600: "oklch(0.5 0.065 266)"
  ink-500: "oklch(0.6 0.05 266)"
  ink-400: "oklch(0.71 0.035 266)"
  ink-300: "oklch(0.83 0.022 266)"
  ink-200: "oklch(0.905 0.014 266)"
  ink-100: "oklch(0.945 0.009 266)"
  ink-50: "oklch(0.972 0.006 266)"
  ink-0: "oklch(0.993 0.003 266)"
  green: "oklch(0.6 0.16 148)"
  green-ink: "oklch(0.45 0.12 150)"
  green-bright: "oklch(0.76 0.17 148)"
  green-tint: "oklch(0.95 0.035 150)"
  turmeric: "oklch(0.8 0.16 80)"
  turmeric-ink: "oklch(0.49 0.105 70)"
  turmeric-tint: "oklch(0.96 0.045 88)"
  kumkum: "oklch(0.6 0.19 28)"
  kumkum-ink: "oklch(0.5 0.17 27)"
  kumkum-bright: "oklch(0.7 0.18 30)"
  kumkum-tint: "oklch(0.955 0.022 25)"
typography:
  display:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.005em"
  headline:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 650
    lineHeight: 1.3
  title:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 650
    lineHeight: 1.3
  body:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.5
  body-sm:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.25
  caption:
    fontFamily: "Anek Kannada, Noto Sans Kannada, Tunga, Kedage, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.3
rounded:
  thread: "1px"
  cell: "2px"
  tag: "4px"
  control: "6px"
  surface: "10px"
spacing:
  "1": "4px"
  "2": "8px"
  "3": "12px"
  "4": "16px"
  "5": "20px"
  "6": "24px"
  "8": "32px"
  "12": "48px"
components:
  button-primary:
    backgroundColor: "{colors.ink-900}"
    textColor: "{colors.ink-0}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "0 18px"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.ink-800}"
    textColor: "{colors.ink-0}"
  button-primary-disabled:
    backgroundColor: "{colors.ink-200}"
    textColor: "{colors.ink-600}"
  button-line:
    backgroundColor: "{colors.ink-0}"
    textColor: "{colors.ink-900}"
    typography: "{typography.label}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "40px"
  button-line-hover:
    backgroundColor: "{colors.ink-100}"
    textColor: "{colors.ink-950}"
  button-quiet-on-shell:
    backgroundColor: "transparent"
    textColor: "{colors.ink-100}"
    rounded: "{rounded.control}"
    padding: "0 12px"
    height: "36px"
  chip:
    backgroundColor: "{colors.ink-0}"
    textColor: "{colors.ink-900}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "44px"
  chip-hover:
    backgroundColor: "{colors.ink-100}"
  chip-selected:
    backgroundColor: "{colors.ink-900}"
    textColor: "{colors.ink-0}"
  input-composer:
    backgroundColor: "{colors.ink-0}"
    textColor: "{colors.ink-900}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
    height: "44px"
  tab:
    backgroundColor: "transparent"
    textColor: "{colors.ink-600}"
    typography: "{typography.body-sm}"
    height: "48px"
    padding: "0 12px"
  tab-selected:
    textColor: "{colors.ink-950}"
  card-scheme:
    backgroundColor: "{colors.ink-0}"
    textColor: "{colors.ink-900}"
    rounded: "{rounded.surface}"
    padding: "18px 20px"
  user-bubble:
    backgroundColor: "{colors.ink-850}"
    textColor: "{colors.ink-50}"
    padding: "10px 14px"
  note-needs-info:
    backgroundColor: "{colors.turmeric-tint}"
    textColor: "{colors.ink-900}"
    rounded: "{rounded.control}"
    padding: "8px 12px"
  error-panel:
    backgroundColor: "{colors.kumkum-tint}"
    textColor: "{colors.ink-900}"
    rounded: "{rounded.control}"
    padding: "12px 14px"
  loom-strip:
    backgroundColor: "{colors.ink-900}"
    textColor: "{colors.ink-200}"
    typography: "{typography.caption}"
    rounded: "{rounded.surface}"
  sampler-cell:
    backgroundColor: "transparent"
    rounded: "{rounded.cell}"
    size: "16px"
  sampler-cell-eligible:
    backgroundColor: "{colors.green}"
  sampler-cell-needs-info:
    backgroundColor: "{colors.turmeric}"
  sampler-cell-not-eligible:
    backgroundColor: "{colors.kumkum}"
---

# Design System: Yojana Mitra

## Overview

**Creative North Star: "Counted Thread on Ilkal Cloth"**

Kasuti is counted-thread embroidery: every stitch sits on the weave, and the back of the cloth matches the front. Yojana Mitra borrows that discipline for a working screen. Every verdict sits on a counted grid and traces back to its quoted official rule. The Ilkal saree supplies the materials: a deep indigo body cloth for the shell (the header and the agent strip), cool undyed cotton for the work ground, and three threads (parrot green, turmeric, kumkum red) that carry state and nothing else.

This is an Operate surface: dense, calm, and read under daylight on a low-end phone or at a cyber-café desktop. Decoration is limited to things that are also structure. The header border is one running stitch in turmeric (8px on, 8px off). The agent graph is laid on an 8px dot weave with gavanti double-running stitches routed along grid axes. Every scheme in the catalog is one cross-stitch cell. There is no imagery, no illustration and no gradient wash; the thread work is the only ornament.

It is visibly not a government site. It carries no emblem, seal, tricolour or portal blue, and it says "Unofficial" in the header at every width. It also refuses the category default for chat, a white chatbot with purple bubbles.

**Key Characteristics:**
- One indigo ramp (hue 266) is the only neutral system; every grey, border and surface comes from it.
- Three thread colours mean qualify, need-to-know and not eligible. They are never used for actions or decoration.
- One face, Anek Kannada, sets Kannada and Latin at matched weights.
- Counted geometry: 8px weave, 4px stitches, square cells, tabular figures.
- Two panes on desktop (conversation and results), switched by tabs on phones.

## Colors

An indigo-dyed cloth with three embroidery threads: one cool ramp for everything structural and three warm-to-green threads for verdicts.

### Primary
- **Ilkal Body Indigo** (ink-900): the shell. It fills the header band and the loom strip, and it is the fill for every primary action (Send, Continue, selected chips, selected phone switch, the active tab underline). Primary actions take the shell's colour so a red thread can never read as a button.
- **Deep Indigo** (ink-950, ink-850, ink-800): the darkest text, the language switch well, the user's message bubble (ink-850) and primary hover (ink-800).

### Secondary (state threads)
- **Parrot Green** (green; green-bright on indigo; green-ink for text on light; green-tint): you qualify. Fills eligible cells and the pass tick on a rule.
- **Turmeric** (turmeric; turmeric-ink for text; turmeric-tint for panels): we need to know. Fills needs-info cells, marks running agents, marks agents that used the model, the header stitch, the focus ring on indigo, the selection highlight, the skip link, the results-count badge on phones, and the flash when a card is jumped to.
- **Kumkum Red** (kumkum; kumkum-bright on indigo; kumkum-ink for text; kumkum-tint): not eligible, closed deadlines, failed agents and error panels.

### Neutral
- **Cotton Ground** (ink-50): the page and chat pane background.
- **Shaded Cotton** (ink-100): the results pane, tab bar and hover fills.
- **Undyed Card** (ink-0): cards, question panels, inputs, chips at rest.
- **Hairline** (ink-200): dividers and card borders. **Control Edge** (ink-300): chip, input and button borders and the running stitches on indigo. **Cell Edge** (ink-500): empty cell borders and pending knots.
- **Quiet Text** (ink-600, ink-700): hints, secondary lines, department names, alternate-language names. ink-600 is the lightest text allowed on a light ground.

### Named Rules
**The One Ramp Rule.** Every neutral comes from the ink ramp at hue 266. No grey, slate or zinc from outside it, and no pure black or white.

**The Thread Means State Rule.** Green, turmeric and kumkum appear only when they carry a verdict or a run state (turmeric also marks focus and highlight on indigo). Actions are indigo. Red is never a button.

**The Bright-on-Indigo Rule.** On the indigo shell use the `-bright` thread variants and turmeric; on cotton use the base fill for cells and the `-ink` variant for text and icons.

## Typography

**Display Font:** Anek Kannada (self-hosted, variable 400 to 700), falling back to Noto Sans Kannada, Tunga, Kedage, then system-ui
**Body Font:** the same face
**Label/Mono Font:** the same face, with `font-variant-numeric: tabular-nums` for counts, dates and money

**Character:** One family covers both scripts so Kannada and English sit at the same weight and colour on the line, and neither reads as a translation of the other. Weights stay between 400 and 650; there is no light or black.

### Hierarchy
- **Display** (650, 24px, 1.25): the greeting title in the conversation. Balanced wrapping.
- **Headline** (650, 20px, 1.3): results panel headings; the Kannada wordmark in the header.
- **Title** (650, 17px, 1.3): scheme names on cards, group headings. Pretty wrapping.
- **Body** (400, 17px, 1.5): conversation text, replies capped at 68ch.
- **Body small** (400, 14px, 1.5): card summaries, rules, document instructions, capped at 66 to 70ch.
- **Label** (500 to 650, 14px): chips, buttons, tabs, legends of question groups (600).
- **Caption** (500 to 600, 12px): Latin-only small print such as rule section heads, deadline captions, loom labels and the English wordmark (0.04em tracking).

### Named Rules
**The Kannada Floor Rule.** Kannada text is never smaller than 13px (0.8125rem) and never set below a 1.5 line height. Its body leading is 1.65. Anything that is 12px in English (loom labels, legends, rule heads, deadline captions, document meta, unverified notes) steps up to 13px in the loom or 14px elsewhere when the page is in Kannada.

**The Matched Weight Rule.** A bilingual pair (wordmark, scheme name with its alternate name) uses the same family; the secondary language drops size and colour, never family.

**The Tabular Rule.** Counts, days left, deadlines, income bands and agent timings use tabular figures, and deadlines are right-aligned on cards.

## Layout

**The 8px count.** The weave is 8px: the loom's dot grid, the header's running stitch (8px on, 8px off) and the main spacing steps (8, 16, 24, 32, 48). Fine adjustments use the 4px half-count (4, 12, 20). Stitches are 4px dash, 4px gap.

**Desktop (above 960px).** A full-height app shell with no page scroll: the indigo header, then two panes. The conversation is on the left (380 to 600px) with its composer pinned at the bottom; the results pane fills the rest, with tabs Schemes, Documents and Your details. Each pane scrolls on its own. Panel content is capped at 780px.

**Tablet and phone (960px and below).** The panes stack into one, and a Chat / Results switch (two equal columns) appears under the header; the Results button carries a turmeric count badge. The long "Unofficial guide · not a government website" tag shortens to "Unofficial". Gutters drop from 24px to 16px.

**Phone (560px and below).** The tag hides and "· Unofficial" moves into the wordmark line, so the unofficial status is never lost. Results tabs become a three-column grid. The sampler stacks its group label above its cells and the cells grow to 20px with 6px gaps. Scheme card headers stack and the deadline moves under the title. Detail lists collapse to one column.

**Small phone (420px and below).** Start over becomes a 36px icon-only button with its label kept for screen readers.

Touch targets are at least 44px for answer chips, the composer and the primary button, and at least 36px for header controls.

## Elevation & Depth

Depth is mostly tonal: the indigo shell sits above the cotton ground, and undyed cards sit above shaded cotton. Only scheme cards carry a shadow, a soft indigo-tinted lift that sets the verdict cards apart from list rows and panels.

### Shadow Vocabulary
- **Card lift** (`0 1px 2px oklch(0.25 0.075 266 / 0.06), 0 6px 16px -6px oklch(0.25 0.075 266 / 0.1)`): scheme cards only.
- **Focus halo** (`0 0 0 3px oklch(0.25 0.075 266 / 0.16)`): text inputs on focus, together with an ink-900 border.
- **Jump flash** (`0 0 0 3px turmeric`, fading over 1600ms): a scheme card reached from a sampler cell.

### Named Rules
**The Tinted Shadow Rule.** Shadows are tinted with the shell indigo, never neutral black, and stay soft. No hard offset shadows.

## Shapes

Gently squared. Controls use a 6px radius, surfaces (cards, the question panel, the sampler, the loom strip) 10px, the unofficial tag 4px, cells 1px in the loom and 2px in the sampler. Knots are 10px squares turned 45 degrees: a diamond, the kasuti motif. The user's message bubble is the one asymmetric shape (10px with a 2px tail corner). Count badges are pills. The wordmark is an 8-turmeric, 4-kumkum, 1-green cross-stitch diamond drawn on a 4px grid.

Borders are 1px hairlines; dashed borders mean "spent" or "nothing yet" (an answered question panel, the empty state, a skipped knot).

## Components

### Buttons
- **Shape:** gently squared (6px).
- **Primary:** indigo fill (ink-900), cotton text, 44px tall, 18px sides, 14px weight-600 label, optional 16px stroke icon trailing. Hover deepens to ink-800; press nudges down 1px; disabled goes to ink-200 with ink-600 text.
- **Line:** undyed fill, ink-300 border, 40px tall. Hover takes the ink-700 border and ink-100 fill. Used for portal links and secondary actions on cards and error panels.
- **Quiet (on the shell):** transparent with an ink-600 border, 36px tall; hover fills ink-850.
- **Link-ish:** an underlined text button (ink-800, 1px underline at 3px offset, 2px on hover) for "Try an example".

### Chips (answer buttons)
- **Style:** undyed fill, ink-300 border, 6px radius, 44px tall, 14px weight 500, left-aligned text that wraps.
- **State:** hover takes ink-600 border and ink-100 fill. Selected inverts to indigo with cotton text and shows a 14px tick. After the question is spent the chips disable at 55% opacity and the selected one stays ink-700.

### Cards / Containers
- **Scheme card:** undyed, 10px radius, ink-200 border, card lift, 18px by 20px padding (16px on phones), 14px internal gap. Header: title, alternate-language name in ink-600, department; deadline at right in tabular figures with days left (turmeric-ink when 14 days or fewer, kumkum-ink when closed). Then benefit, summary, the unverified notice, the rules list, open conditions, and the foot with the official source.
- **Rules list:** set between two hairlines. Each rule is a 20px icon column plus the quoted official text in curly quotes; pass is green-ink, unknown turmeric-ink, fail kumkum-ink, with a 12px "why" line under the quote.
- **Question panel:** undyed, 10px radius, hairline, 16px padding; fieldsets with weight-600 legends. Dashed and transparent once answered.
- **Lists (not eligible, documents, your details):** one undyed 10px container with hairline-separated rows; no per-row shadow.
- **Notes:** turmeric-tint panels with a turmeric-ink icon. **Errors:** kumkum-tint with a faint kumkum-ink border and line-button actions.

### Inputs / Fields
- **Composer:** undyed textarea, ink-300 border, 6px radius, 44px minimum, grows to 168px, 1.45 line height, ink-600 placeholder. Focus: ink-900 border plus the focus halo; no outline.
- **Number input:** same treatment, 9rem wide, tabular figures.
- **Checkbox (documents):** native, 20px, `accent-color` ink-900; a done row strikes through in ink-400.

### Navigation
- **Header band:** ink-900, at least 60px tall, the turmeric running stitch along its bottom edge. Wordmark (Kannada 20px over Latin 12px), the unofficial tag, an EN / ಕನ್ನಡ segmented switch (ink-950 well, selected segment ink-100 with ink-950 text), and Start over. Focus rings on the shell are turmeric.
- **Results tabs:** 48px tall, ink-600 label at rest, selected ink-950 at weight 650 with a 3px indigo underline. Count badges are ink-200 pills in tabular figures.
- **Phone switch:** two equal 40px buttons; selected inverts to indigo.

### The Loom (signature)
Each assistant turn stitches its agent run live inside the message. The strip is an indigo panel (10px radius) on an 8px dot weave (ink at 0.36 lightness). Agents are diamond knots in a six-column grid: intake and planner on the top chain, searchers as rows in the middle, judge through verifier on the bottom chain. Edges are 2px running stitches (4px on, 4px off, ink-300) routed only horizontally and vertically, revealed with a clip-path wipe as events arrive. Knot states: pending ink-500 outline, running turmeric with a pulsing ring, done ink-100, failed kumkum-bright, skipped dashed. A small turmeric dot on a knot means that agent called the model. The check stage is a row of 10px cells per searcher, one per scheme, filled with its verdict thread. After the run the strip folds to one line (agents, time, model calls) and reopens from its toggle.

### The Sampler (signature)
Before and after every answer, the Schemes tab opens with every scheme in the catalog as one counted cell, grouped by department row. Cells are 16px (20px on phones) with an ink-500 edge, 2px radius and 4px gaps. Empty means not checked yet; filled green, turmeric or kumkum gives the verdict; diagonal ink hatching means ruled out. A cell with a verdict is a button: hover or focus names the scheme and clicking jumps to its card with the turmeric flash. A legend sits under a hairline.

### Motion
One easing, `cubic-bezier(0.16, 1, 0.3, 1)`, for all state changes. Control transitions run 140 to 160ms; chevrons and knots 200ms; cells 220ms (they scale in from 0.4); stitches wipe in 260ms. Loom events play at 26ms apart (10ms when more than 30 are queued). The loom folds 600ms after the run ends. The running-knot pulse loops at 900ms. Under `prefers-reduced-motion: reduce`, stitches, cells and knots render without transition or pulse, events are applied without the per-event delay, the loom folds at once, and scrolling jumps instead of smoothing.

## Do's and Don'ts

### Do:
- **Do** take every neutral from the ink ramp (hue 266), from ink-0 to ink-950.
- **Do** keep green, turmeric and kumkum for verdicts and run state; use the `-bright` variants on indigo and the `-ink` variants for text on cotton.
- **Do** make primary actions indigo (ink-900) so red never reads as an action.
- **Do** say "Unofficial" in the header at every width, and show the unverified notice before the rules on every card whose rules are not human-checked.
- **Do** quote the official rule text beside every tick, question mark or cross, and point to the official SSP portal for applying.
- **Do** set both scripts in Anek Kannada; give Kannada at least 13px and a 1.5 line height (1.65 for body).
- **Do** count in 8px with 4px halves, route stitches only along grid axes, and use tabular figures for numbers.
- **Do** keep answer chips and the primary button at least 44px tall.
- **Do** fold the loom once the run is done so the answer leads.

### Don't:
- **Don't** look like a government site: no emblem, seal, Ashoka lion, tricolour, portal blue, or "Government of Karnataka" styling.
- **Don't** build the generic chatbot: no white canvas with purple or blue gradient bubbles, no avatar robot.
- **Don't** bring in greys, slates or blacks from outside the indigo ramp.
- **Don't** use a thread colour for buttons, links or decoration; never a red button.
- **Don't** route stitches diagonally or with curves; they run on the weave.
- **Don't** add a second typeface, light or black weights, or set Kannada below 13px.
- **Don't** use hard offset shadows or neutral black shadows; the only lift is the indigo-tinted card lift.
- **Don't** add pictures, illustrations or gradient washes; the thread work is the only ornament.
- **Don't** invent counts, testimonials or accuracy figures to fill the layout.
