# Pulse

Monitor public HTTP(S) endpoints, view status transitions, uptime, response-time bars and incident history. The seeded example is paused and has synthetic history.

## Set up, seed and run Pulse

Use Salam 0.7.6, SQLite 3.38+ with JSON functions, make, and Python 3.10+ for black-box tests. Verified on macOS arm64. Requires /usr/bin/curl 8.7+ and a system CA store.

### First run

Open a terminal in the folder containing `pulse/`. If you are already in the repository root next to `Makefile`, skip the `cd` line. Check that `salam --version` reports `0.7.6` before continuing.

```sh
cd pulse
make setup
make seed
make run
```

1. **Set up** with `make setup`. It builds `build/server`, creates `pulse.db` if needed and applies pending SQLite migrations. No separate database server is required.
2. **Seed** with `make seed` for a local demo. Skip this step to start without sample data. Seeding only runs when the database has no users. It does not reset existing accounts or passwords.
3. **Run** with `make run` (also available as `make dev`). Leave the terminal open. One process serves both the web interface and the API.

Open [Pulse](http://127.0.0.1:8102/). To check the server, visit [the health endpoint](http://127.0.0.1:8102/api/v1/health) and look for `"ok":true`.

### Demo sign-in

| Account | Email | Password |
| --- | --- | --- |
| Administrator | `admin@example.test` | `Demo-pass-42` |
| Customer | `demo@example.test` | `Demo-pass-42` |

Each account starts with a paused **Example website** monitor and 24 sample checks. Select **Resume** to start live checks against example.com.

### Stop and restart

Press **Ctrl+C** in the server terminal. To restart with your saved data, run `make run` from the repository root. You can run all three projects together in separate terminals.

To build without starting the server, run `make build`. Run `./build/server` from the repository root so the SQL and CSS files resolve.

### Optional separate demo database

If your database already contains users, choose a fresh filename for a separate demo. Run these commands from the repository root. The alternate port lets both instances run at once.

```sh
DATABASE=pulse-demo.db make setup
DATABASE=pulse-demo.db make seed
DATABASE=pulse-demo.db PORT=8202 make run
```

Open [the separate demo](http://127.0.0.1:8202/). The overrides apply only to those commands. See [.env.example](.env.example) for defaults. Set variables in the shell because the app does not load dotenv files. The server binds to loopback. `SECURE_COOKIE=1` requires HTTPS. Never seed a shared deployment.

## Source layout

- [main.salam](main.salam) starts the service. Salam resolves each module through native `include` paths.
- [HTTP](apps/backend/http) handles requests, guards, responses and routing. [Infrastructure](apps/backend/infrastructure) opens SQLite and applies migrations.
- [Backend features](apps/backend/features) group authentication and business logic. Monitors own settings and queries. Monitoring owns address validation, probes and worker scheduling.
- [Pages](apps/frontend/pages) compose [feature views](apps/frontend/features) using [controls and layout](apps/frontend/components). [Styles](apps/frontend/styles) contain the theme and CSS by responsibility.
- [Shared helpers](packages/shared) release decoded JSON items. [Database](database) holds migrations, seeds and SQL assets.
- [Unit tests](tests/unit) import production modules directly. [Integration tests](tests/integration) use temporary databases. [Browser checks](tests/browser.cjs) exercise the UI.

## Architecture

Salam renders HTML on the server and handles same-origin forms and JSON in one executable. The frontend calls the same feature functions and POST routes as API clients. SQLite WAL, per-request connections, bound parameters and ordered user_version migrations keep state local. Sessions store SHA-256 token digests and expire after one day. Passwords use bcrypt cost 10.

## API

Prefix paths with `/api/v1/`. GET health is public. POST auth/register or auth/login with JSON email and password (10–72 bytes). Keep the pulse_sid cookie for GET auth/me and POST auth/logout (send {}). Responses contain data/meta or error.code, message and details. Page numbers start at zero. Browser forms require a matching local Origin. JSON requests are capped at 64 KiB.

GET monitors?q=&page=0 returns current status, 30 latest checks and incidents. POST monitors with name, url, interval (10–86400 seconds), timeout (1–30 seconds, at most interval), expected (100–599) and optional id to edit. POST monitors/pause, monitors/resume or monitors/delete with id. Maximum 50 monitors per owner.

## Checks and boundaries

Run `make format`, `make lint` (check types and formatting), and `make test` (native Salam unit checks, isolated databases, live HTTP and shutdown). Optional UI test with Playwright for Node and Google Chrome installed: run `node tests/browser.cjs` against a running disposable seeded instance. Set URL for another port. This test changes demo data.

Three Salam workers claim due rows with an atomic update. A database lock file prevents duplicate schedulers. Revision checks discard stale results. Uptime is the observed success fraction over at most 500 checks. Retain 100 incidents per monitor. The overview refreshes every 30 seconds. Settings have a separate page to avoid interrupting edits.

Only default HTTP/HTTPS ports and public IPv4 destinations are supported. Each probe resolves in a time-limited child and checks the address before pinning curl with --connect-to. Proxies, curl configuration and redirects are disabled. The Salam client lacks equivalent address pinning. Code 0 includes blocked targets, network failures, timeouts and responses over the 1 MiB limit. Leave PULSE_FIXTURE_PORT unset outside isolated tests. For the browser test only, start the disposable server with PULSE_FIXTURE_PORT=1 to route fixture.test to a closed local port. Local assessment build. No TLS termination, distributed rate limiting, or hosted deployment configuration. The request size check occurs after the Salam HTTP parser. Use a request-limiting reverse proxy and configure trusted origins before public deployment.
