# LAUNCH REVIEW (Opus, after the Sonnet docs pass) — Lukáš 12. 12.
Same rules as TASK.md: separate clone, docs only, only `docs/launch/*`, `git pull --rebase` before push. Lukáš is asleep — do not wait for him.
1. Read TASK.md and every file in docs/launch/. If a file from TASK.md is missing or clearly unfinished → write it.
2. **Fact check** every claim: (a) about our app → verify in code (touch.js, main.js, sw.js, Makefile) / STATUS / BACKLOG / INVENTURA; wrong → fix; (b) about other sites (community rules, trademark policy, itch rules) → re-open the cited URL (WebFetch) and confirm; unverifiable → remove or mark "TODO: ověřit". No invented numbers (audience sizes only if a source shows them).
3. **Trademark**: re-read Blender Foundation logo/trademark policy yourself; make sure proposed names, page text and icons comply; state clearly in STRATEGIE what is allowed.
4. **Honesty**: positioning vs -=S=- native iPad port and vs desktop Blender must be fair; limitations listed (no audio, no Cycles on iPad, Safari quirks, RAM ~2 GB, beta).
5. Tighten: Czech docs short bullets for Lukáš (ADHD/dyslexia-friendly: short lines, no walls of text); English user guide clear and scannable.
6. Write `docs/launch/REVIEW.md` (Czech): what you changed and why (list), what Sonnet got wrong, and **"Rozhodni ty"**: max 5 concrete decisions for Lukáš (name pick, launch date, channels for soft launch, feedback form link, who records video), each with your recommendation.
7. Commit + push, create `out/.launch_review_done`, stop.
