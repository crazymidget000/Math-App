# Math Quest

A turn-based math battle game for kids aged 6–10. Django + Postgres + htmx.
See [`docs/plan.md`](docs/plan.md) for the full build plan.

## Local setup

You need Python 3.12+ and Docker Desktop.

```bash
# 1. Start Postgres (runs in the background, data persists between restarts)
docker compose up -d

# 2. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Config: copy the example and set SECRET_KEY to any long random string
cp .env.example .env

# 4. Database tables, an admin user, and run
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://localhost:8000.

## Checks (same as CI)

```bash
ruff check .
ruff format --check .
pytest
```

Tests run against the Docker Postgres, so it must be up (`docker compose up -d`).
Stop it with `docker compose down`; add `-v` to also wipe the data.

GitHub Actions runs those same commands on every pull request and every push to `main`
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)), with a Postgres 17 service.
Open the **Checks** tab on a PR to see the run. The check GitHub reports and enforces is
named **`ci`** (workflow `CI`, job `ci`). A red `ci` job means lint or tests failed; it
does not deploy staging or production, and the `main` branch policy rejects the merge.

Merging to `main` requires that `ci` check to be green. The team still reviews every PR
before merge, but GitHub does not yet require an approving review (a green PR with no
reviews remains mergeable until the repo owner adds that to the `main` rule). Direct
pushes to `main` are not part of the workflow. **Promote to production** only
fast-forwards the `production` branch, so that job is not blocked by `main` rules.

Repository administrators can still merge with GitHub's admin bypass. That is the
documented exception for emergency recovery; do not use it to land a red `ci` PR.

## Browser tests (Playwright)

`tests/test_e2e.py` drives a real Chromium browser through the A/B test page
(`/f48c8ec`), a full sign-up → Stage 1 battle win (checking that htmx updates the page
without a reload), and an answer with JavaScript turned off. These tests are marked `e2e`.

```bash
# One-time: download the Chromium build Playwright uses (Linux CI adds --with-deps)
playwright install chromium

pytest -m e2e              # only the browser tests
pytest -m "not e2e"        # everything except the browser tests
pytest                     # both

# Same as CI: keep a screenshot and trace for each failed test in test-results/
pytest -m e2e --output test-results --screenshot only-on-failure --tracing retain-on-failure
```

They use Django's `live_server` and the isolated test database (`test_mathquest` on the
Docker Postgres), the same as the other tests, never staging or production. OpenRouter is
blocked in every test. Open a saved trace with `playwright show-trace test-results/<test>/trace.zip`.
In CI, failed runs upload `test-results/` as the `playwright-test-results` artifact.

## Question generator

`apps/game/generator.py` implements the Stage 1–5 monster parameter sets in
[`docs/plan.md`](docs/plan.md), section 6. Pass a monster's `question_params` and
reuse a `random.Random` instance:

```python
from random import Random
from apps.game.generator import generate_question

rng = Random(42)  # Seed for reproducible tests; use Random() during normal play.
question = generate_question({"op": "add", "max_sum": 10}, rng)
# question has prompt, a, b, operation, and answer fields.
```

Ranges and maximums are inclusive. Without explicit operand ranges, operands
start at zero. Subtraction answers are nonnegative. Multiplication uses either a
factor list or two ranges. Division is built backwards from a positive divisor
and a whole-number quotient. Invalid or impossible parameters raise `ValueError`.
The battle service keeps the answer on the server until the player answers and
avoids consecutive duplicate questions.

Stage 5 selects from a configured pool of addition, subtraction, multiplication,
and division parameters. Each generated question records its concrete operation.
The generator tests cover all twenty Stage 1–5 configurations and run with pytest,
or independently without Django, Postgres, or third-party packages:

```bash
python -m unittest discover -s tests -p test_generator.py
```

## Playing Stages 1–5

Run `python manage.py migrate` after updating the code. The game migrations create
Addition Meadow, Subtraction Swamp, Multiplication Mountain, Division Desert, and
Mixed Castle, twenty monsters in all. `python manage.py seed` also fills in Stages 2–5 if they
are missing. Sign up or log in, open `/play/`, and choose **Battle Slime**. Answer
the question and press **Attack!**. Correct answers deal 20 damage (30 within six
seconds); mistakes cost 15 HP, or 20 against the boss. There is no time limit.
Defeating a monster unlocks the next one, and defeating a boss unlocks the next stage.

You can resume an active battle, leave it, or retry after losing. A win awards XP
and coins once per battle; replaying a completed monster is allowed. Each stage's
rewards are 40/50/60/100 XP and 10/15/20/40 coins. A win that crosses `level × 100`
XP levels the hero up and keeps the extra XP. Stage 5 unlocks after the Stage 4 boss;
defeating its Crown Hydra boss completes the quest.

Open `/profile/` while logged in to see your hero, level, XP progress, coins, and
accuracy for each stage. Accuracy includes answered questions across battle outcomes;
unanswered questions do not count, and stages without answers show an empty state.

Battle state is stored on the server. Answer submissions include the question ID
so repeated or stale submissions cannot attack twice. Services lock the player
and battle inside a transaction, and only the owning player can access a battle.
The page works both with htmx updates and ordinary form submissions.

```bash
pytest tests/test_rules.py tests/test_battle.py tests/test_stage_five.py tests/test_profile.py tests/test_battle_concurrency.py
```

The concurrency tests require PostgreSQL; SQLite does not exercise row locks.
`tests/test_battle.py` was restored in Sprint 4, including consecutive-question
and full-stage regression coverage. PR #59 aligns the battle and profile tests
with Stage 5; see [the Sprint 4 report](docs/mgt656/sprints/sprint-4.md) for status.

## Ask the Wizard (Sprint 2)

After a wrong answer, **Ask the Wizard** offers a short explanation for that specific
question. The hint is labelled with the old question while the next question remains
playable. It works with htmx and ordinary form submissions, including after losing a battle.
Hints are saved per question, so repeat requests reuse the result rather than calling AI again.

Run `python manage.py migrate` for the new hint table. Configure `OPENROUTER_API_KEY` and
`OPENROUTER_MODEL` in your local `.env` or the Render service's environment variables.
Choose a model supporting JSON object output. `AI_TIMEOUT_SECONDS` defaults to `8`.
The server calls OpenRouter; neither the key nor raw provider errors are sent to the browser.
Only the question's operands, operation and numeric player answer enter the user prompt.

Missing credentials, provider errors, timeouts, or invalid JSON use a predefined hint.
This means a working fallback alone does **not** verify the real OpenRouter integration.
The response is checked for required fields, allowed strategies, up to four steps and
160-character text bounds. Answer-leak detection, daily limits, and strategy icons are
implemented. `AI_DAILY_HINT_LIMIT` defaults to 10 per player per UTC day; reaching it
skips the provider call and displays a resting-wizard message. Leakage checks do not
guarantee detection of every possible paraphrase.

```bash
pytest tests/test_tutor.py tests/test_tutor_concurrency.py
```

These tests mock OpenRouter and never spend API credits. To verify on staging after deployment:
log in, enter a battle, submit a wrong answer, then select **Ask the Wizard**. Confirm its
question label matches the wrong question and answering the next question still works.
Check once with the configured model and once with credentials absent in a local environment
to exercise the fallback; do not remove shared staging credentials just for this check.
For the real-model check, use a fresh wrong question and verify its saved `HintRequest.status`
is `ok`, together with the expected OpenRouter activity. A previously cached fallback stays
cached after credentials change, and displayed hint text alone is not proof of a provider call.

## Staging (Render)

Web service settings:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt && python manage.py collectstatic --noinput` |
| Start command | `python manage.py migrate --noinput && python manage.py seed && gunicorn mathquest.wsgi --bind 0.0.0.0:$PORT` |
| Auto-deploy | On, from `main` |

Environment variables: `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL` (Neon staging connection
string), `SEED_GRADER_PASSWORD`, `SEED_ADMIN_PASSWORD`.

`python manage.py seed` creates or updates the `grader` (fresh player), `grader-pro` (level 5,
Stages 1–4 already cleared), and `admin` (staff + superuser) accounts. `grader` and
`grader-pro` share `SEED_GRADER_PASSWORD`. It is safe to run on every deploy: it never
duplicates accounts or demo victories, keeps existing player progress, and only changes a
password when the environment variable changes. Render's own hostname is added to `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
automatically; set those two variables only for extra custom domains. The Python version
comes from `.python-version`.

## Production

Production is a second Render web service, `mathquest-production`, with its own database (the
Neon `production` branch). It deploys from the git branch **`production`**, never from `main`,
and its auto-deploy is off. Nobody pushes to `production` by hand.

| | Staging | Production |
|---|---|---|
| Render service | `mathquest-staging` | `mathquest-production` |
| Git branch | `main` | `production` |
| Neon branch (`DATABASE_URL`) | `staging` | `production` |
| How it deploys | after merging to `main` | "Promote to production" workflow |

Settings are the same as staging (build command, start command, variable names), except:
`DATABASE_URL` is the Neon **production** connection string, `SECRET_KEY` is different, and
auto-deploy is off. `SEED_GRADER_PASSWORD` and `SEED_ADMIN_PASSWORD` match staging, so the
grader accounts work on both.

### Promoting to production

1. Check the change works on staging first.
2. On GitHub, open **Actions → Promote to production → Run workflow**, type `promote`, and run it.
3. The workflow ([`.github/workflows/promote.yml`](.github/workflows/promote.yml)) fast-forwards
   `production` to the current `main`, then calls Render's deploy hook. The run summary shows
   which commit was promoted and by whom.
4. Watch the deploy in Render, then check the production site.

The workflow refuses to run if `production` has commits that aren't on `main`. It needs the
repository secret `RENDER_PRODUCTION_DEPLOY_HOOK` (Render: service **Settings → Deploy Hook**).

### A/B test and production freeze

The public experiment is at `/f48c8ec`: it lists the team's course nicknames, has no pop-ups,
and contains exactly one `<button id="abtest">` whose text is `kudos` or `thanks`. Live JSON
is at `/f48c8ec/stats` and includes `preferred`. Nicknames come from `AB_TEST_TEAM_NICKNAMES`
(default: the five names in `docs/mgt656/team.yaml`). Our own test visits count as impressions
and clicks, so production stats must start at zero for the graded bot run.

Reset **production only**, immediately before the announced window, from a one-off shell on
the production Render service. Do not put this on the start command, and do not run it on
staging as part of ordinary deploys:

```bash
python manage.py reset_ab --yes
```

Without `--yes` the command refuses and changes nothing. It deletes only `ABVisitor` rows;
accounts and game progress stay put. After a reset, `/f48c8ec` still assigns a persistent
variant and `/f48c8ec/stats` reads `0` until new visits arrive.

**During the window:** do not promote, do not change production environment variables, do not
reset the production database, and do not run `reset_ab`. Staging can still deploy from
`main`. After the window, read production `/f48c8ec/stats`, then resume deploys.

## Project layout

```
mathquest/      Django config: settings, URLs, WSGI entry point
apps/           All feature code, one folder per feature
  accounts/       sign-up, login, Player profile, hero choice
  game/           question generator, battle rules, playable Stages 1–5
  tutor/          AI tutor "Ask the Wizard" (Sprint 2+)
  abtest/         A/B test page (S1-5)
templates/      HTML pages, one subfolder per app
static/         CSS, JS, images; css/theme.css holds every color and font
tests/          pytest tests
docs/           plan.md (the build plan) and course docs
```

Root files are tool config: `manage.py` (Django commands), `requirements.txt`,
`pyproject.toml` (ruff + pytest), `docker-compose.yml` (local Postgres), `.env.example`,
`.python-version` (used by Render).
