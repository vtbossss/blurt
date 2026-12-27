# Builds the web app and puts it in a small web server. `make deploy-app` and `make deploy` run
# this on the server.
# The folder it starts from is the top folder. web.Dockerfile.dockerignore keeps secrets out.
FROM node:24-bookworm AS build
WORKDIR /blurt
COPY packages ./packages
COPY apps/client/package.json apps/client/package-lock.json apps/client/Makefile ./apps/client/
RUN make -C apps/client app-setup
COPY apps/client ./apps/client
# Both end up inside the app, where anyone can read them. Neither is a secret
ARG DOMAIN
RUN test -n "$DOMAIN" \
    && EXPO_PUBLIC_API_URL="https://$DOMAIN/api" make -C apps/client app-build-web WEB_URL="https://$DOMAIN"

FROM caddy:2-alpine
# We listen above port 1024, so Caddy needs no special right
RUN setcap -r /usr/bin/caddy
COPY services/api/deploy/web.Caddyfile /etc/caddy/Caddyfile
COPY --from=build /blurt/apps/client/dist /site
USER nobody
