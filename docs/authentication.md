# Authentication and User Management

## Backoffice

The Backoffice uses Flask, Jinja, HTML and CSS.
SQLAlchemy connects the application to MySQL.

Server-side rendering was chosen because it keeps the
interface simple and does not require a separate frontend API.

## Authentication

Users sign in with their username and password.
Invalid credentials and disabled accounts are rejected.

Flask sessions store the authenticated user ID.
Sessions were chosen because the Backoffice uses browser forms.
Logging out clears the session.

## Password Security

Passwords are hashed using Argon2id through argon2-cffi.
The library generates a salt and verifies passwords during login.

Plain-text passwords are never stored.
Plain SHA256 is too fast for password storage, while Argon2id
requires memory and processing time to make guessing harder.

## Authorization

| Permission | Admin | Common User |
| --- | --- | --- |
| Manage users | Yes | No |
| Manage assigned branch stock | No | Yes |
| Manage other branches | No | No |

Permissions and account status are checked in the backend.

## User Management

The administrator can list, create, edit and disable common users.
Each common user is assigned to one branch.

The administrator can change passwords and branch assignments.
Disabled users remain in the database and cannot sign in.
Existing stock records are not deleted.

## Security

- Signed Flask session cookies.
- HttpOnly and SameSite=Lax cookies.
- CSRF validation for POST forms.
- Secret key stored in an environment variable.

## Configuration

Required environment variables:

- MYSQL_PASSWORD
- SECRET_KEY

Database setup also uses MYSQL_ROOT_PASSWORD and ADMIN_PASSWORD.

The Backoffice runs on port 5002.
MySQL uses port 3306 inside Docker and 3307 locally.

The database is initialized using backoffice/init_db.py
after the Product API becomes available.

Do not commit the .env file.

## Testing

```bash
python -m unittest discover -s tests -p "test_auth.py" -v
python -m unittest discover -s tests -p "test_users.py" -v
```

Latest verified results:

- Authentication and authorization: 10 passed.
- User management: 6 passed.

Tests use temporary SQLite databases.

## Limitations

The project runs locally using the Flask development server.
HTTPS is not required for this project.
Production deployment should use HTTPS and stronger deployment controls.

Full service integration must be verified with the team.
