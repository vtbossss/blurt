# 1. One repo with Expo and FastAPI

- **Date:** 2026-12-25
- **Status:** Accepted for the stack and monorepo. Expo is proposed

## Why

Two people are building this in five days, and the demo includes a mobile app.
The Sarvam API key must stay private.

## Decision

- **One repo**, so a change to the API and the app can be made together.
- **TypeScript with Expo** for the app. One codebase covers Android, iOS and web.
- **Python with FastAPI** for the backend. It describes its own API, which lets us
  generate matching TypeScript types.

## What it costs

- Two languages and two things to deploy.
- The API client must be regenerated when the API changes.

## Also considered

- **Next.js for everything:** simpler to run, but it gives a website, not a mobile app.
- **Two repos:** cleaner separation, but slower for a team of two.
