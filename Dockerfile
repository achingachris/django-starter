# syntax=docker/dockerfile:1.7
#
# Production image for the Django app.
#
# The builder stage (full python image, with gcc and libpq-dev) installs the production Python dependencies,
# compiling psycopg[c]. The runtime stage (python slim) copies in only that virtualenv and the app, plus the shared
# libraries it needs at run time, collects static files once at build time, and runs the app under gunicorn.
# >>> web
# A first stage builds the Bootstrap 6 + shadcn-bootstrap CSS and copies the vendored JS/fonts (into ./static,
# alongside the committed images/favicons/scripts); the runtime stage copies the built assets in before collecting.

# ---------------------------------------------------------------------------
# Front-end assets
# ---------------------------------------------------------------------------
FROM node:24-bookworm AS frontend

WORKDIR /code

# Install JS deps against the lockfile for reproducible builds. The npm cache persists between builds.
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci --no-audit --no-fund

# Build the assets: Sass compiles assets/styles/bootstrap.scss and site.scss into /code/static/css/,
# and Bootstrap's JS, shadcn-bootstrap's CSS, htmx, Alpine and Font Awesome are copied into /code/static/vendor.
COPY . .
RUN npm run build
# <<< web

# ---------------------------------------------------------------------------
# Python dependencies
# ---------------------------------------------------------------------------
FROM python:3.14-bookworm AS builder

ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_CACHE_DIR=/tmp/uv-cache \
    UV_PROJECT_ENVIRONMENT=/home/django/.venv

# libpq-dev - headers for compiling psycopg[c] (the compiled Postgres driver)
RUN --mount=target=/var/lib/apt/lists,type=cache,sharing=locked \
    --mount=target=/var/cache/apt,type=cache,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean && \
    apt-get update && \
    apt-get install -yqq --no-install-recommends \
      libpq-dev

# install uv
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /uvx /bin/

WORKDIR /code

# Install production Python dependencies only (skip the dev group, add the prod group:
# gunicorn, psycopg[c], whitenoise). Cached on the dependency files alone; the uv cache persists between builds.
COPY uv.lock pyproject.toml ./
RUN --mount=type=cache,target=/tmp/uv-cache \
    uv sync --frozen --no-dev --group prod

# ---------------------------------------------------------------------------
# Runtime image
# ---------------------------------------------------------------------------
FROM python:3.14-slim-bookworm AS app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/home/django/.venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.prod

# OS-level runtime dependencies:
#   gettext - translation compilation
#   libpq5  - the Postgres client library psycopg[c] links against
RUN --mount=target=/var/lib/apt/lists,type=cache,sharing=locked \
    --mount=target=/var/cache/apt,type=cache,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean && \
    apt-get update && \
    apt-get install -yqq --no-install-recommends \
      gettext \
      libpq5

ARG MY_UID=1000
ARG MY_GID=1000
# create user and group (or update if they already exist)
RUN groupadd -g $MY_GID -r django || \
  (groupmod -g $MY_GID django 2>/dev/null || true) && \
  useradd -u $MY_UID -r -g django -m -d /home/django django 2>/dev/null || \
  usermod -u $MY_UID -g django -d /home/django django

RUN mkdir /code && chown django:django /code
WORKDIR /code

# The virtualenv built above, at the same path, so its interpreter links and console scripts still resolve.
COPY --from=builder --chown=django:django /home/django/.venv /home/django/.venv

USER django

# Copy the application source.
COPY --chown=django:django . /code/

# >>> web
# Overlay the front-end assets built in the first stage (CSS + vendored libraries).
COPY --from=frontend --chown=django:django /code/static /code/static
# <<< web

# Collect (and compress, see STORAGES in prod.py) static files once, at build time, instead of on every container
# start. prod.py refuses to import without these variables; the placeholders below exist only for this command (they
# are not saved in the image) and nothing here connects to the database or Redis.
RUN SECRET_KEY=collectstatic-build-only-placeholder-not-used-at-runtime-0123456789 \
    ALLOWED_HOSTS=build.invalid \
    DATABASE_URL=postgres://build@build.invalid/build \
    python manage.py collectstatic --noinput

EXPOSE 8000

# Default to gunicorn; compose overrides this for the web service.
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
