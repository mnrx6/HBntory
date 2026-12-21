# System Architecture

## What are we building?

We are building a system that helps a company manage stock in different branches.

We have three types of users:

- Admin: manages employee accounts.
- Employee: manages the stock of their own branch.
- Customer: asks questions about products and stock.

## How everything connects

```mermaid
flowchart LR
    Staff["Admin / Employee"] --> Backoffice["Backoffice"]
    Customer["Customer"] --> Web["Client Web"]
    Backoffice -->|SQLAlchemy| DB[("MySQL")]
    Backoffice -->|HTTP| API["Product API"]
    Web -->|REST| AI["AI Service"]
    AI -->|MCP over HTTP| MCP["MCP Server"]
    MCP -->|Read-only SQL| DB
    MCP -->|HTTP| API
    AI --> Model["AI Model"]
```

## What each part does

| Service | What it does |
| --- | --- |
| Backoffice | Login, user management and stock updates |
| MySQL | Stores users, branches and stock |
| Product API | Gives us product names, SKUs, prices and details |
| MCP Server | Gives the AI safe tools to read products and stock |
| AI Service | Gets information from the tools and answers questions |
| Client Web | Lets customers ask questions without logging in |

The Product API runs separately. Docker Compose connects our other services.

## How it works

### Employee

The employee signs in and gets access to their branch. When they add or remove units, the Backoffice checks the product with the Product API, checks the quantity, then updates MySQL. The employee cannot change another branch.

### Admin

The admin can create, list, edit and disable employee accounts. When we disable an account, we set `is_active` to false. The account stays in the database but cannot sign in. We call this soft delete. The admin cannot manage stock.

### Customer

The customer asks a question on the web page. The page sends the question to the AI service using REST. The AI uses MCP to check products and stock, then sends an answer back. The customer cannot change any data.

## What we store

Our database has three main tables:

| Table | What we store |
| --- | --- |
| branches | Branch ID and name |
| users | Username, password hash, role, status and branch ID |
| stock | Branch ID, product ID and quantity |

For example, Riyadh can have 5 units of product 1 and Al Kharj can have 2. Each branch has its own stock row.

We do not store product names, prices or other product details in MySQL. We get them from the Product API when we need them.

Read the [database file](database.md) and see the [ERD](erd.png).

## Why we chose these tools

| Decision | Why we chose it | Trade-off |
| --- | --- | --- |
| MySQL and SQLAlchemy | Our tables are linked, and we can use transactions to keep stock correct. | We need to run a database service. |
| Flask and Jinja (SSR) | We have simple forms and tables, so we do not need a separate frontend API for the Backoffice. | The page reloads after a form is submitted. |
| REST for the customer page | Each question is separate. One request gives one answer, so we do not need WebSockets. | The customer waits for the full answer. |
| MCP over HTTP | The AI can call tools from a separate MCP server. It does not need to write SQL. | The MCP server must be running. |
| Our own stock MCP tools | We can control exactly what the AI is allowed to read. | We need to maintain the tools ourselves. |
| Docker Compose | We can start and connect our services together. | We must set up the environment variables first. |

The AI uses Google ADK and LiteLLM, and talks to the FastMCP server through streamable HTTP.

The MCP database user only has read access to the branches and stock tables. It cannot change stock or read employee account details.

We use Argon2id for password hashing, Flask sessions for login, and backend role checks for permissions. See [authentication](authentication.md).

## Our MCP tools

- `get_products`: list products.
- `get_product`: get one product's details.
- `find_products`: search by product name.
- `list_branches`: list branches.
- `get_stock_by_id`: check a product in all branches.
- `get_stock_by_branch`: check stock in one branch.
- `check_shopping_list`: check which branches can cover a shopping list.

## Our MVP

The MVP means the basic features we need to finish first.

1. Create the database and connect it to the Product API.
2. Add login, permissions and admin user management.
3. Let employees check, add and remove stock for their branch.
4. Build the MCP product and stock tools.
5. Connect the AI agent and customer web page.
6. Run the services with Docker Compose and test them together.

Extra dashboards, chat history and WebSocket streaming can wait. Buying, reserving or transferring products is outside our project.

## Things to keep in mind

- The project is for a local demo, not production.
- The external API, MCP and AI model must be available for customer questions.
- Two stock updates in the same branch wait for each other. This helps prevent wrong stock quantities.
- The AI should never invent product or stock information.

The [README](../README.md) explains how to run and test the project.
