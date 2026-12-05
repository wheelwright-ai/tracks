# Design review need: Tracks

Verdict: needed

Judged from our own pages, read in this worktree (not run in a browser, no screenshots taken).

## Pages found
- `viewer/index.html` with `viewer/styles.css` (453 lines) and `viewer/app.js` (952 lines): the Track Viewer and Navigator. It is the only page the repo tracks (`git ls-files` finds no other .html/.css/.tsx/.jsx/.vue/.svelte). `serve.py` serves it, and README step 5 ("Look at it") sends new users straight to it.

## Why a review is needed
- The viewer is the first thing a new user sees after validating a Track, so the owner's new UI bar applies directly.
- It has a hand-made visual identity: a custom palette (paper, brick, gold, forest), a hero block, panels, mode tags and a drop overlay. Whether it looks good and reads clearly is a judgement call that no test covers.
- Accessibility looks thin. `index.html` has zero `aria-` or `alt=` attributes, and `styles.css` has no `:focus` rules and no `prefers-*` queries, so keyboard and screen-reader use is unverified.
- Responsive support is only two breakpoints (1120px and 720px). Nothing shows they were checked.
- The fonts "IBM Plex Sans" and "Space Grotesk" are named but never loaded (no @font-face, no font link), so most machines show the fallback `sans-serif`.

## What the review should cover
1. Screenshots at desktop and phone widths, with a sample Track loaded and with nothing loaded.
2. Keyboard-only use and focus visibility.
3. Contrast of ink-soft text on the paper background.
4. Font loading.

## Limits
- This is a static reading of the files. Nothing was rendered, so the points above are suspicions to confirm, not findings.
