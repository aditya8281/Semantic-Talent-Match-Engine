---
name: Semantic Talent Match Engine
description: AI-powered resume-job description matching system
colors:
  primary: "#2563eb"
  primary-hover: "#1d4ed8"
  primary-chip-bg: "#dbeafe"
  primary-chip-text: "#1e40af"
  neutral-page: "#f9fafb"
  neutral-surface: "#ffffff"
  neutral-border: "#e5e7eb"
  neutral-border-strong: "#d1d5db"
  neutral-muted: "#9ca3af"
  neutral-secondary: "#6b7280"
  neutral-body: "#4b5563"
  neutral-label: "#374151"
  neutral-heading: "#1f2938"
  neutral-primary-text: "#111827"
  semantic-high: "#22c55e"
  semantic-high-text: "#15803d"
  semantic-medium: "#eab308"
  semantic-medium-text: "#a16207"
  semantic-low: "#ef4444"
  semantic-low-text: "#b91c1c"
  semantic-error-bg: "#fef2f2"
  semantic-error-border: "#fecaca"
  semantic-error-icon: "#ef4444"
  spinner: "#3b82f6"
typography:
  display:
    fontWeight: 700
    fontSize: "1.5rem"
    lineHeight: 1.2
  title:
    fontWeight: 600
    fontSize: "1.125rem"
    lineHeight: 1.3
  body:
    fontWeight: 400
    fontSize: "0.875rem"
    lineHeight: 1.5
  label:
    fontWeight: 500
    fontSize: "0.75rem"
    textTransform: "uppercase"
    letterSpacing: "0.025em"
rounded:
  md: "8px"
  full: "9999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "#ffffff"
    rounded: "{rounded.md}"
    padding: "12px 24px"
    fontWeight: 500
    fontSize: "0.875rem"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
  button-primary-disabled:
    backgroundColor: "{colors.neutral-border-strong}"
    textColor: "#ffffff"
  card-default:
    backgroundColor: "{colors.neutral-surface}"
    rounded: "{rounded.md}"
    padding: "{spacing.md}"
  textarea:
    borderColor: "{colors.neutral-border-strong}"
    rounded: "{rounded.md}"
    padding: "{spacing.sm}"
    backgroundColor: "{colors.neutral-surface}"
  chip-category:
    backgroundColor: "{colors.primary-chip-bg}"
    textColor: "{colors.primary-chip-text}"
    rounded: "{rounded.full}"
    padding: "4px 8px"
    fontSize: "0.75rem"
    fontWeight: 500
---

# Design System: Semantic Talent Match Engine

## 1. Overview

**Creative North Star: "The Clear Fit"**

Hiring decisions live in the space between a JD and a candidate. The Clear Fit brings that space into focus: honest matching, transparent reasoning, and zero black-box mystery. Every screen is a clean desk where signals stand out and noise recedes. The system rejects the cluttered density of legacy ATS platforms — no packed tables, no gray-on-gray data dumps, no buried information.

Instead, scores are immediate and color-coded. Skills and gaps are surfaced, not hidden behind clicks. The interface earns trust through clarity and speed — a recruiter pastes a JD and, in under a second, sees the best candidates with reasons they can act on.

**Key Characteristics:**
- Professional, clean, uncluttered — the data does the talking
- Honest color-coding: green signals good fit, yellow partial, red mismatch
- Flat surfaces at rest, subtle shadow on interaction — grounded, not floating
- Interactive elements are rounded and tactile; containers are clean and sharp
- Every number and score is contextualized — never just a number

## 2. Colors

The palette is restrained — one blue primary, a full gray neutral scale, and three semantic status colors. No secondary or tertiary accent; the primary is used sparingly and deliberately (buttons, links, category labels). Everything else lives in the neutral scale.

### Primary
- **Signal Blue** (#2563EB / oklch(55% 0.23 265)): Interactive elements — primary button, links, focus rings, spinner. Used on ≤10% of any given screen; its rarity is deliberate.
- **Signal Blue Hover** (#1D4ED8 / oklch(48% 0.21 265)): Button hover state.
- **Chip Sky** (#DBEAFE / oklch(93% 0.03 245)): Job category chip background.
- **Chip Ink** (#1E40AF / oklch(35% 0.18 265)): Job category chip text.

### Neutral
- **Page Surface** (#F9FAFB / oklch(97% 0.005 250)): Page background. The lightest gray — not pure white, not warm.
- **Card Surface** (#FFFFFF): Card, panel, and input backgrounds.
- **Border Line** (#E5E7EB / oklch(93% 0.005 260)): Card borders, progress bar track.
- **Border Strong** (#D1D5DB / oklch(87% 0.01 260)): Input border at rest.
- **Muted Ghost** (#9CA3AF / oklch(70% 0.015 260)): Helper text, character counts, latency display.
- **Secondary Voice** (#6B7280 / oklch(55% 0.015 260)): Description text, loading states, timestamps.
- **Body Text** (#4B5563 / oklch(48% 0.015 260)): General body copy and detail text.
- **Form Label** (#374151 / oklch(38% 0.015 260)): Form and section labels.
- **Section Heading** (#1F2937 / oklch(28% 0.01 260)): Subheadings and result headers.
- **Primary Text** (#111827 / oklch(20% 0.01 260)): Main heading, highest-emphasis text.

### Semantic (Status)
- **Fit High** (#22C55E / oklch(65% 0.2 145)): Score bar fill for strong matches (≥70%).
- **Fit High Text** (#15803D / oklch(45% 0.18 145)): Percentage label for strong matches.
- **Fit Partial** (#EAB308 / oklch(70% 0.18 95)): Score bar fill for partial matches (40–69%).
- **Fit Partial Text** (#A16207 / oklch(50% 0.18 95)): Percentage label for partial matches.
- **Fit Low** (#EF4444 / oklch(55% 0.2 30)): Score bar fill for weak matches (<40%).
- **Fit Low Text** (#B91C1C / oklch(40% 0.2 30)): Percentage label for weak matches.
- **Error Wash** (#FEF2F2 / oklch(95% 0.02 30)): Error alert background.
- **Error Edge** (#FECACA / oklch(88% 0.04 30)): Error alert border.
- **Error Icon** (#EF4444): Alert icon and emphasis.

## 3. Typography

**Body Font:** System UI stack (San Francisco / Segoe UI / Roboto / Helvetica Neue, sans-serif)

No imported fonts, no custom typefaces. The system UI stack renders crisp at every OS, respects system font-size preferences, and carries zero loading cost. This aligns with the "Professional & Trustworthy" personality — reliable, fast-loading, platform-native.

**Character:** Clean and quiet. No decorative weights, no letterpress effects. Hierarchy is expressed through weight (bold/semibold) and size alone — not color, not tracking, not case shifts. The type steps back and lets the data speak.

### Hierarchy
- **Display** (Bold, 1.5rem/24px, 1.2 line-height): Page heading. Used once per page in the header. `text-wrap: balance`.
- **Title** (Semibold, 1.125rem/18px, 1.3 line-height): Section headings (e.g. "Results (10)"). `text-wrap: balance`.
- **Body** (Regular, 0.875rem/14px, 1.5 line-height): General content — skill descriptions, experience text, explanation paragraphs. Line length capped at 65–75ch via `max-w-4xl`.
- **Label** (Medium, 0.75rem/12px): Form labels ("Job Description"), category chips, muted metadata. Smaller and denser — read at a glance, not read in full.
- **Button Label** (Medium, 0.875rem/14px): Button text. Larger than general labels for touch/click targets.

## 4. Elevation

Flat by default. Depth is conveyed through surface color contrast — white cards against a gray-50 page background create immediate hierarchy without shadows. Shadows are reserved for interaction states only.

**The Resting Flat Rule.** Containers sit flat at rest. No shadow unless the user is about to interact with something. The tonal separation between page bg (gray-50) and card (white) is the primary depth signal.

### Shadow Vocabulary
- **Card Rest** (`box-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05)` — Tailwind `shadow-sm`): The ambient shadow on cards at rest. Deliberately subtle — just enough to separate card from page.
- **Card Lift** (`box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1)` — Tailwind `shadow-md`): Hover state on cards. Signals interactivity. Transition: `transition-shadow 200ms ease-out`.
- **Focus Ring** (`box-shadow: 0 0 0 2px #2563EB` — Tailwind `ring-2 ring-blue-500`): Focus state on inputs and buttons. Only visible via keyboard navigation (no `:focus` when clicked, always visible on `:focus-visible`).

## 5. Components

### Buttons
- **Shape:** Gently rounded (8px radius).
- **Primary Background:** Signal Blue (#2563EB) → Hover: Signal Blue Hover (#1D4ED8). No border. White text (#FFFFFF).
- **Padding:** 12px horizontal, 8px vertical.
- **States:**
  - Rest: solid Signal Blue fill
  - Hover: darken to Hover Blue, `transition: background-color 200ms ease-out`
  - Disabled: Border Strong (#D1D5DB) fill, white text, `cursor-not-allowed`. No hover effect.
- **Loading state:** Button text changes to "Searching..." while loading. Button is disabled during loading. No spinner inside button — separate page-level spinner provides loading feedback.

### Textarea / Input
- **Shape:** Gently rounded (8px radius). 1px solid Border Strong (#D1D5DB) at rest.
- **Background:** White. Padding 12px.
- **Focus:** Border becomes transparent, 2px Signal Blue focus ring appears. `transition: outline, box-shadow 200ms ease-out`.
- **Disabled:** Background fades to gray-50, cursor not-allowed.
- **Character count:** Right-aligned below the textarea. Uses Muted Ghost (#9CA3AF) when valid, does not turn red at min-length boundary — the Submit button being disabled is the signal.

### Cards
- **Corner Style:** Gently rounded (8px radius).
- **Background:** White, with 1px Border Line (#E5E7EB) stroke.
- **Shadow Strategy:** `shadow-sm` at rest, `shadow-md` on hover (`transition-shadow 200ms ease-out`).
- **Internal Padding:** 16px (spacing.md).
- **Layout:** Grid of 2 columns at `md:` breakpoint, single column below. Cards are uniform height — content dictates vertical spacing within.

### Chips / Tags
- **Style:** Pill shape (rounded-full). Light Chip Sky background (#DBEAFE), Chip Ink text (#1E40AF).
- **Padding:** 4px/8px — snug around the text.
- **Usage:** Job category badge only (top-left of ResultCard). Not interactive — purely informational.

### Progress Bar
- **Track:** 12px height (h-3), rounded-full, Border Line (#E5E7EB) background.
- **Fill:** Dynamic width in %, rounded-full. Color coded: Green (≥70%), Yellow (40-69%), Red (<40%).
- **Label:** Bold percentage text to the right of the bar, same color as fill.
- **Animation:** `transition: width 500ms ease-out` on fill width change.

### Error Message
- **Style:** Alert banner with 1px Semantic Error Border (#FECACA) on Error Wash (#FEF2F2) background. Rounded corners (8px).
- **Layout:** Flex row — red exclamation icon, message text, optional "Dismiss" button right-aligned.
- **Content:** Body text in Fit Low Text (#B91C1C). Dismiss link in Error Icon (#EF4444), darkens to Fit Low Text on hover.
- **Live region:** Parent container uses `role="alert"` so screen readers announce immediately.

### Spinner
- **Style:** 32px circle, 4px border. Border: Spinner (#3B82F6). Top side: transparent. Creates a spinning quarter-ring.
- **Label:** "Searching..." text to the right in Secondary Voice (#6B7280).
- **Layout:** Centered in the content area with vertical padding 48px top/bottom.
- **Accessibility:** Container uses `role="status"` and `aria-live="polite"`.

## 6. Do's and Don'ts

### Do:
- **Do** use Signal Blue sparingly — buttons, links, focus rings. Its rarity is its power.
- **Do** use semantic color to communicate match quality at a glance — green for good, yellow for partial, red for weak.
- **Do** keep cards flat at rest with only a whisper shadow; save lift for hover feedback.
- **Do** wrap result cards in a 2-column grid so multiple candidates are visible without scrolling.
- **Do** explain *why* behind every match score — the explanation panel is the trust mechanism.
- **Do** use system font stack exclusively — no web fonts, no loading delay.
- **Do** provide character count feedback and disable the submit button until minimum length is met.
- **Do** announce errors and loading states via `role="alert"`, `role="status"`, and `aria-live` regions.
- **Do** show latency — users should know the system is working and how fast.

### Don't:
- **Don't** recreate legacy ATS density — no packed tables, no gray-on-gray data dumps, no buried information behind scrollable iframes.
- **Don't** use shadows as the primary depth signal — tonal surface separation comes first.
- **Don't** use gradient text, glassmorphism, or decorative blurs. The data is the decoration.
- **Don't** use border-left or border-right stripes as card accents — use full borders or background tint.
- **Don't** put numbered section markers or uppercase tracked eyebrows over every section.
- **Don't** use more than one column of cards on mobile; the single-stack ensures readability of scores and explanation text.
- **Don't** let text overflow — test heading copy at every breakpoint; long job titles in the heading should wrap cleanly.
- **Don't** gate content behind reveal animations — transitions should enhance an already-visible default state.
- **Don't** use animations without `prefers-reduced-motion: reduce` alternatives.
- **Don't** nest cards — each result card is a top-level container. No card-in-card patterns.
