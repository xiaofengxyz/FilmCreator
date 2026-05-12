# AI Short Drama Project Baseline Evaluation

Date: 2026-05-13

## Candidates

| Project | Source | Local revision | Stack | License signal |
| --- | --- | --- | --- | --- |
| Jellyfish | `https://github.com/Forget-C/Jellyfish` | `a967819` | FastAPI + React/Vite + SQLite/Celery-ready backend | Apache-2.0 |
| Huobao Drama | `https://github.com/chatfire-AI/huobao-drama` | `4b59714` | Hono + Nuxt 3 + SQLite + Mastra Agents | README badge: CC BY-NC-SA 4.0 |
| waoowaoo | `https://github.com/waooAI/waoowaoo` | `34971db` | Next.js 15 + MySQL + Redis + MinIO + BullMQ | CC BY-NC-SA 4.0 |

## Experience Notes

### Jellyfish

- Dependency install worked with `uv sync` for the backend and `npx pnpm@latest install` for the frontend.
- Backend imported successfully and reported `Jellyfish API`.
- First backend run required `uv run python init_db.py`; without it, `/api/v1/film/tasks` failed because `generation_tasks` did not exist.
- After database initialization, `/health` and `/api/v1/film/tasks` returned `200`.
- Frontend typecheck passed with `npx pnpm@latest run typecheck`.
- Frontend dev server served the app at `http://127.0.0.1:7788/`.
- Production frontend build was stopped after several minutes because Vite was very slow on the `/mnt/d` mounted filesystem. This is an environment performance risk, not a confirmed source failure.

### Huobao Drama

- Backend and frontend dependencies installed with `npm install`.
- Backend `npm run typecheck` passed.
- Frontend `npm run build` passed.
- Backend health endpoint returned `{"status":"ok"}` at `/api/v1/health`.
- Nuxt frontend served `http://127.0.0.1:3013/` after answering the telemetry prompt.
- FFmpeg is not installed locally, so full video composition was not exercised.
- The non-commercial ShareAlike license signal is a major constraint for product-oriented secondary development.

### waoowaoo

- Docker Compose configuration was valid and the default ports were free.
- `docker compose up -d` pulled and started MySQL, Redis, MinIO, and the app image.
- `http://127.0.0.1:13000/` redirected to `/zh`; `/zh` returned `200`.
- First run logged missing `tasks` table errors before/while schema setup completed.
- A manual `npx prisma db push --skip-generate` inside the app container partially failed on a duplicate foreign key name, but tables were present afterward.
- The runtime stack is the heaviest of the three and the license is also non-commercial ShareAlike.

## Decision

Use Jellyfish as the FilmCreator base.

Reasons:

- Apache-2.0 is the safest fit for secondary development and future commercial options.
- The architecture already separates frontend, backend, generated API contracts, async task tracking, media, model configuration, and production workflow concepts.
- The product model matches AI short-drama creation closely: script analysis, storyboard preparation, reusable assets, image/video generation workspace, and task center.
- Startup issues are fixable and documentable: initialize the database before first backend run, and avoid slow builds on `/mnt/d` when possible.

## Immediate Follow-up

- Keep upstream evaluation clones under `external/`, ignored by git.
- Continue development in the root FilmCreator project imported from Jellyfish.
- Add a first-run script or docs command that runs backend database initialization before starting the API.
- Prefer running heavy frontend checks from a Linux-native filesystem or container when build performance matters.
