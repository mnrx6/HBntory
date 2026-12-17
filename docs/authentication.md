# Authentication and User Management

## Backoffice

The Backoffice uses Flask and Jinja templates with HTML, CSS,
and JavaScript. SQLAlchemy is used to access the MySQL database.

We chose server-side rendering because it keeps the application
simple and avoids maintaining a separate frontend API.

## Authentication

Users sign in with their username and password.

The application checks the password hash and account status.
Inactive users cannot sign in.

After a successful login, the user ID is stored in a Flask session.

The administrator is redirected to the user management page.
Common users are redirected to their branch inventory page.

Logging out clears the session.

We chose session-based authentication because the Backoffice
uses server-side rendering and browser forms.
Flask manages signed session cookies without requiring
a separate API token in the frontend.
The current role, branch and account status are checked
using the database during protected operations.

## Password Security

We use Argon2id through the argon2-cffi library.

Passwords are hashed before they are stored in the database.
The library generates a salt when hashing each password.

During login, the submitted password is verified against
the stored password hash.

Plain SHA256 is not suitable by itself for password storage
because it is fast and allows attackers to test many passwords
quickly. Argon2id makes password guessing more expensive
by requiring memory and processing time.

## Authorization

| Permission | Admin | Common User |
| --- | --- | --- |
| Manage users | Yes | No |
| Manage branch stock | No | Yes |
| Access another branch's stock | No | No |

Authorization is enforced in the backend.

Protected operations check the user's role and active status
using the database.

Common users can only manage stock assigned to their branch.

## User Management

The admin can:

- List users.
- Create common users.
- Modify usernames.
- Assign and change branches.
- Change passwords.
- Disable accounts.

Disabled accounts remain in the database.
Disabling an account does not delete stock records.

## Sessions and Security

Flask uses signed session cookies. The secret key is loaded
from an environment variable.

Passwords are not stored in session cookies.
Session cookies are signed, HttpOnly and use SameSite=Lax.
The existing session is cleared on successful login.

POST forms use CSRF tokens to validate submitted requests.

The employee and admin interfaces use the same logout endpoint.

## Optional Features

- Arabic and English language support.
- RTL and LTR layouts.
- Light and dark modes.
- Admin dashboard statistics.
- Employee search and filters.
- Purple theme and lavender backgrounds.

These features do not affect backend authorization.

## Configuration

The following environment variables are used:

- MYSQL_PASSWORD
- MYSQL_ROOT_PASSWORD
- ADMIN_PASSWORD
- SECRET_KEY

The local MySQL port is 3307.
Inside Docker, MySQL uses port 3306.
The Backoffice runs on port 5002.

The .env file must not be committed to GitHub.

Database initialization is handled by backoffice/init_db.py
after the Product API is available.

## Testing

Run the authentication tests:

```bash
python -m unittest discover -s tests -p "test_auth.py" -v
```

Run the user management tests:

```bash
python -m unittest discover -s tests -p "test_users.py" -v
```

The previous version passed 9 authentication tests
and 2 user-management tests.

Latest local test results (all passed):

- 10 authentication and authorization tests.
- 6 user-management tests.

Additional tests verify password changes, branch assignment,
stock preservation after soft deletion, admin account
protection and CSRF validation.

Tests use temporary SQLite databases.

Authentication and user management were also tested
manually using MySQL.

## Limitations

HTTPS is not required for this educational project.
The Dockerfile uses the Flask development server.

For production, HTTPS, Secure cookies, login rate limiting
and a production WSGI server should be configured.

The complete Product API, MCP and AI service integration
must be verified during team integration.

## References

- https://flask.palletsprojects.com/en/stable/quickstart/#sessions
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
