# App commands. Run them from the top folder, for example `make app-test`.
# These run on your laptop, not in Docker, so the app can reach your phone.
# Keep this working with GNU Make 3.81, which Macs have.

SHELL := /bin/bash
MAKEFLAGS += --no-print-directory
export EXPO_NO_TELEMETRY := 1

CLIENT := ../../packages/api-client

.PHONY: app-setup app-dev app-web app-android app-check app-lint app-fix app-test app-build-web

##@ App
app-setup: ## Install what the app needs
	@cd $(CLIENT) && npm ci --loglevel error --no-audit --no-fund
	@npm ci --loglevel error --no-audit --no-fund
	@echo "The app is installed."

app-dev: app-web ## Start the web app. Ctrl+C to stop it

app-web: ## Start the web app in your browser
	@$(MAKE) app-installed
	@npx expo start --web

app-android: ## Open the app on an Android phone or emulator
	@$(MAKE) app-installed
	@npx expo start --android

app-check: app-lint app-test ## App style, types and tests

app-lint: ## App style and types only
	@$(MAKE) app-installed
	@npm run --silent format:check
	@npm run --silent lint
	@npm run --silent types

app-fix: ## Fix app style automatically
	@$(MAKE) app-installed
	@npm run --silent lint -- --fix; npm run --silent format

app-test: ## App tests. Free, and works offline
	@$(MAKE) app-installed
	@npm test --silent

app-build-web: ## Build the web app into apps/client/dist
	@$(MAKE) app-installed
	@npx expo export --platform web --clear

.PHONY: app-installed
app-installed:
	@test -d node_modules && test -d $(CLIENT)/node_modules || \
		{ echo "The app is not installed yet. Run: make app-setup"; exit 1; }
