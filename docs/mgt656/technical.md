# Technical challenges and testing strategy

Sprint 3 source reviewed: `d14d8c0`. Our focus is three technical challenges: live battles, CI/CD, and structured AI hints with usage limits. Implementation is merged; deployed acceptance and branch-protection settings still need confirmation.

## Live battles with htmx

[PR #35](https://github.com/crazymidget000/Math-App/pull/35) tests and extends the existing battle flow: `apps/game/views.py` and `templates/game/_battle_state.html` update HP and questions without a full reload; ordinary form POSTs redirect when JavaScript is disabled. Ownership checks, validated input, and transactional question IDs prevent unauthorized or duplicate attacks.

**See it:** on staging, start a battle from `/play/`, answer correctly and incorrectly, then repeat with JavaScript disabled. `tests/test_battle_htmx.py` checks both server response paths; actual browser swaps still require manual QA.

## CI and deliberate production deployment

[PR #30](https://github.com/crazymidget000/Math-App/pull/30) adds `.github/workflows/ci.yml`: Ruff and pytest run with PostgreSQL on every PR and push to `main`; failures fail the job. The README documents staging auto-deployment from `main`; `.github/workflows/promote.yml` ([PR #20](https://github.com/crazymidget000/Math-App/pull/20), delivered in Sprint 2) manually advances `production` and calls Render's deploy hook.

**See it:** inspect PR Checks and Actions; after staging QA, use **Promote to production** and verify the completed deployment in Render. Missing confirmation/configuration, branch divergence, and hook HTTP errors fail promotion. The workflow does not verify deployment readiness or roll back automatically; required CI merge protection and live hosting configuration remain to be confirmed.

## Structured AI hints and per-user limits

[PR #36](https://github.com/crazymidget000/Math-App/pull/36) completes `apps/tutor/client.py`, `validate.py`, `services.py`, `models.py`, and `templates/tutor/_hint.html`: validated JSON supplies up to four short steps and a fixed strategy that drives the icon. Prompts contain only server-owned math data; malformed responses, detected answer leaks, timeouts, or HTTP errors produce canned hints. Stored hints are reused, and `AI_DAILY_HINT_LIMIT` limits daily requests per player using database locks; reaching it skips OpenRouter, logs `limit_reached`, and displays the resting-wizard message.

**See it:** after a wrong answer on staging, request a hint and repeat to check reuse. Verify saved status `ok` and provider activity to distinguish a real response from fallback; test the quota in an isolated environment. Real-provider staging evidence is still pending. Answer-leak checks cover digit boundaries and spelled-out numbers, not every possible paraphrase.

## Testing strategy

| Level | What we test and where |
|---|---|
| Unit | Seeded arithmetic generation across sixteen monster configurations, nonnegative subtraction, and whole-number division (`tests/test_generator.py`); damage, timing, and XP carry-over (`tests/test_rules.py`); JSON validation and answer-leak cases (`tests/test_tutor.py`). |
| Django integration | Accounts, map unlocks, seed idempotency, and battle partial/redirect responses (`tests/test_accounts.py`, `test_world_map.py`, `test_seed.py`, `test_battle_htmx.py`). Tutor tests cover valid/invalid output, missing keys, timeout/HTTP errors, limits, repeated requests, and strategy icons. `tests/test_abtest.py` checks persistent variants and single-count impressions/clicks. |
| PostgreSQL concurrency | Once-only battle rewards and serialized hint/quota requests (`tests/test_battle_concurrency.py`, `test_tutor_concurrency.py`). PostgreSQL is necessary to exercise row locks. |

**Mocks:** `tests/conftest.py` blocks unmocked OpenRouter calls; provider tests supply fake responses. This keeps tests deterministic and avoids API charges. Run `ruff check .`, `ruff format --check .`, and `pytest -q` with local PostgreSQL available. Gina reported CI passing on PR #35; this documentation update did not rerun the suite.

**Not yet covered:** Playwright is planned but not implemented, so browser DOM swaps and full journeys require manual testing. Phone layout, live deployments, and real-model wording require manual QA because server-side tests and provider mocks cannot establish those outcomes. PR #35 removed `tests/test_battle.py`; restore its missing regression scenarios, including consecutive-question repetition and full-stage battle flows. XP and division unit tests remain, but do not replace these integration checks.

Playwright remains a future extension listed in the build plan, not a completed fourth challenge. Before submission, record fresh-account staging/production QA, real-provider evidence, and branch-protection confirmation; screenshots belong in `docs/mgt656/sprints/img/`.
