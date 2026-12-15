# DocuMind design direction

Adapted from https://github.com/voltagent/awesome-design-md/tree/main/design-md/claude.
Downloaded reference: docs/design/claude/DESIGN.md; MIT license: docs/design/LICENSE.
This is a design reference, not an installed Codex skill or official Anthropic guidance.

## Current visual system

Use a warm ivory canvas (#faf8f2), deep purple text (#272341), and violet actions
(#6046bc). Coral, gold and mint distinguish files, translations and maps.
Pair the daytime study scene on the dashboard with the night scene on sign-in.
Keep display lettering expressive, body text at 16px or larger, and instructions short.

The workspace fills the available viewport beside the rail. Keep primary tools at
the top, utilities at the bottom, and keyboard focus visible. Retain the same
dashboard when opening a saved document. Stack panels on narrow screens, check
the document tabs and popovers, and honor reduced motion.

Shared styles live in ui_theme.css. studio.css covers the rail, dashboard and
reader. library_studio.css and account_studio.css are scoped by page.
profile_design.py loads profile_studio.css and the member card artwork only
when the profile editor is open. Sign-in and the bookshelf are embedded
components with their own styles.
