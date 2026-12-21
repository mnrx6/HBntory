# HBntory

HBntory is a simple inventory system for a company with different branches.

- The admin manages employee accounts.
- Employees check, add and remove stock in their own branch.
- Customers ask an AI assistant about products and stock without signing in.

We get product details from the external Product API. Our database stores product IDs and stock quantities, not names or prices.

## What we use

| Part | Tools |
| --- | --- |
| Backoffice | Flask, Jinja, HTML and CSS |
| Database | MySQL and SQLAlchemy |
| Login | Flask sessions and Argon2id |
| MCP | FastMCP and HTTPX |
| AI | FastAPI, Google ADK and LiteLLM |
| Customer page | HTML, CSS, JavaScript and Nginx |
| Running the services | Docker Compose |

## Project folders

| Folder | What is inside? |
| --- | --- |
| backoffice | Login, admin pages and employee stock |
| product_mcp_server | Product and stock tools for the AI |
| ai_service | AI agent and query API |
| client_web | Customer page |
| docs | Project documentation |
| tests | Backoffice tests |

## How to run it

You need Git, Docker with Docker Compose, and a key for the AI model. If you use WSL, start Docker Desktop first and enable WSL integration.

### 1. Start the Product API

Holberton gives us the Product API in a separate repository.

```bash
cd ~
git clone https://github.com/hbtn-edu/hbntory-products-api.git
cd hbntory-products-api
docker compose up --build -d
curl http://localhost:5001/health
```

If you already cloned it, just open its folder and start it.

### 2. Get our project

```bash
cd ~
git clone https://github.com/mnrx6/HBntory.git
cd HBntory
```

If you already have the project, run `git pull origin main` inside it.

### 3. Set up the environment

On your first setup:

```bash
cp .env.example .env
```

Open `.env` and fill in the values.

| Variable | What it does |
| --- | --- |
| MYSQL_ROOT_PASSWORD | MySQL root password |
| MYSQL_PASSWORD | Backoffice database password |
| MCP_MYSQL_PASSWORD | Password for the MCP read-only user |
| SECRET_KEY | Flask session secret |
| ADMIN_PASSWORD | First admin password |
| PRODUCT_API_URL | Product API address |
| OPENROUTER_API_KEY | API key used by the current Docker AI service |
| GROQ_MODEL | Model name used by LiteLLM |

The current Compose file uses `OPENROUTER_API_KEY`, but `.env.example` still shows the old Groq settings. Add the OpenRouter key to your local `.env` and set `GROQ_MODEL` to the OpenRouter model ID chosen by the team. The model name and key need to match.

With Docker Desktop, keep `PRODUCT_API_URL=http://host.docker.internal:5001`. Other Docker setups need a host address reachable from the containers.

For a new Flask secret, run:

```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Do not upload `.env` to GitHub. If you already have a database, keep its original passwords and volume.

### 4. Start HBntory

```bash
docker compose up --build -d
docker compose ps -a
```

Use `sudo` if your Docker setup needs it. The two setup services, `inventory-init` and `mcp-init`, should finish with exit code 0. The other services should keep running. If setup fails, check the logs before changing or deleting anything.

### 5. Open the project

- Backoffice: http://localhost:5002
- Customer web: http://localhost:8080
- Product API health: http://localhost:5001/health

Sign in with `admin` and the admin password set when the database was first created. Create an employee and assign them to a branch.

### 6. Stop it

```bash
docker compose down
```

This keeps the database. Do not use `-v` unless you really want to delete its stored data.

## How to test it

Run the Backoffice tests from the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backoffice/requirements.txt pytest
python -m pytest -v tests/
```

The tests use temporary SQLite databases for login, user management and stock operations.

To test MCP on its own while Docker is running:

```bash
docker compose exec -T product_mcp_server python - <<'PY'
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client("http://127.0.0.1:8002/mcp") as (r, w, _):
        async with ClientSession(r, w) as session:
            await session.initialize()
            print(await session.call_tool("get_stock_by_id", {"product_id": 1}))

asyncio.run(main())
PY
```

To test the customer API through the web server:

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Which branch has the Holberton Student Laptop 14?"}'
```

Try the following in the browser:

- Add an employee and assign them to Riyadh.
- Sign in as the employee and add or remove stock.
- Try to remove more stock than you have.
- Check that the other branch's stock does not change.
- Disable the employee and try to sign in again.
- Ask the customer assistant about products, branches and a shopping list.

If something fails, check the logs:

```bash
docker compose logs --tail=100
```

We need to check the full system together, not only the Backoffice tests. The AI needs a working model and Product API.

## Documentation

- [Architecture](docs/architecture.md): how the whole system works.
- [Database](docs/database.md): how we store stock and link branches and users.
- [Authentication](docs/authentication.md): how login and user permissions work.

## Team

| Member | Main work |
| --- | --- |
| Bandar (Bandar197) | Database, branch stock and employee inventory |
| Saad (saadabdullah1420-oss) | Login, roles and admin user management |
| Abdulrahman (mnrx6) | MCP, AI, customer web and Docker Compose |
