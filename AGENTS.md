# Codebase Guidelines

These instructions are shared by every coding agent: Codex, Claude Code and GitHub Copilot read this file, and
Gemini CLI reads it through `.gemini/settings.json`. Cursor reads the same rules from `.cursor/rules/*.mdc`, split
by topic. When you change a section here, change the matching `.mdc` file too, and the other way round.

## Architecture

- This is a Django project built on Python 3.14.
- User authentication uses `django-allauth`.
- APIs use Django Rest Framework with an OpenAPI schema from `drf-spectacular`.
<!-- >>> web -->
- The front end is mostly standard Django views and templates.
- HTMX and Alpine.js are used to provide single-page-app user experience with Django templates.
  HTMX is used for interactions which require accessing the backend, and Alpine.js is used for
  browser-only interactions.
- There is no JavaScript bundler. Site-wide JavaScript is a plain script at `static/javascript/site.js`;
  htmx, Alpine.js, Bootstrap's JS, shadcn-bootstrap's CSS and Font Awesome are copied from `node_modules` into
  `static/vendor/` by `npm run build`.
- Styling is [shadcn-bootstrap](https://github.com/achingachris/shadcn-bootstrap) (shadcn/ui for Bootstrap 6) on our
  own Bootstrap 6 build. `npm run build` compiles `assets/styles/bootstrap.scss` (Bootstrap's Sass options) into
  `static/css/bootstrap.css` and `assets/styles/site.scss` (theme tokens and project CSS) into `static/css/site.css`.
<!-- <<< web -->
- Every page extends `templates/base.html`, which loads Bootstrap 6 and shadcn-bootstrap: from `static/` in full-stack
  projects, and from jsDelivr in API-only projects (whose only pages are the error pages and `templates/api/landing.html`,
  the API docs index served at `/api/` and, in API-only projects, at `/`).
- Background jobs use Django's built-in tasks framework (`django.tasks`) with the immediate backend;
  there is no Celery, broker, or worker. Periodic work runs as management commands from cron.

### Local vs production

The project runs in two modes, driven by `DEBUG` and a few env vars:

- **Local development** runs **natively** (no Docker) via `uv` + `npm` and uses **SQLite**,
  Django's `DummyCache`, and the immediate task backend — so no Postgres or Redis is required.
- **Production** uses the Docker Compose stack with **Postgres** (database) and **Redis** (cache).
  Select `config.settings.prod` and set
  `DATABASE_URL` / `REDIS_URL` in the environment.

Settings live in the `config/settings/` package: `base.py` (shared), `dev.py` (default, local
development), and `prod.py` (production). `DJANGO_SETTINGS_MODULE` defaults to `config.settings.dev`.

See `README.md` for full setup details.

## Commands you can run

The following commands can be used for various tools and workflows.
A `Makefile` is provided to help centralize commands. Local-development targets run natively via
`uv`; production targets are prefixed with `prod-` and use Docker.

```bash
make  # List available commands
```

### First-time Setup

```bash
make init  # copy .env, uv sync, npm install, create + migrate the SQLite DB
```

### Starting the Application

Local development runs the Django dev server:

```bash
make start     # Django dev server (http://localhost:8000)
```

<!-- >>> web -->
The CSS watcher is optional and only needed while editing templates or styles (`make init` builds the CSS once):

```bash
make npm-dev   # Second terminal: rebuild static/css/site.css as templates change
```
<!-- <<< web -->

To run the production containerized stack instead (Postgres + Redis + gunicorn web),
configure `.env.prod` first (`make setup-env-prod`), then:

```bash
make prod-build      # build the production image
make prod-start      # foreground
make prod-start-bg   # background
make prod-stop       # stop the containers
```

## Common Commands

### Development

```bash
make shell            # Open Python / Django shell
make dbshell          # Open a database shell (SQLite locally)
make manage ARGS='command'  # Run any Django management command
make prod-ssh         # Shell into the running production web container (Docker)
```

### Keeping tool calls fast

- While editing, check only what you changed: `uv run pre-commit run --files <paths>` and
  `make test ARGS='apps.module.tests.test_file'`. Run the full checks once, before pushing.
- Run independent commands at the same time. For many API calls, use
  `... | xargs -P 8 -I{} gh api '<path>/{}'` instead of a loop.
- Don't use `dmypy`: with the django-stubs plugin it reports false errors after a model changes.

### Database

```bash
make migrations       # Create new migrations
make migrate          # Apply migrations
```

### Testing

```bash
make test                              # Run all tests
make test ARGS='apps.module.tests.test_file'  # Run specific test
make test ARGS='path.to.test --keepdb'        # Run with options
```

### Python Code Quality

```bash
make ruff-format      # Format code
make ruff-lint        # Lint and auto-fix
make ruff             # Run both format and lint
```
### Python

```bash
make uv add '<package>'         # Add a new package
make requirements               # Sync Python dependencies from the lockfile (uv sync --frozen)
make uv run '<command> <args>'  # Run a Python command
```

<!-- >>> web -->
### Frontend

```bash
make npm-install      # Install npm packages
make npm-install package-name  # Install specific package
make npm-uninstall package-name  # Uninstall package
make npm-dev          # Rebuild site.css whenever assets/styles/ changes (sass --watch)
make npm-build        # Build the minified CSS and copy vendored JS/fonts into static/
```

Note: template edits need no CSS rebuild (Bootstrap ships every utility). Run `make npm-dev` only while
editing `assets/styles/`; after changing `bootstrap.scss`, run `make npm-build`.

<!-- <<< web -->
### Creating a new app

```bash
mkdir apps/<app_name>
make manage ARGS='startapp <app_name> apps/<app_name>'
```

Then set `name = "apps.<app_name>"` in the generated `apps.py`, add `"apps.<app_name>"` to `INSTALLED_APPS`,
and extend `apps.utils.models.BaseModel` in its models.

## General Coding Preferences

- Always prefer simple solutions.
- Avoid duplication of code whenever possible, which means checking for other areas of the codebase that might already have similar code and functionality.
- You are careful to only make changes that are requested or you are confident are well understood and related to the change being requested.
- When fixing an issue or bug, do not introduce a new pattern or technology without first exhausting all options for the existing implementation. And if you finally do this, make sure to remove the old implementation afterwards so we don’t have duplicate logic.
- Keep the codebase clean and organized.
- Avoid writing scripts in files if possible, especially if the script is likely only to be run once.
- Try to avoid having files over 200-300 lines of code. Refactor at that point.
- Don't ever add mock data to functions. Only add mocks to tests or utilities that are only used by tests.
- Always think about what other areas of code might be affected by any changes made.
- Never overwrite my .env file without first asking and confirming.

## Python Code Guidelines

### Code Style

- Follow PEP 8 with 120 character line limit.
- Use double quotes for Python strings (ruff enforced).
- Sort imports with isort (via ruff).
- Try to use type hints in new code. However, strict type-checking is not enforced and you can leave them out if it's burdensome.
  There is no need to add type hints to existing code if it does not already use them.

### Python 3.14 syntax notes

- **Unparenthesized `except` with multiple exception types is valid** (PEP 758, Python 3.14+).
  `except ValueError, TypeError:` is equivalent to `except (ValueError, TypeError):` — it is **not**
  Python 2 syntax and will **not** raise a `SyntaxError`. Parentheses are still required when using
  `as` (e.g. `except (ValueError, TypeError) as e:`). Do not "fix" unparenthesized forms unless an
  `as` clause is being added.

### Preferred Practices

- Use Django signals sparingly and document them well.
- Always use the Django ORM if possible. Use best practices like lazily evaluating querysets
  and selecting or prefetching related objects when necessary.
- Use function-based views by default, unless using a framework that relies on class-based views (e.g. Django Rest Framework).
- Always validate user input server-side.
- Handle errors explicitly, avoid silent failures.

#### Django models

- All Django models should extend `apps.utils.models.BaseModel` (which adds `created_at` and `updated_at` fields).
- The project's user model is `apps.users.models.CustomUser` and should be imported directly.

## API

- Authentication (signup, login, email verification, password reset) is `allauth.headless`, served under `/_allauth/`
  (OpenAPI docs at `/_allauth/openapi.html` in DEBUG). App clients send the `X-Session-Token` it issues;
  DRF accepts it via `XSessionTokenAuthentication`.
- Project endpoints live under `/api/`, e.g. `GET /api/users/me/` in `apps/users/api.py`; their schema is at
  `/api/schema/swagger-ui/`.

<!-- >>> web -->
## Django Template Coding Guidelines for HTML files

- Indent templates with two spaces.
- Use standard Django template syntax.
- For multi-line comments, use `{% comment %}...{% endcomment %}`. The `{# ... #}` syntax is single-line only and does NOT work across multiple lines — never write `{# first line\n   second line #}`.
- Load CSS, JavaScript and images with the Django `{% static %}` tag. The compiled stylesheet is `css/site.css`;
  vendored libraries live under `vendor/` and project scripts under `javascript/`, all inside `static/`.
- Prefer using alpine.js for page-level JavaScript, and avoid inline `<script>` tags where possible.
- Break re-usable template components into separate templates with `{% include %}` statements.
  These normally go into a `components` folder.
- Style with Bootstrap 6 and shadcn-bootstrap classes: components such as `btn btn-solid theme-primary`, `btn-outline`,
  `btn-text`, `card`, `alert`, `badge`, `table`, `form-control`, `check`, `nav nav-pills` and `drawer`, and Bootstrap 6
  utilities (`d-flex`, `gap-5`, `fg-3` for muted text, `fs-xl`, responsive prefixes such as `lg:d-flex`). Copy markup
  from the shadcn-bootstrap examples (`node_modules/shadcn-bootstrap/dist/registry/*/*.example.html`), and whole pages
  or page sections from its blocks (`node_modules/shadcn-bootstrap/dist/registry/blocks/<name>/html/`); take only the
  body markup, since those pages link their CSS and JS from the CDN.
- Theme with shadcn-bootstrap tokens (`--primary`, `--radius`, `--font-sans`, ...) in `assets/styles/site.scss`; change
  Bootstrap's build options in `assets/styles/bootstrap.scss`. Add a project class to `site.scss` only when no utility
  fits. Do not add another component library.
- Templates kept by the API-only variant (`templates/base.html`, `error_base.html`, the error pages and `templates/api/`)
  may use only Bootstrap 6 and shadcn-bootstrap classes: that variant loads them from the CDN without `site.css`.

## JavaScript Code Guidelines

### Code Style

- Use ES6+ syntax for JavaScript code.
- Use 2 spaces for indentation in JavaScript, JSX, and HTML files.
- Use single quotes for JavaScript strings.
- End statements with semicolons.
- Use camelCase for variable and function names.
- Use PascalCase for component names (React).
- There is no bundler: scripts are plain browser JavaScript wrapped in an IIFE, not ES modules.

### Preferred Practices
- When using HTMX, follow progressive enhancement patterns.
- Use Alpine.js for client-side interactivity that doesn't require server interaction.
- Avoid inline `<script>` tags wherever posisble.
- Validate user input on both client and server side.
- Handle errors explicitly in promise chains and async functions.

### Build System

- There is no JavaScript build. `npm run build` compiles the Bootstrap and site CSS with Sass and copies vendored libraries into `static/`.
<!-- <<< web -->
