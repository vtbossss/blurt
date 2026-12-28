# Blurt's everyday commands. Run `make help` to see them all.
# Shared by both sides, so keep it small. Backend commands live in
# services/api/Makefile, and app commands in apps/client/Makefile.
# Keep this working with GNU Make 3.81, which Macs have.

SHELL := /bin/bash
.DEFAULT_GOAL := help
MAKEFLAGS += --no-print-directory

API := $(MAKE) -C services/api
APP := $(MAKE) -C apps/client
# Empty until the app has its own Makefile
HAS_APP := $(wildcard apps/client/Makefile)

COMPOSE := docker compose --profile check --profile dashboard

.PHONY: help doctor setup config config-check config-phone config-laptop \
	dev dashboard deploy deploy-api deploy-app undo-app reset-limits stop status logs check fix test reset FORCE

##@ Start here
help: ## List every command
	@awk 'BEGIN { FS = ":.*## " } \
		/^##@ / { printf "\n%s\n", substr($$0, 5) } \
		/^[a-z-]+:.*## / { printf "  make %-16s %s\n", $$1, $$2 }' \
		Makefile services/api/Makefile $(HAS_APP)
	@echo

doctor: ## Check your laptop has what it needs
	@scripts/doctor.sh

setup: doctor config ## Install everything and prepare the database
	@$(API) api-setup
	@$(if $(HAS_APP),$(APP) app-setup,echo "The app has no code yet, so there is nothing to install for it.")
	@echo
	@echo "Setup is done. Now run: make dev"

dev: ## Start the database, the backend and the app
	@$(API) api-dev
	@$(if $(HAS_APP),$(APP) app-dev,true)

dashboard: ## Open our private dashboard. Only this laptop can see it. on=live for the real numbers
	@$(API) dashboard

stop: ## Stop everything. Your data stays
	@$(COMPOSE) down

status: ## See what is running
	@$(COMPOSE) ps

logs: ## Follow what the backend and database say. Ctrl+C to leave
	@$(COMPOSE) logs --follow --tail 100

##@ Before a pull request
check: ## Style, types and tests, the same as GitHub
	@$(API) api-check
	@$(if $(HAS_APP),$(APP) app-check,true)

fix: ## Fix style problems automatically
	@$(API) api-fix
	@$(if $(HAS_APP),$(APP) app-fix,true)

test: ## Tests only
	@$(API) api-test
	@$(if $(HAS_APP),$(APP) app-test,true)

##@ Local config
config: ## Build your .env files. Safe to run again
	@scripts/config.sh build

config-check: ## Say what is missing in your .env files
	@scripts/config.sh check

config-phone: ## Let a phone on your Wi-Fi reach the backend
	@scripts/config.sh phone

config-laptop: ## Undo config-phone
	@scripts/config.sh laptop

reset: ## Delete your local database and start clean. Asks first
	@printf 'This deletes every book and entry in your local database. Type yes to go on: '; \
	read -r answer; \
	if [ "$$answer" = yes ]; then \
		$(COMPOSE) down --volumes && echo "Done. Now run: make setup"; \
	else \
		echo "Nothing was deleted."; \
	fi

# Pass api-, db-, server- and app- commands on to the side that owns them
api-% db-% server-%: FORCE
	@$(API) $@

# In the backend's list, so they need no "##" here
deploy deploy-api deploy-app undo-app reset-limits:
	@$(API) $@

app-%: FORCE
	@$(if $(HAS_APP),$(APP) $@,echo "The app has no commands yet. They arrive with apps/client/Makefile."; exit 1)
