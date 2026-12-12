# Sprint 3 Report: More Stages and the AI Tutor

## Sprint goal

Build on the first playable game by adding Stages 2–4, completing the AI tutor and daily hint limit, and testing live battle updates. Finish the CI work carried forward from Sprint 2.

## What shipped

- Stages 2–4: subtraction, multiplication, and whole-number division, with sixteen monsters across four stages and repeatable seed data ([Issue #31](https://github.com/crazymidget000/Math-App/issues/31), [PR #33](https://github.com/crazymidget000/Math-App/pull/33)).
- Progression: level-up feedback, XP carry-over, and stage unlocks ([Issue #32](https://github.com/crazymidget000/Math-App/issues/32), [PR #33](https://github.com/crazymidget000/Math-App/pull/33)).
- Live battles: tests for htmx updates and ordinary form submissions, plus a fix to the post-win replay link ([Issue #34](https://github.com/crazymidget000/Math-App/issues/34), [PR #35](https://github.com/crazymidget000/Math-App/pull/35)).
- AI tutor: answer-leak checks, strategy icons, cached hints, and a daily limit with a friendly fallback message ([PR #36](https://github.com/crazymidget000/Math-App/pull/36)).
- CI: Ruff and pytest with PostgreSQL on every pull request and push to `main` ([Issue #17](https://github.com/crazymidget000/Math-App/issues/17), [PR #30](https://github.com/crazymidget000/Math-App/pull/30)).

## What currently works on staging

Staging URL: https://mathquest-staging.onrender.com/

Production URL: https://math-app-oyy0.onrender.com/

The changes merged into `main` extend the game through division, show level-up feedback, and add the tutor's daily limit. Staging is configured to deploy from `main`; fresh-account checks of these changes and a real OpenRouter hint still need confirmation. A canned hint alone does not confirm that the provider is working. Production promotion remains a separate manual step.

Login details belong in the assignment submission, not in this repository.

## Testing

The current tests cover arithmetic generation, XP rules, seed idempotency, battle responses with and without htmx, and AI validation, fallback, caching, and limits. OpenRouter is mocked in automated tests. Gina reported that PR #35 passed CI. The testing strategy and remaining coverage gaps are documented in [technical.md](../technical.md).

## Working with AI agents

While preparing this report, the coding agent found that the htmx PR removed an older battle test file without retaining every scenario. We corrected the documentation's coverage claims and identified the missing tests for restoration. This showed why we need to review the final merged test suite rather than rely on an earlier implementation summary; restoring those tests remains follow-up work.

## Team contributions

- Jung Tae: Stages 2–4 and progression.
- Gina: htmx battle tests and replay-link fix.
- Shixuan: AI tutor validation and daily limit.
- Phuong: CI workflow.
- Allison: Sprint 3 report and technical documentation.

## Backlog changes for Sprint 4

- Carry forward Playwright browser tests, CC0 art, and phone-width layout checks.
- Restore missing battle regression tests.
- Continue planned work on Stage 5, the profile page, and the advanced grader account.
- Confirm branch protection and deployed acceptance before closing the relevant stories; move any unfinished work to Sprint 4.
