# Backend commands. Run them from the top folder, for example `make api-test`.
# Everything runs inside Docker, so you do not need Python or Postgres.

SHELL := /bin/bash
MAKEFLAGS += --no-print-directory

ROOT := ../..
export BLURT_USER := $(shell id -u):$(shell id -g)

COMPOSE := docker compose --project-directory $(ROOT) -f $(ROOT)/compose.yaml
# Same, without the Docker progress lines
QUIET := docker compose --progress quiet --project-directory $(ROOT) -f $(ROOT)/compose.yaml
TOOL := $(QUIET) run --rm --no-deps check
CLIENT := $(ROOT)/packages/api-client
SAMPLE_RECAPS := $(abspath $(ROOT)/packages/sample-recaps)

.PHONY: api-setup api-dev api-real api-fake api-try api-samples api-recap-samples api-blurt-samples api-progress-samples api-story-samples api-check-samples api-many-people \
	api-sample-words api-sample-sound sample-recaps api-check api-lint api-fix api-test api-add api-lock \
	api-build api-client \
	look-at-reports server-reports look-at-ideas server-ideas dashboard dashboard-here deploy deploy-api deploy-app undo-app server-let-in server-keep-out server-setup server-logs server-status server-db server-backup server-test-restore server-reset-limits reset-limits \
	db-up db-down db-migrate db-migration db-shell db-fill-books

##@ Backend
api-setup: ## Build the backend image and prepare the database
	@$(COMPOSE) build api
	@$(MAKE) db-migrate

api-dev: ## Start the database and backend. Reloads when code changes
	@$(QUIET) build api
	@$(MAKE) db-migrate
	@$(COMPOSE) up --detach --wait api || \
		{ $(COMPOSE) logs --tail 30 api; echo "The backend did not start. See docs/troubleshooting.md"; exit 1; }
	@address=$$($(COMPOSE) port api 8000 | sed 's/0\.0\.0\.0/127.0.0.1/'); \
		echo; \
		echo "The backend is running:"; \
		echo "  Health check   http://$$address/health"; \
		echo "  Try the API    http://$$address/docs"; \
		echo "See what it says: make logs    Stop it: make stop"; \
		if [ "$$SARVAM_MODE" = real ]; then \
			echo "It uses the REAL Sarvam, which costs credits. Go back to the fake: make dev"; \
		else \
			echo "It uses a fake Sarvam with ready-made answers, so it is free."; \
			if [ "$${FAKE_SARVAM:-speech}" != speech ]; then \
				echo "The fake now pretends: $$FAKE_SARVAM. Go back to normal: make dev"; \
			fi; \
		fi

api-real: ## Start the backend with the real Sarvam. Uses credits
	@SARVAM_MODE=real $(MAKE) api-dev

api-fake: ## See what happens when Sarvam fails: make api-fake answer=busy
	@case "$(answer)" in \
		silence|busy|slow|unreachable|no_credits|no_takeaways) FAKE_SARVAM=$(answer) $(MAKE) api-dev;; \
		*) echo "Say how: make api-fake answer=silence, busy, slow, unreachable, no_credits or no_takeaways"; exit 1;; \
	esac

# In the root Makefile's list, so it needs no "##" here
dashboard:
	@if [ "$(on)" = live ]; then scripts/server.sh dashboard; else $(MAKE) dashboard-here; fi

dashboard-here:
	@cd $(ROOT) && scripts/config.sh dashboard
	@$(QUIET) build api
	@$(MAKE) db-migrate
	@$(QUIET) --profile dashboard up --detach --wait dashboard || \
		{ $(QUIET) --profile dashboard logs --tail 30 dashboard-login dashboard; exit 1; }
	@address=http://$$($(QUIET) --profile dashboard port dashboard 3000 | sed 's/127\.0\.0\.1/localhost/'); \
		echo; \
		echo "The dashboard is running. Only this laptop can open it:"; \
		echo "  Your own numbers   $$address/d/blurt?kiosk"; \
		echo "  Made-up numbers    $$address/d/blurt?kiosk&var-source=sample"; \
		echo "Stop it: make stop"; \
		{ open "$$address/d/blurt?kiosk" || xdg-open "$$address/d/blurt?kiosk"; } > /dev/null 2>&1 || true

api-try: ## Send real requests and check the answers. on=live file=... show=yes
	@ON="$(on)" FILE="$(file)" SHOW="$(show)" scripts/try.sh

api-samples: ## Try our prompts on made-up samples. Uses credits, so it asks first. [only=typed, long or who]
	@read -r -p "This sends $(if $(only),up to 50,about 105) short texts to the REAL Sarvam, for less than $(if $(only),1 rupee,2 rupees). Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real api python -m scripts.samples $(only)

api-recap-samples: ## Write recaps of made-up journals. Uses credits, so it asks first. [only=whole or session]
	@read -r -p "This sends $(if $(only),4,about 25) made-up journals to the REAL Sarvam, for less than 1 rupee. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real api python -m scripts.recap_samples $(only)

api-blurt-samples: ## Try the check of blurts on made-up ones. Uses credits, so it asks first. [skip=63]
	@read -r -p "This sends up to 90 made-up blurts to the REAL Sarvam, for less than 1 rupee, in up to 5 minutes. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real --env SKIP="$(skip)" api python -m scripts.blurt_samples

api-progress-samples: ## Try if we hear how far people are in a book. Uses credits, so it asks first. [only=hi-IN or hard]
	@read -r -p "This sends about 85 made-up sentences to the REAL Sarvam, for less than 1 rupee, in 4 minutes. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real api python -m scripts.progress_samples $(only)

api-story-samples: ## Try if we find how far people are from the story. Uses credits, so it asks first
	@read -r -p "This sends about 240 made-up entries to the REAL Sarvam, for about 2 rupees, in 16 minutes. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real api python -m scripts.story_samples

api-check-samples: ## Try the check with the book on made-up entries. Uses credits, so it asks first
	@read -r -p "This sends about 80 made-up entries to the REAL Sarvam, for less than 1 rupee, in 4 minutes. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real api python -m scripts.check_samples

api-many-people: ## Pretend that thousands have the window of blurts open. Free, about 1 minute
	@$(QUIET) build --quiet check
	@$(QUIET) run --rm check sh -c 'alembic upgrade head > /dev/null 2>&1 && python -m scripts.many_people'; \
		result=$$?; $(QUIET) rm --stop --force postgres-test > /dev/null 2>&1; exit $$result

api-sample-words: ## Write the sample book's recaps. Uses credits, so it asks first. [language=hi-IN]
	@read -r -p "This writes $(or $(language),every missing) sample recap with the REAL Sarvam, for less than 1 rupee. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(MAKE) sample-recaps step=words

api-sample-sound: ## Speak the sample book's recaps. Uses credits, so it asks first. [language=hi-IN]
	@read -r -p "This speaks $(or $(language),every missing) sample recap with the REAL Sarvam, for about 80 paise each. Go on? [y/N] " answer; \
		[ "$$answer" = y ] || { echo "Nothing was sent."; exit 1; }
	@$(MAKE) sample-recaps step=sound

sample-recaps:
	@$(QUIET) build api
	@$(QUIET) run --rm --no-deps --env SARVAM_MODE=real --volume "$(SAMPLE_RECAPS):/sample-recaps" api \
		python -m scripts.sample_recaps $(step) /sample-recaps $(if $(language),--language "$(language)")

reset-limits: ## Start today's limits again on your laptop: make reset-limits [reader=ID]
	@$(COMPOSE) exec api python -m app.reset_limits $(if $(reader),--reader "$(reader)")

look-at-reports: ## See the blurts that people reported on your laptop, and remove or keep them
	@$(COMPOSE) exec api python -m app.look_at_reports

look-at-ideas: ## See the ideas of books that wrote themselves on your laptop, and remove wrong ones
	@$(COMPOSE) exec api python -m app.look_at_ideas

api-check: api-lint api-test ## Backend style, types and tests

api-lint: ## Backend style and types only
	@$(QUIET) build --quiet check
	@$(TOOL) sh -c 'ruff format --check . && ruff check . && mypy'

api-fix: ## Fix backend style automatically
	@$(QUIET) build --quiet check
	@$(TOOL) sh -c 'ruff check --fix . ; ruff format .'

api-test: ## Backend tests. Free, and works offline
	@$(QUIET) build --quiet check
	@$(QUIET) run --rm check pytest; result=$$?; \
		$(QUIET) rm --stop --force postgres-test > /dev/null 2>&1; exit $$result

api-add: ## Add a Python library: make api-add name=httpx
	@test -n "$(name)" || { echo "Say which one: make api-add name=httpx"; exit 1; }
	@$(TOOL) uv add --no-sync "$(name)"
	@$(QUIET) build --quiet api

api-lock: ## Refresh uv.lock after editing pyproject.toml by hand
	@$(COMPOSE) run --rm --no-deps check uv lock

api-build: ## Build the image the live server uses
	@docker build --target prod --tag blurt-api:prod .

api-client: ## Generate the app's TypeScript client from the API
	@$(QUIET) build --quiet check
	@$(TOOL) python -m app.export_openapi > $(CLIENT)/openapi.json.new
	@mv $(CLIENT)/openapi.json.new $(CLIENT)/openapi.json
	@cd $(CLIENT) && npm ci --silent --no-audit --no-fund && npm run --silent generate && npm run --silent check
	@echo "packages/api-client is up to date. Commit any changes in it."

##@ Live server
server-setup: ## Prepare the live server, or change its Sarvam key or backup link. Safe to run again
	@scripts/server.sh setup

deploy: ## Put the current main on the live server: the backend, then the web app. Asks first
	@CONFIRMED=$(confirmed) scripts/server.sh deploy

deploy-api: ## Only the backend
	@CONFIRMED=$(confirmed) scripts/server.sh deploy-api

deploy-app: ## Only the web app
	@CONFIRMED=$(confirmed) scripts/server.sh deploy-app

undo-app: ## Put the web app back to the version before
	@CONFIRMED=$(confirmed) scripts/server.sh undo-app

server-logs: ## Follow what the live server says. Ctrl+C to leave
	@scripts/server.sh logs

server-status: ## See how the live server is doing
	@scripts/server.sh status

server-db: ## Look inside the live database. Read-only
	@scripts/server.sh db

server-backup: ## Save a backup of the live database now, with a copy in Oracle
	@scripts/server.sh backup

server-test-restore: ## Check that the newest backup works, in an empty database. Changes nothing
	@scripts/server.sh test-restore

server-reset-limits: ## Start today's limits again for real people. Asks first. [reader=ID]
	@READER="$(reader)" scripts/server.sh reset-limits

server-reports: ## See the blurts that real people reported, and remove or keep each one
	@scripts/server.sh reports

server-ideas: ## See the ideas of books that wrote themselves, and remove wrong ones
	@scripts/server.sh ideas

server-let-in: ## Let someone deploy only the web app: make server-let-in name=asha
	@CONFIRMED=$(confirmed) NAME="$(name)" KEY="$(key)" scripts/server.sh let-in

server-keep-out: ## Take that away again: make server-keep-out name=asha
	@NAME="$(name)" scripts/server.sh keep-out

##@ Database
db-up: ## Start only the database
	@$(COMPOSE) up --detach --wait postgres

db-down: ## Stop only the database. Your data stays
	@$(COMPOSE) stop postgres

db-migrate: ## Bring the database up to date
	@$(QUIET) run --rm api alembic upgrade head

db-migration: ## Create a database change: make db-migration name=add_books
	@test -n "$(name)" || { echo "Give it a name: make db-migration name=add_books"; exit 1; }
	@$(MAKE) db-migrate
	@$(QUIET) run --rm api sh -c 'alembic revision --autogenerate -m "$$1" && ruff check --fix --quiet migrations ; ruff format --quiet migrations' sh "$(name)"
	@echo "Read the new file in services/api/migrations/versions, then run: make db-migrate"

db-shell: ## Look inside your local database
	@$(COMPOSE) exec postgres psql -U blurt blurt

db-fill-books: ## Get about 85,000 books for the search on your laptop. Free, takes about 30 minutes
	@$(QUIET) build --quiet api
	@$(QUIET) run --rm api python -m app.fill_books
