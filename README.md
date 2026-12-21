# HBntory

HBntory is an inventory management platform for a company with different branches. Employees manage stock in their own branch, the admin manages employee accounts, and customers can ask an AI assistant about products and stock.

## What can we do with HBntory?

- Admin: create, list, edit and disable employee accounts, change passwords, and assign employees to branches.
- Employee: search for a product by ID or SKU, view branch stock, add units, and remove units.
- Customer: ask about products, available quantities, branches, or a shopping list without signing in.

Product information comes from the external Product API. We only store the product ID and the stock quantity in our database, so we do not copy product names, descriptions, or prices.

## Technologies

| Part | Technology |
| --- | --- |
| Backoffice | Python, Flask, Jinja, HTML and CSS |
| Database | MySQL 8.4, SQLAlchemy and PyMySQL |
| Authentication | Flask sessions and Argon2id |
| Product MCP server | Python, FastMCP and HTTPX |
| AI service | FastAPI, Google ADK, LiteLLM and Groq |
| Client web | HTML, CSS, JavaScript and Nginx |
| Deployment | Docker and Docker Compose |

## Project structure

```text
HBntory/
├── backoffice/           # Admin and employee pages
├── product_mcp_server/   # Product and stock tools
├── ai_service/           # AI agent and query endpoint
├── client_web/           # Customer web page
├── docs/                 # System and database documentation
├── tests/                # Backoffice tests
├── compose.inventory.yaml
├── docker-compose.yml
└── .env.example
```

Read the [architecture document](docs/architecture.md) to see how everything connects, the decisions we made, and our MVP.

## How to run the project

### 1. Requirements

You need Git, Docker with Docker Compose, and a Groq API key. If you use Windows with WSL, make sure Docker Desktop is running and WSL integration is enabled.

### 2. Start the external Product API

Holberton provides the read-only Product API in a separate repository. From your home directory, run:

```bash
git clone https://github.com/hbtn-edu/hbntory-products-api.git
cd hbntory-products-api
docker compose up --build -d
curl http://localhost:5001/health
```

If you already cloned the repository, go to its folder instead of cloning it again. The API should return a healthy response before you start HBntory.

### 3. Get HBntory

From your home directory:

```bash
git clone https://github.com/mnrx6/HBntory.git
cd HBntory
```

If you already have the repository, use `cd ~/HBntory` and `git pull origin main`.

### 4. Set up the environment

For a new setup, copy the example file:

```bash
cp .env.example .env
```

Open `.env` and fill in your own values:

| Variable | What it is for |
| --- | --- |
| MYSQL_ROOT_PASSWORD | MySQL root password |
| MYSQL_PASSWORD | Backoffice database user password |
| MCP_MYSQL_PASSWORD | Password for the read-only MCP database user |
| SECRET_KEY | Secret used to sign Flask sessions |
| ADMIN_PASSWORD | Password for the first admin account |
| PRODUCT_API_URL | Address of the external Product API |
| GROQ_API_KEY | Key for the AI model |
| GROQ_MODEL | Model name; the example file includes a default |

For Docker Desktop, the Product API address in the example is `http://host.docker.internal:5001`. On another Docker setup, use a host address that is reachable from the containers.

You can generate a Flask secret with:

```bash
python3 -c 'import secrets; print(secrets.token_hex(32))'
```

Do not commit `.env` or share your passwords and API keys. If you already have a MySQL volume from the earlier inventory-only setup, keep its original database passwords. Do not overwrite an existing `.env` or delete the volume just to start the new services.

### 5. Start all HBntory services

```bash
docker compose up --build -d
docker compose ps -a
```

Use `sudo` for the Docker commands if your machine requires it.

The initialization services create the starting database records and the read-only MCP database user. They should exit successfully after setup. The other services should stay running. If MySQL was initialized using an older Compose file, check the initialization logs if the MCP user cannot be created.

### 6. Open the pages

| Page or service | Address |
| --- | --- |
| Backoffice | http://localhost:5002 |
| Customer web | http://localhost:8080 |
| External Product API | http://localhost:5001/health |

The AI service runs on port 8000 and the MCP server runs on port 8002 inside the Docker network. They do not need to be open to the host browser. MySQL uses port 3306 inside the network.

Sign in to the Backoffice with the username `admin` and the admin password you set for the first initialization.

### 7. Stop the project

```bash
docker compose down
```

This keeps the database volume. Do not add `-v` unless you intentionally want to delete the stored database.

## How to test it

Run the Backoffice tests from the HBntory folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backoffice/requirements.txt pytest
python -m pytest -v tests/
```

The tests use temporary SQLite databases. They cover authentication, user management and stock operations.

You can also test the MCP server directly while the Docker services are running:

```bash
docker compose exec -T product_mcp_server python - <<'PY'
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def main():
    async with streamablehttp_client(
        "http://127.0.0.1:8002/mcp"
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print([tool.name for tool in tools.tools])
            print(await session.call_tool("list_branches", {}))
            print(await session.call_tool("get_product", {"product_id": 1}))
            print(await session.call_tool("get_stock_by_id", {"product_id": 1}))

asyncio.run(main())
PY
```

The MCP test does not need an AI model call. To test the customer request through the web server and the AI service, run:

```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"question":"Which branch has the Holberton Student Laptop 14?"}'
```

Try these cases in the browser too:

- Create a common user and assign them to Riyadh.
- Sign in as that user and add or remove stock.
- Try to remove more units than are available.
- Check that stock in Al Kharj has not changed.
- Disable the account and check that it cannot sign in.
- Ask the customer assistant which branch has a product, or whether a shopping list is available.

Check service logs if something is not working:

```bash
docker compose logs --tail=100
```

The full Docker integration still needs to be checked on a running setup. The result of a customer query also depends on the external Product API and the AI service being available.

## Documentation

- [System architecture and decisions](docs/architecture.md)
- [Database design and ERD](docs/database.md)
- [Authentication and user management](docs/authentication.md)

## Team

| Team member | Main responsibility |
| --- | --- |
| Bandar (Bandar197) | Database design, branch inventory and employee stock operations |
| Saad (saadabdullah1420-oss) | Backoffice authentication, permissions and admin user management |
| Abdulrahman (mnrx6) | Product MCP server, AI service, customer web and Docker integration |

