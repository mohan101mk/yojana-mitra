---
version: 1
slug: "web-index-html"
primary_target: "web/index.html"
related_targets: []
---

# Surface: chat and results (web/index.html)

Mode: Operate. A student or parent completes one task: find the scholarships they can claim, and what to do next.

Audience and job: Karnataka students (Class 1 to PhD) and parents, often on a phone in daylight or a cyber-café desktop, often Kannada-first. A second audience, reviewers, watch the agents work.
Task: answer a few questions (typed or tapped), read verdicts with their official rules, collect documents, go to the official portal.
Content: real SSP scheme data from data/schemes, quoted rules in EN and KN, deadlines, documents. No invented claims or numbers.
Constraints: clearly unofficial, no government marks; every extracted rule is unverified by a human and says so; no build step; small payload.

Decided unattended (the owner was away and asked for the whole build): the decision round was not shown; the assigned direction was built. Open to change.

## Grounded directions (ranked by resonance)
1. School exercise notebook with a teacher's red-ink ticks and crosses
2. SSLC/PUC marks card on security-tinted certificate paper
3. Hand-painted bilingual Kannada shop signboards in enamel colour
4. KSRTC bus route boards and ticket slips
5. Channapatna lacquer toys: flat turned colour
6. Kasuti counted-thread embroidery on an Ilkal saree (assigned)
7. Rangoli dot grids drawn at the doorstep

## Direction contract

THESIS: Kasuti is counted thread: every stitch is placed on the weave, and the back of the cloth matches the front. This screen owns that discipline: every verdict is placed on a counted grid and traceable to its official rule. It refuses the category default, a white chatbot with purple bubbles beside a government-blue portal.

OWN-WORLD: The Ilkal saree supplies the palette. The shell is deep indigo body cloth: a header and the agent strip. The work ground is cool undyed cotton: a pale blue-grey from one indigo ramp, the only neutrals. Thread colours do the state jobs: parrot green means you qualify, turmeric means we need to know, kumkum red means not eligible. Primary actions take the shell indigo, so red never reads as an action. One face, Anek Kannada, sets Kannada and Latin at matched weights. Everything snaps to an 8px count.

STORY: The visitor says who the student is, in either language or by tapping answers, and sees schemes sorted into qualify, almost and no. Each scheme shows the quoted rule behind each tick, what is still unknown, the deadline and the documents. Then they leave for the official SSP portal.

FIRST VIEWPORT: The header is an indigo band: the wordmark ಯೋಜನಾ ಮಿತ್ರ / Yojana Mitra, an "Unofficial guide" tag, an EN/ಕನ್ನಡ segmented switch, and Start over. Below it are two panes. The conversation is on the left (about 560px). It opens with a greeting, three starter answer groups (study level, category, income) as large tappable chips, and a composer pinned at the bottom: the primary action. The results pane is on the right, with tabs Schemes / Documents / Your details. Before the first answer, it shows every scheme in the catalog (44 today) as one counted grid of cells, which teaches the coverage. On a phone this becomes a Chat / Results switch under the header.

FORM: The world from rank 6 on my list (kasuti counted-thread grid), seed: c72fe8d8621341e0. Signature move: each turn's agent run is stitched live as a counted-thread graph inside the assistant message. Agents are nodes on the weave grid, and edges are gavanti double-running stitches routed only along grid axes, sewn as events arrive. The check stage is a block of cross-stitch cells, one per scheme, each filled with its verdict thread. After the run, the strip folds to one line (agents, time, model calls) and can be reopened.
Raises:
- From the exposure-record challenger (declined): one tonal ramp is the only neutral system, so no grey comes from outside the indigo ramp.
- From the event-catalog challenger (declined): the check block is a whole-cell grid, where each cell is one scheme, hover names it, and clicking jumps to its card.
- From the j-card challenger (declined): deadlines and days left are right-aligned in tabular figures.
- Metro tiles, the zoo map and the acetate manual were declined: their compositions hurt a working screen's clarity, and their disciplines are already covered by the raises above.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
