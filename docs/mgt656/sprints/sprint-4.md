# Sprint 4: Final Stage, Profiles, and Browser Tests

## Sprint goal

Complete the five-stage game, add player profiles and CC0 art, extend browser testing, and prepare grader access and the production A/B run.

## What shipped

Merged into `main` through `7dd2b6b`:

- Mixed-operation Stage 5, Crown Hydra, repeatable seed content, and progression tests ([#38](https://github.com/crazymidget000/Math-App/issues/38), [PR #55](https://github.com/crazymidget000/Math-App/pull/55)); profile with hero, level, XP, coins, and stage accuracy ([#39](https://github.com/crazymidget000/Math-App/issues/39), [PR #56](https://github.com/crazymidget000/Math-App/pull/56)).
- CC0 art with credits and emoji fallback ([#45](https://github.com/crazymidget000/Math-App/issues/45), [PR #58](https://github.com/crazymidget000/Math-App/pull/58)); restored consecutive-question and full-stage regressions ([#46](https://github.com/crazymidget000/Math-App/issues/46), [PR #57](https://github.com/crazymidget000/Math-App/pull/57)).
- Playwright signup-to-victory and A/B journeys in CI ([#40](https://github.com/crazymidget000/Math-App/issues/40), [PR #54](https://github.com/crazymidget000/Math-App/pull/54)).
- Idempotent grader-pro setup ([#41](https://github.com/crazymidget000/Math-App/issues/41), [PR #50](https://github.com/crazymidget000/Math-App/pull/50)), guarded A/B reset ([#42](https://github.com/crazymidget000/Math-App/issues/42), [PR #51](https://github.com/crazymidget000/Math-App/pull/51)), and documented required CI check ([#47](https://github.com/crazymidget000/Math-App/issues/47), [PR #53](https://github.com/crazymidget000/Math-App/pull/53)).

## What works on staging and production now

Allison completed manual game and A/B acceptance testing on [staging](https://mathquest-staging.onrender.com/) and [production](https://math-app-oyy0.onrender.com/) and confirmed that the final version worked after the Stage 5 correction described below. Checks covered progression through Stage 5, profile, layout, hints, battle rewards, art, and emoji fallback. Defeating Crown Hydra displays the final completion message.

Both A/B pages display the team nicknames and experiment button. The observed stats correctly select `thanks` on production (264/357 versus 28/362) and `kudos` on staging (1/6 versus 1/8), using clicks divided by impressions. These observations do not establish the final graded bot result. Provider logs were not part of the hint UI check.

## Working with AI agents

During manual testing, Allison found that Stage 5 was missing from the playable game. She reported it to JT, who returned to the AI coding agent and had it revise the code. Allison then retested the game and confirmed that Stage 5 was playable through the Crown Hydra victory. This showed why we need to play through the deployed app and give the agent concrete feedback rather than assume generated code meets every requirement.

## Backlog changes toward final submission

Sprint 4 is the final sprint. The test conflicts are fixed, and manual staging/production QA is complete. This documentation delivery completes [#44](https://github.com/crazymidget000/Math-App/issues/44): the Sprint 4 report, technical documentation, README updates, and QA screenshots are ready; the documentation PR will close the issue on merge. [#43](https://github.com/crazymidget000/Math-App/issues/43) remains open and is assigned to Phuong to handle the production A/B reset before the announced bot window and maintain the production freeze during it. A [project retrospective](../retrospective.md) is drafted for final submission; course submission remains a separate task. See [technical.md](../technical.md) for automated-test coverage and verification limits.

## Screenshots

Allison's QA captures: [hint](img/sprint-4-wizard-hint.png), [battle victory](img/sprint-4-battle-victory.png), [level 4 map](img/sprint-4-map-level-4.png), [level 5 map](img/sprint-4-map-level-5.png), [final boss victory](img/sprint-4-final-boss-victory.png), [mobile map](img/sprint-4-mobile-map.png), [mobile battle](img/sprint-4-mobile-battle.png), [A/B pages](img/sprint-4-ab-pages.png), and [A/B stats](img/sprint-4-ab-stats.png). The A/B captures show production above staging.
