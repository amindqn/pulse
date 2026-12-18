# Pulse

Monitor public HTTP(S) endpoints, view status transitions, uptime, response-time bars and incident history. The seeded example is paused and has synthetic history.

## Local use

Use Salam 0.7.6, SQLite 3.38+ with JSON functions, POSIX make and awk, and Python 3.10+ for black-box tests. Verified on macOS arm64. Requires /usr/bin/curl 8.7+ and a system CA store.

```sh
make setup       # compile and migrate
make seed        # optional, empty development database only
make run         # or make dev · http://127.0.0.1:8102
```

Run from this directory. `make build` produces `build/server`. Run `./build/server` here so SQL and CSS files resolve. Stop with Ctrl+C. Export variables in the shell, e.g. `PORT=8202 DATABASE=local.db make dev`. See .env.example for defaults. No automatic dotenv loading. SECURE_COOKIE=1 requires HTTPS. The default local server binds only to loopback.

On a fresh demo database sign in as **admin@example.test** or **demo@example.test** with **Demo-pass-42**. Never seed a shared deployment. If users already exist, use a separate DATABASE for the demo.

## Architecture

Salam renders HTML on the server and handles same-origin forms and JSON in one executable. The frontend calls the same feature functions and POST routes as API clients. Make assembles source fragments into one compilation unit because multi-input compilation treats files separately. SQLite WAL, per-request connections, bound parameters and ordered user_version migrations keep state local. Sessions store SHA-256 token digests and expire after one day. Passwords use bcrypt cost 10.

## API

Prefix paths with `/api/v1/`. GET health is public. POST auth/register or auth/login with JSON email and password (10–72 bytes). Keep the pulse_sid cookie for GET auth/me and POST auth/logout (send {}). Responses contain data/meta or error.code, message and details. Page numbers start at zero. Browser forms require a matching local Origin. JSON requests are capped at 64 KiB.

GET monitors?q=&page=0 returns current status, 30 latest checks and incidents. POST monitors with name, url, interval (10–86400 seconds), timeout (1–30 seconds, at most interval), expected (100–599) and optional id to edit. POST monitors/pause, monitors/resume or monitors/delete with id. Maximum 50 monitors per owner.

## Checks and boundaries

Run `make format`, `make lint` (compile and check formatting), and `make test` (native Salam unit checks, isolated databases, live HTTP and shutdown). Optional UI test with Playwright for Node and Google Chrome installed: run `node tests/browser.cjs` against a running disposable seeded instance. Set URL for another port. This test changes demo data.

Three Salam workers claim due rows with an atomic update. A database lock file prevents duplicate schedulers. Revision checks discard stale results. Uptime is the observed success fraction over at most 500 checks. Retain 100 incidents per monitor. The overview refreshes every 30 seconds. Settings have a separate page to avoid interrupting edits.

Only default HTTP/HTTPS ports and public IPv4 destinations are supported. Each probe resolves in a time-limited child and checks the address before pinning curl with --connect-to. Proxies, curl configuration and redirects are disabled. The Salam client lacks equivalent address pinning. Code 0 includes blocked targets, network failures, timeouts and responses over the 1 MiB limit. Leave PULSE_FIXTURE_PORT unset outside isolated tests. For the browser test only, start the disposable server with PULSE_FIXTURE_PORT=1 to route fixture.test to a closed local port. Local assessment build. No TLS termination, distributed rate limiting, or hosted deployment configuration. The request size check occurs after the Salam HTTP parser. Use a request-limiting reverse proxy and configure trusted origins before public deployment.
