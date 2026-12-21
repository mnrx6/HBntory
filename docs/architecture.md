# System Architecture

## 1. What are we building?

We are building a small inventory system for a company with more than one branch. Not everyone has access to the same features.

The employee works with stock in their own branch. The admin manages employees and their access. The customer uses a separate web page to ask questions about products and available stock.

We split the project into six main parts because each part has a different job.

## 2. Service diagram

```mermaid
flowchart LR
    Staff["Admin / Employee"] -->|Browser| Backoffice["Backoffice<br/>Flask + Jinja"]
    Customer["Customer"] -->|Browser| Web["Client Web<br/>HTML + JavaScript + Nginx"]
    Backoffice -->|SQLAlchemy| DB[("MySQL<br/>Users, branches, stock")]
    Backoffice -->|HTTP| API["External Product API<br/>Read-only catalog"]
    Web -->|POST /query| AI["AI Service<br/>FastAPI + Google ADK"]
    AI -->|MCP over HTTP| MCP["Product MCP Server"]
    MCP -->|Read-only SQL| DB
    MCP -->|HTTP| API
    AI -->|LiteLLM| Model["Groq model"]
```

The external Product API is provided by Holberton and runs separately. Our other services run together using Docker Compose. The Groq model is an external dependency of the AI service, not another database or inventory application.

## 3. What does each part do?

| Part | What it does |
| --- | --- |
| Backoffice | Lets employees sign in and manage their branch stock. Lets the admin manage employee accounts. |
| MySQL | Stores users, branches, product IDs and stock quantities. |
| External Product API | Gives us product information such as names, SKUs, prices and descriptions. |
| Product MCP Server | Gives the AI agent tools for reading product and stock information. |
| AI Service | Takes a customer question, calls the tools it needs, and returns an answer. |
| Client Web | Shows a simple chat page where a customer can ask a question without logging in. |

## 4. How does the data move?

### When an employee changes stock

1. The employee signs in.
2. The Backoffice gets the user's branch from the authenticated account.
3. The employee enters a product ID or SKU and a quantity.
4. The Backoffice checks the product with the Product API.
5. The stock function checks the quantity and updates MySQL in a transaction.
6. The employee sees the updated stock for their branch.

We check permissions in the backend, not only by hiding buttons in the page. An employee cannot choose another branch when changing stock.

### When an admin manages an account

1. The admin signs in and opens the user management page.
2. The admin can create or edit a common user, change a password, or assign a branch.
3. When the admin disables a user, we set `is_active` to false.

The disabled user cannot sign in. We keep the account in MySQL and do not delete stock records. This is called soft delete.

### When a customer asks a question

1. The customer types a question in the web page.
2. JavaScript sends the question to `POST /query` through Nginx.
3. The FastAPI service runs the AI agent.
4. The agent calls the MCP tools to get the product ID, product details, branches or stock.
5. The agent returns an answer based on the information from the tools.
6. The web page displays the answer.

The customer can ask questions but cannot change stock or manage users.

## 5. Where do we store the data?

In MySQL, we have three main tables:

| Table | Data |
| --- | --- |
| branches | Branch ID and name |
| users | Username, password hash, role, account status and branch ID |
| stock | Branch ID, product ID and quantity |

We use the branch ID and product ID together to identify one stock record. A product can have different quantities in different branches. Stock quantities cannot go below zero.

We do not store product names, descriptions, images, prices or other catalog details in MySQL. When we need that information, we get it from the external Product API.

For more details, see the [database design](database.md) and [ERD](erd.png).

## 6. Our technical decisions

### Why MySQL and SQLAlchemy?

We chose MySQL because the project needs a relational database with users, branches and stock connected to each other. We use SQLAlchemy to work with the database from Python.

We can use transactions and database constraints to protect stock values. The trade-off is that we need to set up and run a separate database service.

### Why server-side rendering for the Backoffice?

We chose Flask and Jinja instead of building a separate JavaScript frontend with its own REST API.

Our pages mainly have simple forms and tables. With server-side rendering, Flask can validate a request and show the result in the same application. This is easier for our team to build and maintain.

The trade-off is that a form submission normally reloads or redirects the page, instead of updating everything in real time.

### Why REST for the customer web?

We chose REST instead of WebSockets. The customer sends one question and waits for one answer. Each question is independent, so we do not need a permanent connection or chat history in the backend.

REST keeps the frontend and backend easy to connect. The trade-off is that we return the answer when it is ready, rather than streaming it word by word.

### How does the AI agent talk to MCP?

We use Google ADK with an MCP toolset connected to the FastMCP server using streamable HTTP. The MCP server is separate from the AI service.

The agent can call clearly defined tools instead of writing database queries itself. This keeps product and stock access in one place. The trade-off is that the AI service depends on the MCP server running and being reachable.

Our tools include:

- `get_products`: list products.
- `get_product`: get details by product ID.
- `find_products`: search for products by name.
- `list_branches`: list branches and IDs.
- `get_stock_by_id`: check stock for a product across branches.
- `get_stock_by_branch`: check available products in one branch.
- `check_shopping_list`: check a shopping list and recommend branches.

### Why use our own MCP server for stock?

We chose to add stock tools to the same MCP server instead of using another database MCP service.

This lets us control which information the AI can read. In the Docker setup, the MCP service uses a separate MySQL user with SELECT access to the branches and stock tables only.

The benefit is that the customer assistant cannot change stock or read employee account details. The trade-off is that we have to write and maintain the stock tools ourselves.

### Why Argon2id and sessions?

We store password hashes using Argon2id, not plain passwords. Flask sessions are a simple way to remember which user is signed in when they use the Backoffice forms.

Session cookies, CSRF checks and backend role checks help protect the application. For the details, see [authentication and user management](authentication.md).

### Why Docker Compose?

We have multiple services that need to connect to each other. Docker Compose helps us start them in the right order and use one network.

The database has a volume so the records stay after stopping the containers. We still need to configure the environment variables, start the external Product API, and provide a Groq key.

## 7. Our minimum viable product (MVP)

Our goal is to finish a simple working system before adding extra features.

This is the order we use for the main work:

1. Create the database, branch stock model and Product API connection.
2. Add sign-in, roles and admin user management.
3. Build employee stock updates and stock consultation.
4. Build the MCP product and stock tools.
5. Connect the AI agent to MCP and create the customer query endpoint.
6. Build the customer web page.
7. Connect the services with Docker Compose, test them together and document the project.

The MVP must include:

- One administrator and common employees assigned to one branch each.
- Secure sign-in and backend permissions.
- Adding, removing and checking stock by branch.
- Admin user management and soft delete.
- Product details from the external API.
- An MCP server with product and stock tools.
- A separate AI service with a simple public customer interface.

Features like an advanced dashboard, persistent chat history and WebSocket streaming are not needed for the MVP. We keep the customer assistant read-only; purchasing and reservations are outside the project scope.

## 8. Limitations

This project is designed for local development and a team demo, not production. We use the Flask development server and do not set up HTTPS because it is not required for this project.

The agent depends on the Product API, MCP server and Groq model. If the tools do not have enough information, the agent should report that instead of inventing data.

Stock writes in the same branch wait for each other. This helps keep stock correct, but it reduces the number of simultaneous stock updates within one branch.

The full service integration needs to be verified with the test steps in the [README](../README.md).
