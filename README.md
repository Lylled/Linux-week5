# Linux Week 5 – LLM chat with CI/CD

A small web chat made with Flask. It talks to a language model (gemma3:1b) that runs
on my own cPouta server with Ollama, and saves the conversation in MariaDB.
GitHub Actions tests the code on every push and deploys it to the server when
something is pushed to main.

Chat: http://195.148.22.160/viikko5/
Documentation: http://195.148.22.160/viikko5/docs

## What's in the repo

- `app.py`, `templates/`, `static/` – the Flask app
- `tests/` – tests, the model and database are mocked so they run without the server
- `.github/workflows/ci-cd.yml` – the CI/CD workflow
- `deploy/` – deploy script, Nginx config, systemd service and database schema

## Setting up the server

These steps are done once by hand:

1. Install Ollama and download the model:
   ```
   curl -fsSL https://ollama.com/install.sh | sh
   ollama pull gemma3:1b
   ```
2. Create a user for the app (no login) and the folders:
   ```
   sudo useradd --system --no-create-home --shell /usr/sbin/nologin viikko5
   sudo mkdir -p /opt/viikko5/app /etc/viikko5
   ```
3. Create the database `viikko5` and a database user `viikko5` that only has
   SELECT and INSERT rights to it.
4. Put the database password and other settings in `/etc/viikko5/viikko5.env`
   (owner root, group viikko5, permissions 640). This file is not in the repo.
5. Add `include snippets/viikko5.conf;` to the existing Nginx site, outside the
   other location blocks.
6. Create a `deploy` user for GitHub Actions and give it a separate SSH key.
   The deploy user can only run one command with sudo:
   `/usr/local/sbin/viikko5-deploy` (a copy of `deploy/deploy.sh` owned by root).
7. Add these secrets to GitHub: `DEPLOY_KEY`, `KNOWN_HOSTS` and `SERVER_HOST`.

## How deployment works

- Every push and pull request runs `ruff` and `pytest`.
- If the push is to main and the tests pass, the workflow copies the code to the
  server and runs the deploy script.
- The script installs the requirements, updates the Nginx and systemd files,
  restarts only the viikko5 service and checks that `/viikko5/health` shows the
  new commit SHA. If it doesn't, the workflow fails.

If `deploy/deploy.sh` is changed, it has to be copied to `/usr/local/sbin/viikko5-deploy`
again by hand.

## Running the tests

```
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
pytest
```
