# 01 - Backend Foundation

## Purpose
This document describes the initial foundation of the SentinelCore backend and the first technical decisions made to start the project on the right footing.

---

## What was done

### 1. Initial backend structure
The `backend/` directory was created, separate from the frontend, to keep the API and the server-side logic clearly delimited.

Current relevant structure:

```text
backend/
├── .venv/
├── app/
│   ├── api/
│   │   └── routes/
│   │       └── health.py
│   └── main.py
├── tests/
├── .env.example
├── pyproject.toml
└── README.md
```

---

### 2. A dedicated virtual environment for the backend
A separate Python virtual environment is used, in `backend/.venv`.

Reasons:
- isolating the backend's dependencies
- avoiding conflicts with the system's global Python
- better control over the installed packages

---

### 3. Configuring the Python project with **pyproject.toml**
The backend was initialized as a modern Python project using **pyproject.toml**.

This file defines:
- the build system
- the project name
- the version
- the minimum Python version
- the initial minimal dependencies

Dependencies installed at this stage:
- fastapi
- uvicorn[standard]

---

### 4. Installing the backend in editable mode
Commands run:
- `pip install -e .`
- `python -m pip install -e .`

Purpose:
- installing the local project into the virtual environment
- being able to work iteratively, without a full reinstall after every change

---

### 5. The first working FastAPI application
`app/main.py` was created, with a minimal FastAPI application.

At first, the `/health` endpoint was defined directly in `main.py`; it was then moved to a separate router to keep the structure clean.

---

### 6. Separating the routes
A minimal router structure was introduced:
- `app/main.py` - the application's entry point
- `app/api/routes/health.py` - a dedicated router for the health check

This separation prepares the project to grow without crowding the main file.

---

### 7. A working health endpoint
The endpoint implemented:
- GET /health
The response returned:
- {"status": "ok"}

This endpoint confirms that:
- the application starts
- the server responds correctly
- the minimal backend structure works

---

### 8. Starting the backend locally
The backend was started locally with:
- python -m uvicorn app.main:app --reload
This is the project's standard local command at this point.

---

## Problems encountered and solutions

### Problem 1: invalid **pyproject.toml**
The first attempt to install the project failed with a TOML parse error.
Cause:
- invalid syntax in `pyproject.toml`, because of a missing quote
Solution:
- the file was corrected and validated
- the editable install worked after the fix

---

### Problem 2: **uvicorn** run from the wrong context
The first server run failed with `ModuleNotFoundError: No module named 'fastapi'`, even though FastAPI was installed in the virtual environment.
Cause:
- the `uvicorn...` command used the wrong executable / the wrong system context
Solution:
- the server was run with `python -m uvicorn app.main:app --reload`
- this way, the Python interpreter from `.venv` is used

---

## What was learned at this stage
This stage clarified the following concepts:
- the role of `pyproject.toml`
- the difference between the global Python and the virtual environment's Python
- the importance of running Python tools through `python -m...`
- the separation between the application's entry point and dedicated routers
- the role of a health check endpoint in validating the backend foundation

---

## State at the end of the stage
At the end of this stage, the SentinelCore backend has:
- a configured Python project
- the minimal dependencies installed
- a working virtual environment
- a working FastAPI application
- a separate router for `/health`
- a validated local startup

---

## Next step
The next step after this foundation is configuring the database connection and defining the application's first real model.

### 9. Local PostgreSQL with Docker Compose
A local PostgreSQL service was configured with Docker Compose.

Purpose:
- a reproducible environment
- a controlled local setup
- a foundation for developing the backend and testing the models

The local database was started and checked successfully.

### 10. Testing a real database connection
The real connection to PostgreSQL was validated by running a simple query:

```sql
SELECT 1
```

The result confirmed:
- a working PostgreSQL server
- a valid connection URL
- a working **psycopg** driver
- a correct connection through SQLAlchemy

### 11. The first ORM model: **User**
The application's first real model was introduced: **User**

Fields defined:
- id
- username
- email
- hashed_password
- is_active
- created_at
- updated_at
Important constraints:
- unique username
- unique email
- required fields for the essential data
This model is the first central entity of the SentinelCore system.

### 12. Creating the first database table
The **users** table was created in PostgreSQL with:
```python
Base.metadata.create_all(bind=engine)
```
The result was checked directly in PostgreSQL with:
- \dt
- \d users
It confirmed that the table and the columns defined in the model exist.

### 13. Problem encountered: inconsistent imports
On the first attempt, the **users** table was not created, even though the model existed.
Cause:
- the project used inconsistent imports:
  - some starting from **app...**
  - others starting directly from **core...** or **models...**
This loaded the modules separately and produced different instances of **Base**, so **create_all()** did not see the **User** model.
Solution:
- imports were standardized on the absolute form, starting from **app**
- for example:
  - from app.core.database import Base
  - from app.models.user import User
This decision must be kept consistently across the whole backend.

### 14. Current state of the backend
At this point the backend has:
- a working FastAPI application
- a working health check
- configuration through .env
- a working PostgreSQL connection
- an initial ORM layer
- the User model
- the users table, created and validated

## Extending the backend foundation: schemas, services and the first real authentication flow

### 15. Pydantic schemas for the user
The `app/schemas/` directory and `app/schemas/user.py` were created.

Two initial schemas were defined:
- `UserCreate` - the input needed to create a user
- `UserRead` - the output sent to the client

Purpose of this separation:
- a clear difference between the ORM model and the API contract
- control over the data accepted in requests
- control over the data returned in responses
- explicitly excluding the `hashed_password` field from API responses

### 16. A dependency for the DB session, and password hashing
`app/api/deps.py` was created, with the `get_db()` dependency that provides the database session to endpoints.
`app/core/security.py` got the `hash_password()` function, based on `pwdlib`.

Purpose:
- passwords are never stored in raw form
- hashing is centralized in one dedicated place
- the security logic is not scattered across endpoints

### 17. A service layer for the user
The `app/services` directory and `app/services/user_service.py` were created.

Functions defined:
- `get_user_by_email()`
- `get_user_by_username()`
- `create_user()`

Purpose of the `services` layer:
- moving business logic out of the endpoints
- a clear separation between the route, DB access and business rules
- preparing the architecture for later growth

### 18. The first real endpoint: register
`app/api/routes/auth.py` was created.

The endpoint introduced:

```http
POST /auth/register
```
It:
- takes `UserCreate` input
- uses `get_db()` for the database session
- checks whether a user with the same email exists
- checks whether a user with the same username exists
- creates the user if the data is valid and unique
- returns the user's data through the `UserRead` schema

### 19. Validating the register flow
The registration flow was tested through Swagger UI (`/docs`).
Confirmed results:
- user created successfully -> `201 Created`
- attempt to create a duplicate user -> `400 Bad Request`
- the `/health` endpoint keeps working alongside
This confirms the backend's first complete end-to-end flow:
- HTTP request
- input validation
- DB access
- business logic
- password hashing
- persistence in PostgreSQL
- a controlled response model

### 20. Current relevant backend structure
```text
backend/app/
├── api/
│   ├── deps.py
│   └── routes/
│       ├── auth.py
│       └── health.py
├── core/
│   ├── config.py
│   ├── database.py
│   └── security.py
├── models/
│   └── user.py
├── schemas/
│   └── user.py
├── services/
│   └── user_service.py
└── main.py
```

### 21. Current state of the backend
At this point the backend has:
- a working FastAPI application
- the `/health` endpoint
- the `POST /auth/register` endpoint
- configuration through `.env`
- a working PostgreSQL connection
- the `User` ORM model
- the `users` table, created and validated
- password hashing
- a `schemas` layer
- a `services` layer
- a first real, validated user creation flow

## Extending the backend foundation: login and JWT

### 22. Extending security with password verification
`app/core/security.py` was extended with the `verify_password()` function.

Purpose:
- comparing a password entered by the user with the hashed value stored in the database
- keeping password verification separate from endpoints and services
- keeping the security responsibilities in one dedicated module
This function complements `hash_password()` and makes the authentication flow possible.

### 23. The login schema
`app/schemas/user.py` was extended with the `UserLogin` schema.

It defines the data needed to authenticate:
- `email`
- `password`

Purpose:
- a clear separation between the register contract and the login contract
- validating the authentication input with Pydantic

### 24. The token schema
`app/schemas/user.py` was also extended with the `Token` schema.
It defines the login endpoint's response:
- `access_token`
- `token_type`

Purpose:
- standardizing the authentication response
- preparing to use the JWT on protected endpoints later

### 25. Extending the application settings for JWT
`.env.example` and `.env` were extended with JWT settings:
- `SECRET_KEY`
- `ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_TIME`
`app/core/config.py` was updated to read these values.

Purpose:
- configuring token issuance in one central place
- avoiding hardcoded security values in the code

### 26. Generating the JWT
`app/core/security.py` was extended with the `create_access_token()` function.

It:
- builds the token payload
- includes the `sub` claim
- includes the `exp` claim
- signs the token using the configuration from `Settings`

Purpose:
- issuing a valid JWT after a successful authentication
- preparing the base for protected endpoints

### 27. Authentication in the service layer
`app/services/user_service.py` was extended with the `authenticate_user()` function.

It:
- looks up the user by email
- checks the password with `verify_password()`
- returns the user when authentication succeeds
- returns `None` when authentication fails

Purpose:
- keeping the authentication logic out of the endpoint
- reusing the logic in a clear, testable way

### 28. The login endpoint
`app/api/routes/auth.py` was extended with the endpoint:
```http
POST /auth/login
```
It:
- takes `UserLogin` input
- uses the DB session through `get_db()`
- validates the credentials with `authenticate_user()`
- issues a JWT with `create_access_token()`
- returns a `Token` response

### 29. Validating the login flow
The authentication flow was tested through Swagger UI (`/docs`).

Confirmed results:
- valid login -> `200 OK`
- login with a wrong password -> `401 Unauthorized`
The response for a valid login includes:
- `access_token`
- `token_type = "bearer"`
This confirms the authentication flow works end to end:
- input validation
- checking the user in the DB
- checking the hashed password
- generating the JWT
- a standardized response for the client

### 30. Current state of the backend
At this point the backend has:
- a working FastAPI application
- the `/health` endpoint
- the `POST /auth/register` endpoint
- the `POST /auth/login` endpoint
- configuration through `.env`
- a working PostgreSQL connection
- the `User` ORM model
- the `users` table, created and validated
- password hashing and verification
- JWT generation
- a `schemas` layer
- a `services` layer
- a complete register flow
- a complete login flow

### Practical note
At this stage, the JWT uses the user's email as its `subject` (`sub`). This is enough for the MVP; the token's main identifier can be revisited later if a stricter strategy is needed.

## Extending the backend foundation: current user and RBAC (Role-Based Access Control)

### 31. Decoding the JWT
`app/core/security.py` was extended with the `decode_access_token()` function.

It:
- decodes the JWT
- validates the token's signature
- validates the token's expiry
- returns the payload when the token is valid

Purpose:
- actually consuming the token issued at login
- preparing the protected endpoints
- keeping the JWT logic separate from the rest of the application

### 32. A dependency for the current user
`app/api/deps.py` was extended with:
- `oauth2_scheme`
- `get_current_user()`

Their role:
- extracting the Bearer token from the request
- validating the token
- extracting the user's identity from the `sub` claim
- looking up the real user in the database
- returning the current user when authentication is valid

At this stage, the `sub` claim holds the user's email.

### 33. The first protected endpoint
`app/api/routes/users.py` was created.

The endpoint introduced:
```http
GET /users/me
```
It:
- requires a valid JWT
- uses `get_current_user()`
- returns the authenticated user through the `UserRead` schema
Purpose:
- validating that the token is actually consumed
- confirming that authentication works not only when the token is issued, but also when it is used

### 34. The RBAC foundation
The `User` model was extended with a `role` field.
Roles are defined by the `UserRole` enum, with the values:
- `user`
- `admin`
- `security_analyst`
- `owner`
Purpose:
- introducing role-based access control
- clearly separating user types from the MVP on
- preparing the system for endpoints that differ by role

### 35. Resetting the local database for the schema change
To add the `role` column to the `users` table, the local database was reset.
A local reset through Docker Compose was used, because the project does not yet manage schema changes with Alembic migrations.
This approach is acceptable at this stage, since the local data has no operational value yet.

### 36. A default role for new users
When a new user is created through the register flow, the role defaults to:
```text
user
```
This defines the standard behavior for regular users and avoids accidentally granting elevated privileges.

### 37. Exposing the role in the output schema
The `UserRead` schema was extended with the `role` field.

Purpose:
- visibility of the user's role in API responses
- validating the RBAC behavior properly
- preparing the interface to show the role in the frontend later

### 38. Role-based authorization
`app/api/deps.py` was extended with the `require_role()` function.

It:
- takes one or more allowed roles
- checks the authenticated user's role
- returns `403 Forbidden` when the user has no access
- lets the request continue when the role is accepted

Purpose:
- separating authentication from authorization
- defining a reusable mechanism for protecting endpoints

### 39. An admin-only endpoint
`app/api/routes/users.py` was extended with the endpoint:
```http
GET /users/admin-only
```
It:
- requires an authenticated user
- allows access only for the authorized roles (`admin` and `owner` in the current implementation)
- returns a valid response only when the user has the required permission

### 40. Validating the RBAC behavior
The RBAC behavior was tested with authenticated requests.
Confirmed results:
- a user with the `user` role -> `403 Forbidden`
- a user with the `admin` role -> `200 OK`

This confirms:
- the `get_current_user()` dependency works correctly
- the `require_role()` dependency works correctly
- authentication and authorization are clearly separated

### 41. Current state of the backend
At this point the backend has:
- a working FastAPI application
- the `/health` endpoint
- the `POST /auth/register` endpoint
- the `POST /auth/login` endpoint
- the `GET /users/me` endpoint
- the `GET /users/admin-only` endpoint
- configuration through `.env`
- a working PostgreSQL connection
- the `User` ORM model
- the `users` table, created and validated
- password hashing and verification
- JWT generation and decoding
- a `schemas` layer
- a `services` layer
- a complete register flow
- a complete login flow
- identifying the current user from the token
- a working RBAC foundation

### Practical note on testing protected endpoints
In the current implementation, the login endpoint takes JSON input, not a standard OAuth2 form. Because of that, the `Authorize` mechanism in Swagger UI does not fully match the login flow, and the protected endpoints were tested with manual requests (`curl`).

This is an integration limit of the interactive documentation, not a backend problem.

## Extending the backend foundation: Audit Logging

### 42. The `AuditLog` model
The `AuditLog` ORM model was created in:

```text
app/models/audit_log.py
```
This model is the base of SentinelCore's audit mechanism.

The purpose of auditing is to record the important actions in the system, especially those related to authentication, access and security-relevant events.

The `AuditLog` model has these fields:
- `id`
- `event_type`
- `user_id`
- `email`
- `message`
- `created_at`

### 43. Audit event types

The `AuditEventType` enum was defined.

The initial events are:

- `USER_REGISTERED`
- `LOGIN_SUCCESS`
- `LOGIN_FAILED`
- `ADMIN_ENDPOINT_ACCESSED`

Purpose:

- avoiding values typed by hand in several places
- reducing the risk of typos
- a controlled definition of the audit event types

Note:

At this stage, the enum values are stored in the database as the enum member names, for example `USER_REGISTERED`, not in the lowercase form `user_registered`. This behavior is acceptable for the MVP.

### 44. Creating the `audit_logs` table

The `audit_logs` table was created in PostgreSQL with the temporary mechanism:

```python
Base.metadata.create_all(bind=engine)
```

For SQLAlchemy to detect the model, `AuditLog` was imported in `app/main.py`.

The table was checked in PostgreSQL with:

```text
\dt
\d audit_logs
```

The result confirmed the `audit_logs` table and its foreign key to the `users` table.

### 45. Structure of the `audit_logs` table

The `audit_logs` table contains:

- `id` - the event's unique identifier
- `event_type` - the type of audit event
- `user_id` - an optional reference to the user
- `email` - the email tied to the event, useful especially for failed logins
- `message` - a human-readable description of the event
- `created_at` - when the event happened

The `user_id` field is optional because some events, such as a failed login with an unknown email or a wrong password, can exist without a valid authenticated user.

### 46. The audit service

The file created:

```text
app/services/audit_service.py
```

It contains the function:

```text
create_audit_log()
```

The service centralizes the logic for creating audit events.

This avoids duplicating code like:

- creating an `AuditLog` object
- `db.add(...)`
- `db.commit()`
- `db.refresh(...)`

across several endpoints.

### 47. Auditing the register flow

The endpoint:
```http
POST /auth/register
```
was extended so that, after a user is created successfully, it creates an audit event of type `USER_REGISTERED`.

This event confirms that user registration is tracked in the system.

### 48. Auditing successful logins

The endpoint:
```http
POST /auth/login
```
creates an audit event of type `LOGIN_SUCCESS` when authentication is valid.

This event confirms that successful logins are tracked in the system.

### 49. Auditing failed logins

The endpoint:
```http
POST /auth/login
```
creates an audit event of type `LOGIN_FAILED` when authentication fails.

This case matters because failed login attempts can later become the base for security detections, such as brute force or suspicious activity.

Here, the audit log can contain the attempted email even when there is no valid authenticated user.

### 50. Auditing the admin-only endpoint

The endpoint:
```http
GET /users/admin-only
```
creates an audit event of type `ADMIN_ENDPOINT_ACCESSED` when a user with an allowed role accesses it.

At this stage, allowed access is audited. Access refused with `403 Forbidden` is not audited yet.

### 51. Validating the audit in the database

The audit was validated in PostgreSQL with the query:
```sql
SELECT id, event_type, user_id, email, message, created_at
FROM audit_logs
ORDER BY id;
```

These events were confirmed:
- `USER_REGISTERED`
- `LOGIN_SUCCESS`
- `LOGIN_FAILED`
- `ADMIN_ENDPOINT_ACCESSED`

This confirms that auditing works for real application flows.

### 52. Current state after Audit Logging

At this point the backend has:
- a working FastAPI application
- the `/health` endpoint
- the `POST /auth/register` endpoint
- the `POST /auth/login` endpoint
- the `GET /users/me` endpoint
- the `GET /users/admin-only` endpoint
- configuration through `.env`
- local PostgreSQL through Docker Compose
- the `User` ORM model
- the `AuditLog` ORM model
- the `users` table
- the `audit_logs` table
- password hashing and verification
- JWT generation and decoding
- identifying the current user from the token
- a working RBAC foundation
- working audit logging for register, login and admin access

## Extending the backend foundation: Audit Logs API

### 53. The `AuditLogRead` schema

The file created:

```text
app/schemas/audit_log.py
```

It defines the `AuditLogRead` schema, used for the API responses that expose audit events.

Purpose:

- separating the `AuditLog` ORM model from the API contract
- controlling the fields returned to the client
- preparing the audit logs for display in future dashboards

### 54. Listing audit logs in the service

`app/services/audit_service.py` was extended with the function:

```text
list_audit_logs()
```

It:

- reads the audit events from the database
- orders them by descending `created_at`
- applies a limit, to avoid returning the whole table

### 55. The audit logs endpoint

The file created:

```text
app/api/routes/audit.py
```

The endpoint introduced:

```http
GET /admin/audit-logs
```
It lets clients read the audit events through the API.

The endpoint accepts the `limit` parameter, to control how many results are returned.

### 56. Protecting the audit endpoint with RBAC

`GET /admin/audit-logs` is protected by `require_role(...)`.

The allowed roles are:

- `admin`
- `owner`
- `security_analyst`

A standard user with the `user` role cannot access this endpoint.

### 57. Validating the audit endpoint

The endpoint was tested with `curl`.

Confirmed results:

- a user with the `admin` role -> `200 OK`
- a user with the `user` role -> `403 Forbidden`

This confirms:

- listing audit logs through the API
- the endpoint's RBAC protection
- the correct separation between a regular user and the privileged roles

### 58. Current state after the Audit Logs API

At this point the backend has:

- audit logs stored in PostgreSQL
- audit logs readable through the API
- the `GET /admin/audit-logs` endpoint
- RBAC protection for access to audit logs
- functional validation for an admin and a regular user

## Extending the backend foundation: Security Events

### 59. The `SecurityEvent` model

The `SecurityEvent` ORM model was created in `app/models/security_event.py`.

This model is the first security event layer of the SentinelCore platform.

Unlike `AuditLog`, which records the system's actions as facts, `SecurityEvent` holds the events relevant to security and SIEM-light.

The `SecurityEvent` model has these fields:

- `id`
- `event_type`
- `severity`
- `user_id`
- `email`
- `source`
- `message`
- `created_at`

### 60. The difference between Audit Logs and Security Events

In SentinelCore, the two concepts are separate:

**Audit Logs**
Audit logs answer the question:

```text
What happened in the system?
```

Examples:
- a user was created
- a successful login
- a failed login
- an admin endpoint was accessed

**Security Events**
Security events answer the question:

```text
Which events matter for security?
```

Examples:
- a failed login with `warn` severity
- a successful login with `info` severity
- admin access with `info` severity

This separation matters because the audit is the raw journal, while security events are the interpretation layer for SIEM-light.

### 61. Security event types

The `SecurityEventType` enum was defined.

The initial events are:
- `USER_REGISTERED`
- `LOGIN_SUCCESS`
- `LOGIN_FAILED`
- `ADMIN_ACCESS`

They cover the first real flows that already exist in the backend:
- register
- successful login
- failed login
- admin access

### 62. Security severities

The `SecuritySeverity` enum was defined.

The initial severities are:
- `INFO`
- `WARN`
- `INCIDENT`

At this stage they are used as:
- `INFO` for normal but relevant events
- `WARN` for a failed login

The `INCIDENT` severity is ready for more serious future events, such as brute-force detections or suspicious behavior.

### 63. Creating the `security_events` table

The `security_events` table was created in PostgreSQL with the temporary mechanism:

```python
Base.metadata.create_all(bind=engine)
```

For SQLAlchemy to detect the model, `SecurityEvent` was imported in `app/main.py`.

The table was checked in PostgreSQL with:

```text
\dt
\d security_events
```

### 64. The security events service

The file created:

```text
app/services/security_event_service.py
```

It contains the functions:

```text
create_security_event()
list_security_events()
```

The service centralizes the logic for creating and reading security events.

`create_security_event()` saves an event with:
- an event type
- a severity
- an optional associated user
- an optional associated email
- a source
- a descriptive message

`list_security_events()` reads the security events in descending order of when they happened.

### 65. The `SecurityEventRead` schema

The file created: `app/schemas/security_event.py`.

It defines the `SecurityEventRead` schema.

Purpose:
- separating the ORM model from the API response
- controlling the fields returned to the client
- preparing the data for future security dashboards

### 66. The security events endpoint

The file created: `app/api/routes/security.py`.

The endpoint introduced: `GET /security/events`.

It lets clients read the security events through the API.

The endpoint accepts the `limit` parameter, to bound the number of events returned.

### 67. Protecting the security events endpoint with RBAC

`GET /security/events` is protected by `require_role(...)`.

The allowed roles are:
- `admin`
- `owner`
- `security_analyst`

A standard user with the `user` role has no access to this endpoint.

### 68. Adding security events to the existing flows

Security events were added to these flows:

**Register**
Creating a new user creates the `USER_REGISTERED` event, with `INFO` severity.

**Successful login**
A successful authentication creates the `LOGIN_SUCCESS` event, with `INFO` severity.

**Failed login**
A failed authentication creates the `LOGIN_FAILED` event, with `WARN` severity.
This event matters because it can later become the base for brute-force detections.

**Admin access**
Accessing the admin-only endpoint creates the `ADMIN_ACCESS` event, with `INFO` severity.

### 69. Validating `GET /security/events`

The endpoint was tested with `curl`.

Confirmed results:
- a user with an allowed role -> `200 OK`
- the response contains real security events
- the events are returned as JSON
- the severities appear correctly as `info` and `warn`

Events confirmed in the response:
- `user_registered`
- `login_success`
- `login_failed`
- `admin_access`

### 70. Current state after the Security Events Foundation

At this point the backend has:

- a working FastAPI application
- the `/health` endpoint
- the `POST /auth/register` endpoint
- the `POST /auth/login` endpoint
- the `GET /users/me` endpoint
- the `GET /users/admin-only` endpoint
- the `GET /admin/audit-logs` endpoint
- the `GET /security/events` endpoint
- configuration through `.env`
- local PostgreSQL through Docker Compose
- the `User` ORM model
- the `AuditLog` ORM model
- the `SecurityEvent` ORM model
- the `users` table
- the `audit_logs` table
- the `security_events` table
- password hashing and verification
- JWT generation and decoding
- identifying the current user from the token
- a working RBAC foundation
- working audit logging
- working security events
- a first working SIEM-light layer

## Extending the backend foundation: Alembic Migrations

### 71. Moving from `create_all()` to migrations

Until this stage, the database schema was created temporarily with `Base.metadata.create_all(bind=engine)`.

This mechanism was useful to validate the models at first and to understand the link between SQLAlchemy and PostgreSQL.

Once the main models (`User`, `AuditLog`, `SecurityEvent`) existed, the mechanism was removed from `app/main.py`.

From now on, the database schema is managed by Alembic.

### 72. Why Alembic

Alembic was introduced for:
- versioning the database schema
- avoiding repeated local resets
- managing future model changes through migrations
- bringing the project closer to a real backend development workflow
- separating the application's responsibility from the DB schema's

The FastAPI application no longer has to create tables at startup.

### 73. Initializing Alembic

Alembic was initialized in the backend.

Created:
- `alembic.ini`
- the `migrations/` directory
- the `migrations/versions/` directory
- `migrations/env.py`
- the migration template

### 74. Configuring Alembic's database connection

In `alembic.ini`, the connection to the local PostgreSQL was configured as:

```ini
sqlalchemy.url = postgresql+psycopg://sentinelcore:sentinelcore@localhost:5432/sentinelcore
```

This lets Alembic connect to the local database to generate and apply migrations.

> Update ("My account" stage): the URL is no longer written in `alembic.ini`. `migrations/env.py` takes it from `settings.database_url`, that is from `DATABASE_URL` (environment or `.env`), the same setting the application uses. Before, `DATABASE_URL=... alembic upgrade head` was ignored and the migration always ran against the `sentinelcore` database.

### 75. Connecting Alembic to the SQLAlchemy models

In `migrations/env.py`, Alembic was connected to the SQLAlchemy metadata.

`Base` was imported with `from app.core.database import Base`, along with the modules holding the main models:

```python
from app.models import audit_log, security_event, user  # noqa: F401
```

The import is needed even though the modules are not used directly: just by being imported, the models register themselves in `Base.metadata`. Without it, `--autogenerate` sees an empty schema and would propose dropping every table. The `# noqa: F401` comment stops Ruff from removing the import as unused.

Then `target_metadata` was set to `target_metadata = Base.metadata`.

This lets `--autogenerate` compare the SQLAlchemy models with the real schema in the database.

### 76. Resetting the local database for the initial migration

Since the environment is still local and the data has no operational value, the database was reset before the initial migration.

Commands used:
```bash
docker compose down -v
docker compose up -d
```

This reset made it possible to start from an empty PostgreSQL database, so the initial schema is created solely by Alembic.

### 77. Generating the initial migration

The initial migration was generated with:

```bash
python -m alembic revision --autogenerate -m "initial schema"
```

Alembic detected the models and generated a migration file in `migrations/versions`.

The initial migration contains the schema for:
- `users`
- `audit_logs`
- `security_events`
- the related enum types
- the indexes defined on the models
- the foreign keys between the tables

### 78. Applying the initial migration

The initial migration was applied with `python -m alembic upgrade head`.

After it ran, Alembic also created the `alembic_version` table.

It stores the current version of the database schema.

### 79. Checking the result in PostgreSQL

The database schema was checked in PostgreSQL with `SELECT * FROM alembic_version;`.

The result confirmed that the database is at the version of the initial migration.

### 80. The standard workflow for future schema changes

From now on, every change to the SQLAlchemy models goes through Alembic.

The standard workflow is:

```bash
python -m alembic revision --autogenerate -m "describe the change"
python -m alembic upgrade head
```

Generated migrations must be reviewed by hand before they are applied.

`--autogenerate` helps, but it does not replace the developer's own reasoning.

### 81. Current state after Alembic

At this point the backend has:

- a working FastAPI application
- local PostgreSQL through Docker Compose
- the database schema managed by Alembic
- `create_all()` removed from `main.py`
- the initial migration generated and applied
- the `alembic_version` table created
- the `users`, `audit_logs` and `security_events` tables created by migration
- a mature workflow for future DB schema changes

## Extending the backend foundation: Tests Foundation

### 82. Automated tests

The first automated test foundation for the SentinelCore backend was introduced.

The goal of this stage is to move from manual testing with `curl` / Swagger to automated validation of the main flows.

Dependencies added:
- `pytest`
- `httpx`

They make it possible to run automated tests and to use `TestClient` to test the FastAPI application.

### 83. Configuring `pyproject.toml` for tests

`pyproject.toml` was updated for testing.

The configuration added:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

Purpose:
- tests are looked up in the `tests` directory
- absolute imports such as `from app...` work during tests

Explicit discovery of the Python package was configured too:
```toml
[tool.setuptools.packages.find]
include = ["app*"]
exclude = ["migrations*", "tests*"]
```

This was needed because, after Alembic was added, `setuptools` detected both `app` and `migrations` as top-level packages.

### 84. A separate database for tests

A separate database was created for tests: `sentinelcore_test`.

Purpose:
- the tests do not change the development database
- the test data is isolated
- the tests can create and delete data with no risk to the main local environment

The variable added:
```env
TEST_DATABASE_URL=postgresql+psycopg://sentinelcore:sentinelcore@localhost:5432/sentinelcore_test
```
in the local configuration and in `.env.example`.

### 85. `tests/conftest.py`

The file created: `tests/conftest.py`.

It defines reusable fixtures for the tests.

Main elements:
- `test_engine`
- `TestingSessionLocal`
- the `db_session` fixture
- the `client` fixture

Purpose:
- connecting the tests to the `sentinelcore_test` database
- creating the tables before a test
- dropping the tables after a test
- overriding the `get_db` dependency
- running requests through `TestClient`

### 86. Overriding `get_db`

In tests, the real `get_db()` dependency is overridden with a test session.

Purpose:
- the endpoints use the test database
- the application logic is tested almost as in reality
- the tests never touch the main database

This makes it possible to test FastAPI endpoints without starting a separate HTTP server.

### 87. A test for the `/health` endpoint

The test created: `tests/test_health.py`.

It checks the endpoint:
```http
GET /health
```

Expected result:
```json
{"status": "ok"}
```
This test confirms that the FastAPI application imports correctly and that the health router works.

### 88. Tests for register

The file created: `tests/test_auth.py`.

These scenarios were validated:

**Valid register**
Endpoint tested:
```http
POST /auth/register
```

Expected result:
- status `201 Created`
- a user created with `username` and `email`
- `hashed_password` is not returned in the response

**Register with a duplicate email**

Expected result:
- status `400 Bad Request`
- message: `Email already registered`

### 89. Tests for login

These scenarios were validated:

**Valid login**

Endpoint tested:
```http
POST /auth/login
```

Expected result:
- status `200 OK`
- the response contains `access_token`
- `token_type` is `bearer`

**Login with a wrong password**

Expected result:
- status `401 Unauthorized`
- message: `Invalid email or password`

### 90. Running the tests

The tests were run with:
```bash
python -m pytest
```

Confirmed result:
```text
5 passed
```

This confirms that the first round of automated tests works.

### 91. Current state after Tests Foundation Phase 1

At this point the backend has:
- an automated test for `/health`
- automated tests for register
- automated tests for login
- a separate database for tests
- a fixture for the test DB session
- an override for `get_db`
- a working `TestClient`
- automated runs through `pytest`

This marks the move from manual testing to a first automated safety net for the backend.

## Extending the backend tests: Tests Foundation Phase 2

### 92. The goal of testing phase 2

Once the basic endpoints (`/health`, register and login) were validated, the tests were extended to the application's protected routes.

This phase validates automatically:
- JWT authentication
- access to protected endpoints
- the behavior without a token
- role-based access control
- admin access to audit logs
- admin access to security events

This stage confirms that the IAM and RBAC mechanisms work not only by hand, but also in automated tests.

### 93. A new file for protected routes

The file created:
```text
tests/test_protected_routes.py
```

It contains tests for the endpoints that require authentication or special roles.

### 94. Helper functions for tests

`test_protected_routes.py` introduced helper functions to reduce duplicated code:

```python
register_user()
login_user()
auth_headers()
promote_user_to_admin()
```

These functions:
- quickly create a test user
- authenticate the user and obtain the JWT
- build the `Authorization` header
- promote a user to the `admin` role directly in the test database

### 95. Testing `/users/me`

The endpoint tested:

```http
GET /users/me
```

Scenarios validated:

**With a valid token**
Expected result:
- status `200 OK`
- the response contains the authenticated user's data
- `hashed_password` is not returned in the response

**Without a token**
Expected result:
- status `401 Unauthorized`

This test confirms the endpoint is protected and allows no anonymous access.

### 96. Testing `/users/admin-only`

The endpoint tested:
```http
GET /users/admin-only
```

Scenarios validated:

**Regular user**
Expected result:
- status `403 Forbidden`

This test confirms that an authenticated user without a suitable role cannot access the admin route.

**Admin user**
Expected result:
- status `200 OK`
- the response confirms the admin user
- the role returned is `admin`

This test validates the RBAC foundation.

### 97. Promoting the user to admin in tests

Since the application has no dedicated endpoint for changing a user's role yet, the promotion to admin is done directly in the test database:

```python
user.role = UserRole.ADMIN
db_session.commit()
```

This is acceptable in tests, because it is only test setup, not production logic.

In the real application, role changes will later go through controlled, audited administrative endpoints.

### 98. Testing the audit logs endpoint

The endpoint tested:

```http
GET /admin/audit-logs?limit=20
```

Scenario validated:
- an authenticated admin user
- status `200 OK`
- the response is a list

This test confirms that the authorized roles can read the audit logs through the API.

### 99. Testing the security events endpoint

The endpoint tested:

```http
GET /security/events?limit=20
```

Scenario validated:
- an authenticated admin user
- status `200 OK`
- the response is a list

This test confirms that the authorized roles can read the security events through the API.

### 100. Tests validated in Phase 2

This phase validated these scenarios:
```text
/users/me with token            -> 200
/users/me without token         -> 401
/users/admin-only regular user  -> 403
/users/admin-only admin         -> 200
/admin/audit-logs admin         -> 200
/security/events admin          -> 200
```

Together with the Phase 1 tests, the backend now has automated tests for:
```text
/health                         -> 200
/auth/register                  -> 201
/auth/register duplicate email  -> 400
/auth/login                     -> 200 + token
/auth/login wrong password      -> 401
/users/me with token            -> 200
/users/me without token         -> 401
/users/admin-only regular user  -> 403
/users/admin-only admin         -> 200
/admin/audit-logs admin         -> 200
/security/events admin          -> 200
```

### 101. Test results

The tests were run with:
```bash
python -m pytest -v
```

Confirmed result:

```text
11 passed
```

This confirms that the authentication, authorization and protected endpoint foundation is validated automatically.

### 102. Current state after Tests Foundation Phase 2

At this point the backend has:
- automated tests for the health check
- automated tests for register
- automated tests for login
- automated tests for protected endpoints
- automated tests for JWT access
- automated tests for access without a token
- automated tests for user/admin RBAC
- automated tests for the audit logs endpoint
- automated tests for the security events endpoint
- a separate database for tests
- an override for `get_db`
- test setup in `conftest.py`
- 11 passing automated tests

This stage marks the SentinelCore backend's move from manual testing to automated checks for the main IAM/RBAC flows.

## Backend CI Pipeline - Phase 1

### 103. CI for the backend

The first Continuous Integration workflow for the SentinelCore backend was introduced.

The goal of this stage is for the backend tests to run automatically in GitHub Actions whenever relevant code changes.

Until this stage, the tests ran locally with:

```bash
python -m pytest -v
```

With CI, the tests also run automatically on GitHub, which gives the backend a reproducible check.

### 104. The workflow file

The file created:

```text
.github/workflows/backend-ci.yml
```

It defines the pipeline that tests the backend.

The workflow is named:

```yaml
name: Backend CI
```

### 105. Workflow triggers

The workflow runs automatically on:

- `push` to the `main` branch
- `pull_request` to the `main` branch

The trigger is limited by `paths`, so the pipeline runs only when files relevant to the backend or to the CI workflow change.

The configuration used:

```yaml
on:
  workflow_dispatch:

  push:
    branches:
      - main
    paths:
      - "backend/**"
      - ".github/workflows/backend-ci.yml"

  pull_request:
    branches:
      - main
```

At first, the `paths` filter also applied to `pull_request`. It was removed later, so every pull request to `main` runs CI.

`workflow_dispatch` was kept, so the workflow can be run by hand from the GitHub Actions interface.

### 106. PostgreSQL as a service in GitHub Actions

Since the backend tests use the database, the workflow starts a PostgreSQL service automatically.

The service uses the image:

```yaml
postgres:16
```

The image was later aligned to `postgres:17`, the same version used locally in Docker Compose.

The main configuration:

```yaml
POSTGRES_USER: sentinelcore
POSTGRES_PASSWORD: sentinelcore
POSTGRES_DB: sentinelcore_test
```

The database used in CI is:

```text
sentinelcore_test
```

This keeps the same strategy as locally: the tests never run against the development database.

### 107. A health check for PostgreSQL

The workflow configures a health check for PostgreSQL:

```yaml
--health-cmd="pg_isready -U sentinelcore -d sentinelcore_test"
--health-interval=10s
--health-timeout=5s
--health-retries=5
```

It makes the job wait until PostgreSQL is ready before running the tests.

### 108. Environment variables for CI

The workflow defines the variables needed to run the application and the tests:

```yaml
TEST_DATABASE_URL: postgresql+psycopg://sentinelcore:sentinelcore@localhost:5432/sentinelcore_test
DATABASE_URL: postgresql+psycopg://sentinelcore:sentinelcore@localhost:5432/sentinelcore_test
SECRET_KEY: ci-test-secret-key-for-sentinelcore-minimum-32-bytes
ALGORITHM: HS256
ACCESS_TOKEN_EXPIRE_MINUTES: 30
```

`TEST_DATABASE_URL` is used by the automated tests.
`DATABASE_URL` is set so the application imports correctly in CI.
`SECRET_KEY` is set to a value long enough to avoid the warnings about the minimum recommended length for HMAC SHA256.

### 109. Workflow steps

The workflow runs these steps:

1. checkout the repository
2. set up Python
3. install the backend dependencies
4. run the backend tests

The main steps:

```yaml
- name: Checkout repository
  uses: actions/checkout@v5

- name: Set up Python
  uses: actions/setup-python@v6
  with:
    python-version: "3.12"

- name: Install backend dependencies
  working-directory: backend
  run: |
    python -m pip install --upgrade pip
    python -m pip install -e .

- name: Run backend tests
  working-directory: backend
  run: |
    python -m pytest -v
```

### 110. Problem encountered: missing `pydantic[email]`

On the first CI run, the workflow failed because the GitHub Actions environment did not have the support Pydantic needs to validate email fields.

The problem showed that the local environment had the dependencies available, but the project did not fully declare its requirements in `pyproject.toml`.

The dependency was added to `backend/pyproject.toml`.

Lessons from this stage:
- CI must be able to reproduce the project's environment from the versioned files alone
- the dependencies the application uses must be declared explicitly
- never rely on what happens to be installed in the local environment

### 111. JWT warning fixed

While the tests ran, PyJWT printed a warning about the HMAC key used for `HS256` being too short.

The problem came from:

```yaml
SECRET_KEY: test-secret-key-for-ci
```

Solution:

```yaml
SECRET_KEY: ci-test-secret-key-for-sentinelcore-minimum-32-bytes
```

After this change, the JWT warnings were gone.

### 112. The workflow's final result

After the fixes, the workflow runs correctly in GitHub Actions.

Confirmed result:

```text
11 passed
```

Tests validated in CI:

```text
/health -> 200
/auth/register -> 201
/auth/register duplicate email -> 400
/auth/login -> 200 + token
/auth/login wrong password -> 401
/users/me with token -> 200
/users/me without token -> 401
/users/admin-only regular user -> 403
/users/admin-only admin -> 200
/admin/audit-logs admin -> 200
/security/events admin -> 200
```

### 113. Current state after Backend CI Phase 1

At this point SentinelCore has:
- a GitHub Actions workflow for the backend
- PostgreSQL started as a service in CI
- the `sentinelcore_test` test database
- automatic installation of the backend dependencies
- automatic test runs with `pytest`
- 11 tests passing in CI
- a trigger limited by `paths`
- manual runs through `workflow_dispatch`
- GitHub actions updated to versions compatible with Node 24
- the JWT warning fixed with a stronger `SECRET_KEY`
- a green pipeline in GitHub Actions

This stage marks the backend's move from local testing to automated validation in a CI pipeline.

## Backend Code Quality CI - Ruff Phase 1

### 114. Ruff for code quality

`Ruff` was introduced to check the quality and the formatting of the Python code.

The goal of this stage is for the SentinelCore backend to be checked not only functionally, through tests, but also for style and structure.

Until this stage, CI validated:

```text
pytest -> the backend tests
```

With Ruff, CI also validates:

```bash
ruff check .
ruff format --check .
```

This marks the move from just running tests to a first automated code quality standard.

### 115. Configuring Ruff in `pyproject.toml`

The dependency added to `backend/pyproject.toml`:

```toml
"ruff",
```

The Ruff configuration was added too:

```toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = [
  "E",
  "F",
  "I",
  "B",
  "UP",
]
ignore = []

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
line-ending = "auto"
```

The selected rules:
- E -> Python style rules
- F -> Pyflakes errors: unused imports or variables
- I -> import order
- B -> common likely bugs, detected by flake8-bugbear
- UP -> modernizing Python code for newer versions

### 116. Ruff checks run locally

Before it was added to CI, Ruff was run locally:

```bash
python -m ruff check .
python -m ruff format --check .
```

At first, Ruff found several problems, even though the tests passed.

This confirmed the difference between:

- functional tests -> the application works
- linting -> the code meets the quality standard

The tests passed, but Ruff found style, modernization and best practice problems.

### 117. Problems found by Ruff

Ruff found these main categories of problems:
- B008 -> `Depends(...)` calls in default arguments
- B904 -> exceptions raised in `except` without `from`
- UP042 -> enums defined as `str` + `enum.Enum` instead of `StrEnum`

These problems did not break the application, but they pointed to places where the code could be modernized and clarified.

### 118. Modernizing dependency injection with `Annotated`

To fix the `B008` findings, the FastAPI endpoints were modernized with `typing.Annotated`.

Instead of the classic style:

```python
def read_current_user(current_user: User = Depends(get_current_user)) -> UserRead:
    return current_user
```

the modern style is used:

```python
def read_current_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    return current_user
```

The change was applied in:
- app/api/deps.py
- app/api/routes/auth.py
- app/api/routes/users.py
- app/api/routes/audit.py
- app/api/routes/security.py

Advantages:
- code closer to the modern FastAPI style
- no more Ruff `B008` warnings
- a clearer separation between the data type and the dependency injection mechanism
- code that is easier to check statically

### 119. Fixing the `B904` rule

In `app/api/deps.py`, Ruff flagged that an exception raised inside an `except` block should keep the original cause.

Instead of:

```python
except InvalidTokenError:
    raise credentials_exception
```

the code uses:

```python
except InvalidTokenError as exc:
    raise credentials_exception from exc
```

This makes the causal chain of errors clearer and helps debugging.

### 120. Moving enums to `StrEnum`

For the `UP042` rule, the enums defined with the combination:

```python
class UserRole(str, enum.Enum):
    ...
```

were modernized with:

```python
from enum import StrEnum
```

and:

```python
class UserRole(StrEnum):
    ...
```

The change was applied to:
- UserRole
- AuditEventType
- SecurityEventType
- SecuritySeverity

Files affected:
- app/models/user.py
- app/models/audit_log.py
- app/models/security_event.py

This modernization fits because the backend uses Python 3.12.

### 121. Ruff format

Ruff format was used to check the code's formatting:

```bash
python -m ruff format --check .
```

The local result confirmed the files are formatted correctly:

```text
32 files already formatted
```

This means the formatting standard is consistent across the backend.

### 122. Final local validation

After the problems were fixed, these were run locally:

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Final result:
- ruff check -> All checks passed
- ruff format --check -> passed
- pytest -> 11 passed

This confirms that the backend passes both the functional tests and the code quality rules.

### 123. Adding Ruff to GitHub Actions

After the local validation, Ruff was added to the GitHub Actions workflow.

In `.github/workflows/backend-ci.yml`, after the dependencies are installed and before the tests run, these steps were added:

```yaml
- name: Run Ruff lint
  working-directory: backend
  run: |
    python -m ruff check .

- name: Run Ruff format check
  working-directory: backend
  run: |
    python -m ruff format --check .
```

The current order of the backend pipeline is:
- install dependencies
- ruff check
- ruff format --check
- pytest

The order is deliberate: the code must meet the quality standard before the tests run.

### 124. The result in CI

The GitHub Actions workflow was run after Ruff was added.

Confirmed result:

- Ruff lint -> passed
- Ruff format check -> passed
- pytest -> 11 passed

The backend pipeline is green.

### 125. Current state after Ruff Phase 1

At this point the SentinelCore backend has:
- automated local tests
- automated tests in GitHub Actions
- PostgreSQL as a service in CI
- 11 tests passing in CI
- Ruff installed and configured
- automated linting with `ruff check`
- automated formatting checks with `ruff format --check`
- code modernized with `Annotated`
- enums modernized with `StrEnum`
- the `B904` rule fixed properly
- a green CI pipeline for tests and code quality

This stage introduces the first real layer of code quality automation in SentinelCore.

## Backend Security Checks - Phase 1

### 126. Security checks for the backend

The first layer of automated security checks for the SentinelCore backend was introduced.

Until this stage, the pipeline validated:

```bash
ruff check .
ruff format --check .
pytest
```

After this stage, the pipeline also validates:

```bash
bandit
gitleaks
```

The goal of this phase is to check the project not only for function and style, but also for basic security.

### 127. Bandit

`Bandit` was introduced to scan the Python code.

Bandit detects common security problems in Python source code.

The dependency added to `backend/pyproject.toml`:

```toml
"bandit[toml]",
```

The `[toml]` variant was used so Bandit can be configured through `pyproject.toml`.

### 128. Configuring Bandit

The configuration added to `backend/pyproject.toml`:

```toml
[tool.bandit]
exclude_dirs = ["tests", ".venv", "migrations"]
skips = []
```

Excluded:
- tests -> tests may contain hardcoded test passwords or values
- .venv -> the virtual environment must not be scanned
- migrations -> Alembic migrations are not application logic

To begin with, the Bandit scan focuses on the application code in `app/`.

### 129. Running Bandit locally

Bandit was run locally from the `backend` directory with:

```bash
python -m bandit -r app -c pyproject.toml
```

At first, Bandit reported one low severity issue:

```text
B106: hardcoded_password_funcarg
Possible hardcoded password: 'bearer'
```

The reported location was in the login endpoint, at the response:

```python
return Token(access_token=access_token, token_type="bearer")
```

### 130. Handling the Bandit B106 false positive

The `B106` report was analyzed and classified as a false positive.

The value `bearer` is not a password, a real token or a secret. It is the standard OAuth2 value for the type of token returned to the client.

The fix was targeted, by adding the comment:

```python
return Token(
    access_token=access_token,
    # OAuth2 token type, not a password or secret.
    token_type="bearer",  # nosec B106
)
```

The important decision:
- the `B106` rule was not disabled globally
- the exception applies only to the line that was analyzed
- the rule stays active, to catch any real hardcoded passwords in the future

This is the right approach, because it avoids suppressing a useful rule across the whole project.

### 131. Validating Bandit after the fix

After the false positive was handled, these were run again:
- python -m ruff check .
- python -m ruff format --check .
- python -m bandit -r app -c pyproject.toml
- python -m pytest -v

Local result:
- ruff check -> All checks passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 11 passed

This confirms that the backend passes the functional checks as well as the Python quality and security checks.

### 132. Gitleaks

`Gitleaks` was introduced to scan the repository for secrets.

Gitleaks detects:
- passwords
- tokens
- API keys
- private keys
- hardcoded secrets
- accidentally exposed credentials

This check matters especially because SentinelCore is meant to become public once the repository is considered safe.

### 133. Local problem encountered with Docker on Fedora

On the first local run with Docker, Gitleaks did not scan the real repository.

The wrong output showed:
- 0 commits scanned
- scanned ~0 bytes
- fatal: not a git repository

This output was not accepted as valid, because `no leaks found` means nothing when `0` commits were scanned.

The problem was investigated by running an Alpine container:

```bash
docker run --rm -v "$(pwd):/repo" -w /repo alpine:latest ls -la
```

The result showed:

```text
Permission denied
```

The cause was the Docker/SELinux permissions on Fedora.

### 134. Fixing the SELinux problem with `:Z`

On Fedora, the Docker mount problem was fixed with the `:Z` option:

```bash
docker run --rm -v "$(pwd):/repo:Z" -w /repo alpine:latest ls -la
```

After this change, the container could see the repository correctly:
- .git
- .github
- backend
- frontend
- docs

The correct local Gitleaks command on Fedora becomes:

```bash
docker run --rm -v "$(pwd):/repo:Z" -w /repo zricethezav/gitleaks:latest
```

### 135. Validating Gitleaks locally

Once the mount problem was fixed, Gitleaks scanned the repository correctly.

Confirmed result:

```text
23 commits scanned
scanned ~280700 bytes
no leaks found
```

This confirms that Gitleaks scanned the available Git history, not just an empty directory.

### 136. Adding Bandit to GitHub Actions

After the local validation, Bandit was added to the backend workflow.

In `.github/workflows/backend-ci.yml`, Bandit runs after Ruff and before pytest:

```yaml
- name: Run Bandit security scan
  working-directory: backend
  run: |
    python -m bandit -r app -c pyproject.toml
```

The backend job's order becomes:
- install dependencies
- ruff check
- ruff format --check
- bandit
- pytest

The order is deliberate:
- first, the code quality is validated
- then the Python security scan runs
- then the functional tests run

### 137. Adding Gitleaks to GitHub Actions

Gitleaks was added to the workflow as a separate job.

The first version tested used:

```yaml
uses: gitleaks/gitleaks-action@v2
```

It worked, but produced an infrastructure warning about Node.js 20.

To remove the warning, Gitleaks was changed to run through Docker in CI:

```yaml
gitleaks:
  name: Run Gitleaks secret scan
  runs-on: ubuntu-latest

  steps:
    - name: Checkout repository
      uses: actions/checkout@v5
      with:
        fetch-depth: 0

    - name: Run Gitleaks with Docker
      run: |
        docker run --rm -v "$PWD:/repo" -w /repo zricethezav/gitleaks:latest detect --source=/repo --verbose
```

CI does not need the `:Z` option, which was specific to the local Fedora/SELinux environment.

### 138. Scanning the Git history

For the Gitleaks job, the checkout uses `fetch-depth: 0`.

This setting downloads the repository's full history into the runner.

Reason:
- Gitleaks must be able to scan the Git history too, not just the latest snapshot
- a secret committed in the past can be detected even if the current file was cleaned up

This matters for preparing the repository to be published later.

### 139. The final result in CI

After Bandit and Gitleaks were added, the GitHub Actions workflow ran successfully.

Confirmed result:

```text
Ruff lint -> passed
Ruff format check -> passed
Bandit security scan -> passed
Gitleaks secret scan -> passed
pytest -> 11 passed
```

The pipeline is green, with no relevant warnings.

### 140. Current state after Security Checks Phase 1

At this point the SentinelCore backend has:
- automated local tests
- automated tests in GitHub Actions
- PostgreSQL as a service in CI
- Ruff for linting and the format check
- Bandit for Python security scanning
- Gitleaks for secret scanning
- Gitleaks run locally through Docker with `:Z` on Fedora
- Gitleaks run in CI through Docker
- Git history scanning through `fetch-depth: 0`
- the Bandit false positive handled with a targeted `# nosec B106`
- 11 passing tests
- a green CI pipeline
- a pipeline with no relevant warnings

This stage introduces the first real DevSecOps layer in SentinelCore.

## Admin User Management - Phase 1

### 141. User administration

The first stage of user administration was introduced.

The goal of this phase is for users with an administrative role to be able to see the list of users in the system.

Endpoint introduced:

```http
GET /admin/users
```

This stage starts SentinelCore's Admin User Management area.

### 142. The purpose of `GET /admin/users`

The endpoint lists the users in the application.

Access is allowed only for the administrative roles:
- admin
- owner

A regular user cannot access this route.

This separation matters for the IAM/RBAC foundation, because user data must not be exposed to every authenticated account.

### 143. A service for listing users

The function added to `app/services/user_service.py`:

```python
def list_users(
    db: Session,
    limit: int = 50,
    offset: int = 0,
) -> list[User]:
    statement = select(User).order_by(User.id).offset(offset).limit(limit)
    return list(db.scalars(statement).all())
```

This function separates the database access from the API route's logic.

Purpose:
- keeping the routes as clean as possible
- reusing the listing logic in other parts of the application
- preparing for more advanced pagination in the future

### 144. A new route for user administration

The file created:

```text
app/api/routes/admin_users.py
```

The router uses the prefix:

```python
router = APIRouter(prefix="/admin/users", tags=["admin-users"])
```

The main endpoint introduced:

```python
@router.get("", response_model=list[UserRead])
def read_users(...)
```

It returns the list of users through the public `UserRead` schema.

### 145. Protecting the endpoint with RBAC

The endpoint is protected by the dependency:

```python
Depends(require_role(UserRole.ADMIN, UserRole.OWNER))
```

This means only users with the `ADMIN` or `OWNER` role can access the user list.

A regular user gets `403 Forbidden`.

This confirms that RBAC applies to the new administrative endpoints too, not only to the `/users/admin-only` test endpoint.

### 146. Using `Annotated` for dependency injection

The endpoint was written in the modern FastAPI style, with `typing.Annotated`.

This keeps the code consistent with the standards introduced in the Ruff stage and avoids the `B008` problem.

### 147. Basic pagination parameters

The endpoint accepts basic parameters:

```text
limit
offset
```

Configuration:

```python
limit: Annotated[int, Query(ge=1, le=200)] = 50
offset: Annotated[int, Query(ge=0)] = 0
```

This gives a simple foundation for pagination.

The maximum of `200` prevents overly large requests to the API.

### 148. An audit log for listing users

When an admin reads the user list, the application creates an audit log.

Event used:

```text
AuditEventType.ADMIN_ENDPOINT_ACCESSED
```

Message:

```text
Admin listed users
```

This decision matters because reading the user list is an administrative action and must be tracked.

In SentinelCore, administrative actions must be visible in the audit trail.

### 149. A security event for listing users

Besides the audit, the endpoint also creates a security event.

Event used: `SecurityEventType.ADMIN_ACCESS`

Severity: `SecuritySeverity.INFO`

Message: `Admin listed users`

This classification marks the action as an informational security event.

It is not an incident, but it is an action relevant to administrative visibility.

### 150. Registering the router in the application

The `admin_users` router was included in `app/main.py`.

The import `from app.api.routes import admin_users` was added, and the router was registered in the FastAPI application with `app.include_router(admin_users.router)`.

The endpoint is thus available in the application at `GET /admin/users`.

### 151. Automated tests for `GET /admin/users`

Tests were added to `tests/test_protected_routes.py`.

Scenarios validated:
- regular user -> 403 Forbidden
- admin user -> 200 OK + the user list

The first test confirms that a user without an administrative role cannot access the endpoint.

The second test confirms that an admin can read the user list and that the response does not expose `hashed_password`.

### 152. The regular user test

Scenario:
1. a regular user is created
2. the user logs in
3. the user tries to access GET /admin/users
4. the API answers 403

Expected result: `403 Forbidden`

This test validates the RBAC protection.

### 153. The admin user test

Scenario:
1. a user is created
2. the user is promoted to admin in the test database
3. the user logs in
4. the user accesses GET /admin/users
5. the API answers with the user list

Expected result: `200 OK`

Additional checks:
- the response is a list
- the list contains the created user
- the email is correct
- the username is correct
- hashed_password is not exposed

This check matters for the security of the API response.

### 154. Local validation

After the implementation, these were run locally:

```bash
python -m ruff check .
python -m ruff format --check .
python -m bandit -r app -c pyproject.toml
python -m pytest -v
```

Confirmed result:
- ruff check -> passed
- ruff format --check -> passed
- bandit -> passed
- pytest -> passed

With the two new tests, the total number of backend tests grew from `11` to `13`.

### 155. Validation through a pull request

The work was done on a separate branch, not directly on `main`.

Flow used:
- feature branch
- push
- pull request to main
- green CI
- merge
- delete the branch

This stage confirms the project's new working discipline: every new task is developed on its own branch and reaches `main` only after CI has checked it.

### 156. Current state after Admin User Management Phase 1

At this point the SentinelCore backend has:
- the administrative endpoint `GET /admin/users`
- user listing through a dedicated service
- access allowed only for `admin` and `owner`
- responses through the public `UserRead` schema
- protection against exposing `hashed_password`
- an audit log for listing users
- a security event for listing users
- basic `limit` and `offset` parameters
- tests for a regular user being denied
- tests for an admin being allowed
- 13 passing backend tests
- a green CI after the pull request

This stage starts SentinelCore's real user administration module.

## Admin User Management - Phase 2

### 157. Endpoints for user details

The second stage of Admin User Management was introduced.

After the endpoint for listing users, `GET /admin/users`, an endpoint was added for reading a single user: `GET /admin/users/{user_id}`.

Its purpose is to let a user with an administrative role see the details of a specific user.

### 158. The purpose of `GET /admin/users/{user_id}`

The endpoint returns a user's public information, by internal ID.

Access is allowed only for the roles:
- admin
- owner

A regular user cannot access this route and gets `403 Forbidden`.

If the requested user does not exist, the API answers `404 Not Found` with `{"detail": "User not found"}`.

### 159. A service for reading a user by ID

The function added to `app/services/user_service.py`:

```python
def get_user_by_id(db: Session, user_id: int) -> User | None:
    statement = select(User).where(User.id == user_id)
    return db.scalar(statement)
```

This function separates the database access from the API endpoint's logic.

Purpose:
- a cleaner API route
- reusable logic
- preparation for future administrative endpoints
- clear handling of the case where the user does not exist

### 160. Extending the `admin_users` router

The endpoint was added to:

```text
app/api/routes/admin_users.py
```

The route introduced:

```python
@router.get("/{user_id}", response_model=UserRead)
def read_user_by_id(...)
```

The endpoint returns a `UserRead` object, not the full internal model.

This prevents exposing sensitive fields, such as:
- hashed_password

### 161. RBAC protection

The endpoint is protected with `Depends(require_role(UserRole.ADMIN, UserRole.OWNER))`.

This means only users with an administrative role can read other users' details.

Scenarios:
- regular user -> 403 Forbidden
- admin -> 200 OK
- owner -> 200 OK

This protection is essential, because user details must not be available publicly or to any authenticated user.

### 162. Handling a missing user

If `get_user_by_id()` does not find the requested user, the endpoint raises:

```python
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="User not found",
)
```

This matters for the clarity of the API.
It does not return `None`, it does not return an empty list, and it does not hide the error.

### 163. An audit log for viewing a user's details

When an admin or owner reads a user's details, the application creates an audit log.

Event used: `AuditEventType.ADMIN_ENDPOINT_ACCESSED`

Message: `Admin viewed user details for user_id={target_user.id}`

This decision matters because viewing a user's data is an administrative action and must be tracked.

In SentinelCore, administrative actions must be visible in the audit trail.

### 164. A security event for viewing a user's details

Besides the audit log, the endpoint also creates a security event.

Event used: `SecurityEventType.ADMIN_ACCESS`

Severity: `SecuritySeverity.INFO`

Message: `Admin viewed user details for user_id={target_user.id}`

This event is not an incident, but it is an administrative action relevant to security visibility.

### 165. Automated tests for `GET /admin/users/{user_id}`

Tests were added to `tests/test_protected_routes.py`.

Scenarios validated:
- regular user -> 403 Forbidden
- admin user -> 200 OK + the user's details
- missing user -> 404 Not Found

These tests extend the coverage of user administration.

### 166. The regular user test

Scenario:
1. a regular user is created
2. the user's ID is read from the test database
3. the user logs in
4. the user tries to access `GET /admin/users/{user_id}`
5. the API answers 403

Expected result: `403 Forbidden`

This test confirms that a regular user cannot read administrative details about users.

### 167. The admin user test

Scenario:
1. a user is created
2. the user's ID is read from the test database
3. the user is promoted to admin in the test database
4. the user logs in
5. the admin accesses `GET /admin/users/{user_id}`
6. the API returns the user's details

Expected result: `200 OK`

Additional checks:
- the id is correct
- the email is correct
- the username is correct
- hashed_password is not exposed

### 168. The missing user test

Scenario:
1. a user is created
2. the user is promoted to admin
3. the admin logs in
4. the admin accesses `GET /admin/users/999999`
5. the API answers 404

Expected result: `404 Not Found`

Message validated: `{"detail": "User not found"}`

This test confirms that the API explicitly handles the case where the requested user does not exist.

### 169. Local validation

After the implementation, these were run locally:

```bash
python -m ruff check .
python -m ruff format --check .
python -m bandit -r app -c pyproject.toml
python -m pytest -v
```

Confirmed result:
- ruff check -> passed
- ruff format --check -> passed
- bandit -> passed
- pytest -> passed

With the three new tests, the total number of backend tests grew from `13` to `16`.

### 170. Validation through a pull request

The work was done on a separate branch, not directly on `main`.

Flow used:
- feature branch
- push
- pull request to main
- green CI
- merge
- delete the branch

This stage continues the discipline introduced earlier: every new task is worked on its own branch and reaches main only after CI has validated it.

### 171. Current state after Admin User Management Phase 2

At this point the SentinelCore backend has:
- the administrative endpoint `GET /admin/users`
- the administrative endpoint `GET /admin/users/{user_id}`
- user listing
- reading one user's details
- access allowed only for `admin` and `owner`
- responses through the public `UserRead` schema
- protection against exposing `hashed_password`
- explicit handling of `404 User not found`
- an audit log for viewing a user's details
- a security event for viewing a user's details
- tests for a regular user being denied
- tests for an admin being allowed
- tests for a missing user
- 16 passing backend tests
- a green CI after the pull request

This stage consolidates the Admin User Management module and prepares the ground for more sensitive administrative actions, such as changing roles.

## Admin User Management - Phase 3 (local implementation)

### 172. Role update endpoint and policy

`PATCH /admin/users/{user_id}/role` accepts a body such as `{"role": "admin"}`
and returns `UserRead`, excluding `hashed_password`.

Only an authenticated owner may change a target user's role. Allowed destination
roles are `user`, `admin`, and `security_analyst`. The endpoint rejects
self-modification, modifying an existing owner, and assigning the owner role.

| Situation | Response |
| --- | --- |
| Missing token | 401 |
| Actor is not an owner | 403, `Insufficient permissions` |
| Target does not exist | 404, `User not found` |
| Owner targets their own account | 403, `Owners cannot change their own role` |
| Owner targets another owner | 403, `Cannot change the role of an owner` |
| Owner tries to assign owner | 403, `Cannot promote a user to owner` |
| Unknown role such as `manager` | 422 |
| Allowed change | 200 |
| Existing role requested for an allowed target | 200, no change events |

`UserRoleUpdate` validates the role using `UserRole`. The value `owner` is valid
input for the enum but is rejected by the endpoint's business rules.

### 173. Actor, target, and transaction behavior

The actor is the authenticated owner; the target is the user identified by the
route's `user_id`. Audit and security event `user_id` and `email` fields identify
the actor. The message records the target ID and the previous and new roles:

`Owner changed role for user_id={target_id} from {old_role} to {new_role}`

`update_user_role()` stages the role change, an `AuditLog`, and a `SecurityEvent`
before committing once. It rolls back and re-raises if the commit fails.
It constructs event objects directly because the existing event creation helpers
commit independently. No new enum values or database migration are required.

The events reuse `ADMIN_ENDPOINT_ACCESSED` and `ADMIN_ACCESS`, with security
severity `INFO` and source `backend`. Requests rejected by the endpoint and
requests that leave the role unchanged create no successful-change events.
Self-modification and owner restrictions are checked before the unchanged-role
shortcut.

### 174. Local verification on 2026-10-06

- Ruff lint and formatting checks passed for the backend.
- Bandit reported no security findings; it emitted warnings while parsing the
  existing OAuth2 `nosec` comment in `auth.py`.
- All 29 tests passed in 4.64 seconds against the separate PostgreSQL database
  `sentinelcore_test`, using `backend/.venv`.
- Successful-change tests verify the role read back from the database and the
  actor and message in both event records.
- Additional tests cover an unknown target, an invalid role, and an unchanged
  role, including the absence of successful-change events.

The PostgreSQL connection failed inside the sandbox; the successful test run was
performed outside it. A transaction-failure test remains to be added. Phase 3
CI validation remains pending. (Both were completed in Phase 4, section 186.)

## Project Cleanup

### 175. Purpose of the stage

Before development continued, the whole project was reviewed and the problems found were fixed. The work was done on a separate branch, `chore/project-cleanup`, created from `main`.

### 176. Alembic saw an empty schema

`migrations/env.py` imported only `Base`, not the model modules. A model registers itself in `Base.metadata` only when its module is imported, so when Alembic ran, `Base.metadata.tables` was empty. The next `alembic revision --autogenerate` would have proposed dropping every table.

Likely cause: Ruff removed the imports as unused (`F401`).

Solution:

```python
from app.models import audit_log, security_event, user  # noqa: F401
```

Check: `python -m alembic check` -> `No new upgrade operations detected.`

The tests could not catch the problem, because they create the schema with `create_all()`, not with migrations. `alembic check` was added to `backend/README.md` as a manual check.

### 177. Inactive users

The `is_active` field existed in the model, but nothing checked it.

New behavior:
- login with the right password for an inactive user -> `403 Forbidden`, `Inactive user`
- the attempt creates a `LOGIN_FAILED` audit log and security event, with `WARN` severity
- a token issued before the deactivation is refused by `get_current_user()` with `403 Inactive user`

The `Inactive user` message appears only after the password is checked, so it does not reveal the account's state to someone who does not know the password.

There is no deactivation endpoint yet; in tests, `is_active` is set directly in the test database.

### 178. Equal response time at login

For an unknown email, `authenticate_user()` returned immediately, without checking a hash. For an existing email it computed the Argon2 hash, which takes visibly longer. The time difference made it possible to find out which emails were registered.

Solution: `app/core/security.py` generates `DUMMY_PASSWORD_HASH` at startup, from a random value. For an unknown email, the password is checked against this hash, so both cases cost the same.

Note: `POST /auth/register` still answers `Email already registered`, so whether an email exists can be found out through register. This is an accepted limitation at this stage.

### 179. Concurrent registrations

Register checks for duplicates before the insert. Two simultaneous requests with the same email could both pass the check, and the second got `500 Internal Server Error` from PostgreSQL's unique index.

Solution:
- `create_user()` rolls back if the `commit` fails
- the endpoint catches the `IntegrityError` of type `UniqueViolation` and answers `400`
- the message is chosen by the violated index: `ix_users_email` -> `Email already registered`, `ix_users_username` -> `Username already taken`

The test simulates the race by disabling the prior checks with `monkeypatch`, so that only the unique indexes can reject the duplicate.

### 180. Dependencies and other fixes

- the development tools (`pytest`, `httpx`, `ruff`, `bandit`) moved to `[project.optional-dependencies] dev`
- the development and CI install becomes `python -m pip install -e ".[dev]"`
- the dependencies have minimum versions equal to the versions validated locally
- `ruff` is pinned exactly (`ruff==0.15.17`), because new versions can change the formatting or add rules and could fail CI without any code change
- the duplicate `pwdlib` / `pwdlib[argon2]` dependency was reduced to `pwdlib[argon2]`
- CI uses `postgres:17`, the same version as Docker Compose
- the explanation for `# nosec B106` moved to the line above; Bandit read the text after `nosec` as rule IDs and emitted warnings
- `AuditLogRead.message` accepts `None`, like the database column
- the `Mapped[DateTime]` annotations became `Mapped[datetime]`
- typos fixed in `.env.example` (`postgresql+psycopg://`) and `.gitignore` (`__pycache__/`)
- the documentation was aligned with the code (`require_role()`, routes, the CI configuration)
- `README.md` and `backend/README.md` were written

### 181. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified, no warnings
- alembic check -> No new upgrade operations detected
- pytest -> 21 passed

The new tests were also checked in reverse: with the fixes temporarily disabled, all 5 new tests fail.

## Admin User Management - Phase 4

### 182. Activating and deactivating accounts

The endpoint introduced:

```http
PATCH /admin/users/{user_id}/status
```

Body:

```json
{"is_active": false}
```

The response uses the `UserRead` schema, so `hashed_password` is not exposed.

The endpoint relies on the `is_active` check introduced in the cleanup stage: a deactivated account can no longer authenticate, and previously issued tokens are refused immediately, because `get_current_user()` reads the user from the database on every request.

### 183. Permission rules

Access is hierarchical:
- `admin` can activate or deactivate `user` and `security_analyst` accounts
- `owner` can also activate or deactivate `admin` accounts
- nobody can change their own status
- an `owner`'s status cannot be changed

| Situation | Response |
| --- | --- |
| No token | 401 |
| The actor is not `admin` or `owner` | 403, `Insufficient permissions` |
| Missing user | 404, `User not found` |
| The actor changes their own status | 403, `Users cannot change their own status` |
| The target is an `owner` | 403, `Cannot change the status of an owner` |
| An `admin` changes another `admin`'s status | 403, `Only an owner can change the status of an admin` |
| `is_active` is not a boolean (`"false"`, `0`, `null`) | 422 |
| Allowed change | 200 |
| The requested status is already the current one | 200, no events |

`UserStatusUpdate` uses `StrictBool`, so values such as `"false"` or `0` are rejected, not implicitly converted.

### 184. Dedicated event types

Until now, administrative actions reused `ADMIN_ENDPOINT_ACCESSED` and `ADMIN_ACCESS`, and changes could only be told apart by the message.

New types were added, to both `AuditEventType` and `SecurityEventType`:
- `USER_ROLE_CHANGED`
- `USER_ACTIVATED`
- `USER_DEACTIVATED`

The Phase 3 role change now uses `USER_ROLE_CHANGED`.

The messages recorded:
- `Admin deactivated user_id={id}` / `Owner activated user_id={id}`
- `Owner changed role for user_id={id} from {old} to {new}`

The events' `user_id` and `email` fields identify the actor; the target appears in the message. The severity is `INFO`.

### 185. The first Alembic migration after the initial schema

The new values were added to the PostgreSQL enum types by the migration `02a6be0e0ec8_add_user_management_event_types.py`.

The migration was written by hand, because `--autogenerate` does not detect new values in an existing enum. For the same reason, `alembic check` cannot confirm that the database enums are up to date.

Upgrade:

```sql
ALTER TYPE audit_event_types ADD VALUE IF NOT EXISTS 'USER_ROLE_CHANGED';
```

The values are uppercase, because SQLAlchemy stores the enum member names.

PostgreSQL cannot remove a value from an enum. The downgrade:
- remaps the rows with the new types to `ADMIN_ENDPOINT_ACCESSED` / `ADMIN_ACCESS`
- renames the existing enum type
- creates the type with the old values
- converts the `event_type` column to the new type
- drops the old type

The migration was checked on a temporary database with `upgrade -> downgrade -> upgrade`, with rows that used the new values. The downgrade remapped the rows and kept the `ix_security_events_event_type` index.

Applying it locally:

```bash
python -m alembic upgrade head
```

### 186. One transaction for changes and events

The commit logic in `update_user_role()` was extracted into `_commit_user_change()`, now also used by `update_user_status()`.

The function adds the audit log and the security event to the same session as the user change and commits once. If that fails, it rolls back and propagates the exception.

The transaction-failure test, pending since Phase 3, was added for both operations. The simulated commit first runs `flush`, so the change and the events reach the open transaction; only a real `rollback` undoes them. The test was checked in reverse: without the `rollback`, it fails.

### 187. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 55 passed

The new tests cover: a missing token, roles without access, the matrix of allowed changes, every restriction, a missing user, non-boolean values, an unchanged status, a transaction failure, and the immediate loss of access for a deactivated account.

## Input Validation - Phase 1

### 188. The problem

The input schemas accepted any string:
- a username longer than 50 characters reached PostgreSQL, overflowed the `String(50)` column and produced `500 Internal Server Error`
- an empty username and password were accepted with `201 Created`
- `Test@x.com` and `test@x.com` could be different accounts, and so could `Admin` and `admin`

### 189. The rules introduced

The rules are defined in `app/schemas/user.py`, as reusable `Annotated` types.

**Username** (`Username`):
- 3-50 characters; 50 matches the `users.username` column
- only ASCII letters, digits, `_`, `.` and `-`
- converted to lowercase, so `Admin` and `admin` cannot coexist

**Email** (`NormalizedEmail`):
- validated by `EmailStr`
- converted to lowercase, at register and at login

**Password at register** (`NewPassword`):
- at least 12 characters
- at most 128 characters, to bound the cost of Argon2 hashing per request
- no composition rules (uppercase, symbols), following the NIST and OWASP recommendations

**Password at login** (`LoginPassword`):
- only a maximum of 128 characters
- no minimum, so an account created before the new policy can still authenticate

Invalid input is rejected with `422`, before any database access.

Note: in Pydantic, `pattern` is checked against the value received, before `to_lower`. That is why the pattern also accepts uppercase (`^[A-Za-z0-9_.-]+$`); the stored value is lowercase anyway.

### 190. The migration for existing data

After the input was normalized, an existing account stored as `Test@x.com` would no longer be found at login, because the lookup uses `test@x.com`.

The migration `7242f1f7b69b_lowercase_user_emails_and_usernames.py` converts `users.email` and `users.username` to lowercase.

If two accounts would become identical, for example `Dup@x.com` and `dup@x.com`, the migration stops with a message listing the conflicting values. The transaction is rolled back, the data stays untouched, and the database stays at the previous version. Conflicts must be resolved by hand, because merging two accounts automatically is not safe.

The downgrade does not change the data: the original form is not stored, and the lowercase values remain valid in the previous revision too.

Existing usernames that do not follow the new rules are not changed. Login uses the email, so those accounts remain usable.

The migration was checked on a temporary database: mixed-case data, `downgrade -> upgrade`, and the conflict case.

Applying it locally:

```bash
python -m alembic upgrade head
```

### 191. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 74 passed

The new tests cover: every rule rejected with `422`, the boundary values accepted, lowercase storage, duplicates that differ only by case, case-insensitive login, a password too long at login, and the login of an account whose password is shorter than the new policy.

Reverse check: with the previous schemas, 12 of the 19 new tests fail. The other 7 confirm that the rules are not too strict, and pass in both versions.

## Brute-Force Detection - Phase 1

### 192. Purpose of the stage

Until now, failed logins were recorded as `LOGIN_FAILED` with `WARN` severity, but nothing reacted to them. An attacker could try passwords without limit.

This stage introduces the first real SIEM-light detection: too many failures for the same email raise an incident and temporarily block login. It is the first use of the `INCIDENT` severity.

### 193. Rules

The defaults, configurable in `.env`:

```env
LOGIN_MAX_FAILED_ATTEMPTS=5
LOGIN_FAILURE_WINDOW_MINUTES=15
LOGIN_LOCKOUT_MINUTES=15
```

- on the 5th failure within 15 minutes for the same email, login for that email is blocked for 15 minutes
- the attempt that reaches the threshold already gets `429 Too Many Requests`
- during the block, every attempt gets `429`, even with the right password
- the response carries the `Retry-After` header with the remaining seconds
- during the block, the password is not checked at all, so the attempts reveal nothing
- a successful login resets the count
- once a block expires, the failures before it are no longer counted
- unknown emails are blocked the same way, so the block does not reveal whether an account exists
- failed logins of an inactive account are counted the same way

Known drawback: an attacker can temporarily lock a victim out by sending wrong passwords. The block is temporary, and the per-email variant was chosen deliberately over a per email + IP block, which an attacker with several IPs could bypass.

### 194. The state is derived from security events

There is no separate table or column for counting failures. The `app/services/login_protection_service.py` service uses the events already recorded:
- the number of failures = `LOGIN_FAILED` for the email, after the latest of: the start of the window, the last `LOGIN_SUCCESS`, the last `BRUTE_FORCE_DETECTED`
- the block is active if the last `BRUTE_FORCE_DETECTED` is more recent than the block duration

The time is read from the database (`SELECT now()`), the same clock that fills `created_at`, so the comparisons never mix the application's clock with the database's.

These queries got the composite index `ix_security_events_email_type_created` on `(email, event_type, created_at)`.

### 195. New events

| Situation | Audit log | Security event | Severity |
| --- | --- | --- | --- |
| The threshold is reached | `LOGIN_LOCKED` | `BRUTE_FORCE_DETECTED` | `INCIDENT` |
| An attempt during the block | `LOGIN_BLOCKED` | `LOGIN_BLOCKED` | `WARN` |

The names follow the existing separation: the audit log describes the fact (login locked), and the security event the interpretation (brute-force attack detected).

The incident is tied to the targeted account through `user_id` when the account exists, even though the attempts did not authenticate it.

### 196. The IP address in events

The `audit_logs` and `security_events` tables now have an `ip_address` column (`String(45)`, enough for IPv6). Every event records the client's IP: register, login, the administrative endpoints and the role/status changes.

The IP comes from the `get_client_ip()` dependency in `app/api/deps.py`, from `request.client.host`. Values that are not valid IP addresses are stored as `NULL` (for example `testclient` in tests).

The `X-Forwarded-For` header is not read directly, because the client can forge it. If the application runs behind a reverse proxy, uvicorn must be started with `--proxy-headers` and `--forwarded-allow-ips`, and `request.client` will then contain the real IP.

`AuditLogRead` and `SecurityEventRead` expose the `ip_address` field.

The IP prepares a future detection: many different emails tried from the same IP (password spraying).

### 197. The migration

The migration `449c22b3652c_add_login_protection_events_and_ip_.py`:
- adds the new values to `audit_event_types` and `security_event_types`
- adds the `ip_address` column to both tables
- creates the composite index

The downgrade drops the index and the columns, remaps the rows with the new types to `LOGIN_FAILED`, and recreates the enum types without the new values.

Checked on a temporary database: `upgrade`, `alembic check`, rows with the new values, `downgrade`, then `upgrade` and `alembic check` again.

### 198. Problem encountered in tests: prepared statements

After the new queries were added, two tests failed intermittently with:

```text
cache lookup failed for type ...
```

Cause: psycopg prepares on the server (a prepared statement) any query executed at least 5 times on the same connection. The prepared query stays tied to the enum type's internal identifier (OID). The test fixture recreates the schema for every test, so the enum types get new OIDs, and connections reused from the pool kept queries tied to dropped types.

Solution: in `tests/conftest.py`, after the schema is recreated, `test_engine.dispose()` is called, so every test starts on fresh connections.

The problem only occurs in tests, because the real application never recreates the enum types while it runs.

### 199. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 86 passed

The new tests (`tests/test_login_protection.py`) cover: reaching the threshold and the incident, refusing the right password during the block without checking it, blocking unknown emails, the block expiring, the time window, the reset after a successful login, ignoring the failures before an expired block, isolation per email, the configured thresholds, recording the IP (IPv4 and IPv6) and exposing it through the API.

Elapsed time is simulated by moving the events' `created_at` into the past.

Reverse check: without the block check 3 tests fail, without the threshold 6 fail, and without the reset after a successful login / a block 2 fail.

## Log Filtering - Phase 1

### 200. Purpose of the stage

`GET /admin/audit-logs` and `GET /security/events` returned only the latest `limit` events, with no filters and no way to reach older events. This stage prepares them for the frontend's security dashboard.

### 201. A cursor-paginated response

The response is no longer a list, but an object (an envelope):

```json
{
  "items": [...],
  "next_cursor": 123
}
```

The next page is fetched with `?before_id=123`. When there are no more results, `next_cursor` is `null`.

Events are ordered by descending `id`, newest first. Ordering by `id` (and not by `created_at`) is needed because:
- `id` is unique, so there are no ties between events
- the cursor is also an `id`, so the order and the cursor use the same key
- `created_at` is the start of the transaction, so an event inserted later can have an older timestamp

> Update (Event Ordering - Phase 1, sections 257-258): the lists are now ordered by `(created_at, id)`, with the same `before_id` cursor, so events recorded late land at their own time.

Advantages over `offset`:
- pages do not shift when new events arrive while the analyst is browsing
- the query stays fast on large tables, because it does not walk the skipped rows

To know whether there is a next page, one row more than `limit` is read.

Changing the shape of the response is an API contract change. It was made now because these endpoints have no clients yet.

The generic `Page[ItemT]` schema in `app/schemas/pagination.py` uses the Python 3.12 generics syntax.

### 202. Filters

Shared filters (`app/schemas/event_filters.py`):

| Parameter | Behavior |
| --- | --- |
| `user_id` | equality |
| `email` | equality, case-insensitive |
| `ip_address` | a valid IPv4 or IPv6; the IPv6 form is normalized, so `2001:DB8:0:0::1` finds `2001:db8::1` |
| `since` | `created_at >= since` |
| `until` | `created_at < until` |
| `before_id` | the pagination cursor |
| `limit` | 1-200, 50 by default |

Specific filters:
- audit logs: `event_type`, with one or more values (`?event_type=login_failed&event_type=login_locked`)
- security events: `event_type` and `severity`, each with one or more values

Several values for the same parameter are combined with `OR`; different parameters are combined with `AND`.

The time range is half-open (`since <= created_at < until`), so consecutive ranges never count the same event twice.

### 203. Validating the filters

The filters are Pydantic models used for query parameters (`Annotated[AuditLogFilters, Query()]`). They answer `422` for:
- `since` greater than or equal to `until`
- dates without a time zone (`AwareDatetime`), to avoid ambiguous interpretations
- invalid values for `event_type`, `severity`, `ip_address`, `limit` or `before_id`
- unknown parameters, through `extra="forbid"`

The last rule matters for security: a misspelled filter, for example `?event_typ=login_failed`, would otherwise be ignored, and the analyst would see unfiltered results while believing they were filtered.

### 204. Auditing log reads

Reading the logs is now audited, with new types in `AuditEventType`:
- `AUDIT_LOGS_VIEWED`
- `SECURITY_EVENTS_VIEWED`

The message contains the filters used, for example:

```text
Viewed audit logs with event_type=['login_failed'], limit=10
```

Decisions:
- the event is recorded after the query, so the response never contains its own read
- only an audit log is created, not a security event: reading is an audit fact, not a security signal, and must not flood the SIEM stream

The new values were added by the migration `1ff3830ec505_add_log_view_audit_event_types.py`. The downgrade remaps the rows to `ADMIN_ENDPOINT_ACCESSED` and recreates the enum type.

### 205. Shared query logic

The shared filters, the ordering and the pagination are implemented once, in `fetch_event_page()` in `app/services/event_query.py`, used by both services. Each service only adds its specific filters (`event_type`, `severity`).

`fetch_event_page()` is a generic function with `EventT: AuditLog | SecurityEvent`. The first version, with the constraints `(AuditLog, SecurityEvent)`, was resolved wrongly by Pylance for the call with `AuditLog`.

### 206. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 107 passed
- the migration: `upgrade -> alembic check -> downgrade -> upgrade -> alembic check` on a temporary database

The new tests (`tests/test_event_logs_api.py`) cover: access denied for a regular user, the order, walking every page through the cursor, page stability when new events arrive, insertion order even when the timestamps are reversed, every filter and their combination, the half-open range, invalid queries, and auditing the read.

Reverse check: each of the following changes makes at least one test fail: removing `extra="forbid"`, removing the email normalization, an inclusive cursor, a closed range, ordering by `created_at`.

The 3 existing tests that expected a list were updated for the new response shape.

## Observability - Phase 1

### 207. Purpose of the stage

"Observability-first" is one of the project's principles, and Prometheus and Grafana are part of the DevOps MVP. Until now, the backend exposed no metrics, wrote unstructured logs, and `/health` answered `ok` even when PostgreSQL was down.

This stage introduces:
- Prometheus metrics for HTTP and for security events
- structured logs, with a request id on every request
- a health check that checks the database
- Prometheus and Grafana in Docker Compose, with a dashboard provisioned automatically

### 208. Metrics

The metrics are defined in `app/core/metrics.py` and exposed at `GET /metrics`, in the Prometheus text format.

| Metric | Type | Labels |
| --- | --- | --- |
| `sentinelcore_http_requests_total` | Counter | `method`, `route`, `status_code` |
| `sentinelcore_http_request_duration_seconds` | Histogram | `method`, `route` |
| `sentinelcore_security_events_total` | Counter | `event_type`, `severity` |

Every distinct combination of labels becomes a separate series in Prometheus. That is why the labels come from small, fixed sets:
- `route` is the route template (`/admin/users/{user_id}`), not the concrete path (`/admin/users/42`)
- paths that match no route get `route="unmatched"`
- unknown HTTP methods get `method="OTHER"`

Otherwise, anyone could create an unbounded number of series by sending requests to made-up paths or methods.

`sentinelcore_security_events_total` is incremented after each security event is committed, in the three places that create them: `create_security_event()`, `_commit_user_change()` and `lock_login()`. A single metric covers successful and failed logins, blocks, brute-force incidents and administrative changes.

The metrics live in the process's memory and start from zero on every restart; Prometheus's `rate()` and `increase()` functions handle these resets. The configuration assumes a single uvicorn process; several workers would need the multiprocess mode of `prometheus_client`.

### 209. Protecting `/metrics`

If `METRICS_TOKEN` is set in `.env`, `/metrics` requires `Authorization: Bearer <token>` and answers `401` otherwise. If it is empty or missing, the endpoint is open, which suits local development.

The token is compared with `hmac.compare_digest`, in constant time, so the response time does not reveal how much of the token was guessed.

`/metrics` does not appear in the OpenAPI documentation.

### 210. Request id and structured logs

The `observe_requests` middleware in `app/api/middleware.py`:
- reuses the incoming `X-Request-ID` header if it has at most 64 characters from `A-Z a-z 0-9 . _ -`, and generates a new one otherwise
- returns the request id in the response's `X-Request-ID` header
- keeps it in a `ContextVar`, so every log written during the request contains it
- writes a single log line per request, with `method`, `route`, `path`, `status_code`, `duration_ms` and `client_ip`
- records the HTTP metrics

Validating the incoming request id prevents injecting arbitrary text, such as newlines, into logs and headers.

The log format is chosen in `.env`:

```env
LOG_LEVEL=INFO
LOG_FORMAT=json
```

- `json`: one JSON object per line, for log collectors
- `text`: lines readable in a terminal, with the same fields

JSON example:

```json
{"timestamp": "2026-10-06T16:00:03.871220+00:00", "level": "INFO", "logger": "sentinelcore.request", "message": "Request completed", "request_id": "demo-trace-1", "method": "GET", "route": "/health", "path": "/health", "status_code": 200, "duration_ms": 0.22, "client_ip": "127.0.0.1"}
```

The uvicorn logs go through the same format. Uvicorn's own access log is disabled, because it would duplicate the log written by the middleware.

### 211. Health checks

- `GET /health`: liveness, meaning the process is running and responding; it does not depend on the database
- `GET /health/ready`: readiness, meaning the application can serve traffic; it runs `SELECT 1` and answers `503` with `{"status": "unavailable", "database": "unavailable"}` if PostgreSQL is not available

The split lets an orchestrator avoid restarting the process when only the database is temporarily unavailable, while not sending it traffic until the database is back.

### 212. Prometheus and Grafana

`docker-compose.yml` now contains the `prometheus` (`prom/prometheus:v3.15.0`) and `grafana` (`grafana/grafana:13.2.3`) services. The configuration is in `infra/`:

```text
infra/
├── prometheus/
│   └── prometheus.yml
└── grafana/
    ├── provisioning/
    │   ├── datasources/prometheus.yml
    │   └── dashboards/sentinelcore.yml
    └── dashboards/
        └── sentinelcore-overview.json
```

Both services use `network_mode: host` and listen only on `127.0.0.1`:
- Prometheus scrapes the backend running locally on `localhost:8000`, without uvicorn having to listen on `0.0.0.0`
- nothing is exposed on the local network

Host networking is fully supported on Linux.

The configuration files are mounted with `:ro,z`. The `z` option relabels the files for SELinux, which Fedora needs, as with Gitleaks; on systems without SELinux it is ignored.

The `SentinelCore Overview` dashboard is provisioned automatically and contains:
- Security: brute-force incidents, blocked attempts, failed logins, account deactivations, security events per minute by type and by severity
- HTTP: requests per second by route, responses by status code, p95 latency by route, the percentage of 5xx errors

Starting them:

```bash
docker compose up -d prometheus grafana
```

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`, user `admin`, password `sentinelcore` (local only)

### 213. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 132 passed

The new tests (`tests/test_observability.py`) cover: generating, reusing and rejecting request ids, the per-request log, propagating the request id into logs written during the request, both log formats, template-based labels, grouping unknown paths and methods, the duration histogram, counting security events, the `/metrics` protection, and readiness with the database available and unavailable.

Reverse check: each of the following changes makes at least one test fail: a concrete path instead of the template, an unvalidated request id, a request id not propagated into the logs, an unvalidated token, an uncounted incident.

End-to-end check, on a migrated temporary database:
- the backend started with JSON logs, Prometheus and Grafana started through Docker Compose
- a simulated brute-force attack: 4 `401` responses, then `429` with `Retry-After: 900`
- Prometheus scrapes the backend (`health: up`) and reports exactly the events generated
- Grafana provisions the datasource and the dashboard, and all 12 panels return data

The check found a problem: the 5xx errors panel showed nothing when there were no errors, because dividing an empty series produces no result. The expression now uses `or vector(0)`, so it shows `0`.

## JWT Hardening and Sessions - Phase 1

### 214. Purpose of the stage

The JWT contained only `sub` (the email) and `exp`. There was no real logout: a stolen token stayed valid until it expired, and the **Authorize** button in Swagger did not work, because login accepted only JSON.

This stage is needed before the frontend, which needs logout and a stable token contract.

### 215. The token's contents

| Claim | Value |
| --- | --- |
| `iss` | `JWT_ISSUER`, `sentinelcore` by default |
| `aud` | `JWT_AUDIENCE`, `sentinelcore-api` by default |
| `sub` | the user's id, as a string (RFC 7519 requires a string) |
| `jti` | the session id (a UUID) |
| `iat` | when it was issued |
| `exp` | when it expires |

On every request, the signature, algorithm, issuer, audience and expiry are verified, and all six claims are required.

`sub` is now the user's id, not the email: the id never changes, while the email might be editable in the future. Tokens issued before this stage are refused, so every user has to sign in once more.

The login response includes `expires_in`, in seconds, as in the standard OAuth2 response.

### 216. Stricter configuration

- `SECRET_KEY` must be at least 32 bytes; otherwise the application does not start
- `ALGORITHM` accepts only `HS256`, `HS384` or `HS512`; `none` and asymmetric algorithms are rejected at startup

The first rule prevents weak HMAC keys. The second prevents configurations in which unsigned tokens, or tokens signed differently, could be accepted.

### 217. Sessions

The new `user_sessions` table:
- `id`: a random UUID, so the ids cannot be guessed
- `user_id`
- `created_at`, `expires_at`
- `revoked_at`: set at logout or revocation
- `ip_address`, `user_agent`

Every login creates a session, and its id becomes the token's `jti`. On every request, `get_current_session()` checks the token, then the user, then that the session exists, belongs to the user in `sub`, is not revoked and has not expired.

The inactive user check runs before the session check, so a deactivated account still gets `403 Inactive user`, not a generic `401`.

The session times (`created_at`, `expires_at`) and the token times (`iat`, `exp`) come from the application's clock. PyJWT rejects tokens with an `iat` in the future, so a database clock slightly ahead of the application would invalidate freshly issued tokens.

### 218. New endpoints

| Endpoint | Effect |
| --- | --- |
| `POST /auth/token` | login through an OAuth2 form (`username` = email); used by Swagger UI |
| `POST /auth/logout` | revokes the current token's session; `204` |
| `POST /auth/logout-all` | revokes all of the user's sessions, including the current one; `204` |
| `GET /users/me/sessions` | the active sessions, with `current: true` for the current one |
| `DELETE /users/me/sessions/{session_id}` | revokes one of one's own sessions; `204` |

`/auth/login` and `/auth/token` use the same internal function, so they share the brute-force protection, the events and the session creation. Failures on both endpoints add up toward the same threshold.

Revoking a session that belongs to another user answers `404 Session not found`, exactly like a missing session, so other users' session ids cannot be confirmed.

`/auth/token` needs the `python-multipart` dependency, which FastAPI uses for forms.

### 219. Revocation on deactivation

Deactivating an account revokes all its sessions, in the same commit as the status change and its events. Reactivation does not restore them: the user has to sign in again.

### 220. Events and migration

New types in `AuditEventType`:
- `SESSION_REVOKED`: logout, or revoking one of one's own sessions
- `ALL_SESSIONS_REVOKED`: logout from every session

Logout is an audit fact, not a security signal, so it creates no security events.

The migration `232fc184b0d7_add_user_sessions.py` creates the `user_sessions` table and adds the new values. The downgrade remaps the rows to `ADMIN_ENDPOINT_ACCESSED`, recreates the enum type and drops the table.

Expired sessions stay in the table. A periodic cleanup can be added later.

### 221. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pytest -> 164 passed
- the migration: `upgrade -> alembic check -> downgrade -> upgrade -> alembic check` on a temporary database

The new tests (`tests/test_sessions_and_tokens.py`) cover:
- the token's contents and its link to the session
- 13 kinds of invalid token: wrong key, wrong issuer or audience, missing claims, invalid `sub` or `jti`, an expired token, another algorithm, an unsigned token (`alg: none`), a token in the old format, a missing session
- another user's session used with one's own `sub`
- validation of `SECRET_KEY` and of the algorithm
- the session list, logout, logout-all, revoking one's own session and refusing to revoke other users' sessions
- expired sessions
- revocation on deactivation
- login through the OAuth2 form, the shared brute-force protection and the Swagger configuration

Reverse check: each of the following changes makes at least one test fail: accepting another user's session, accepting revoked sessions, disabling the `aud` check and the required claims, deactivation without revoking the sessions.

### 222. Periodic session cleanup

Expired or revoked sessions stay in `user_sessions`, where they help investigations (who was signed in, and from where). So that the table does not grow without bound, they are deleted after a retention period:

```env
SESSION_RETENTION_DAYS=30
SESSION_CLEANUP_INTERVAL_MINUTES=60
```

`delete_stale_sessions()` deletes the sessions that expired or were revoked more than `SESSION_RETENTION_DAYS` days ago. Active sessions are never deleted.

The cleanup runs in two ways:
- automatically, in the API process: a task started in `lifespan` runs every `SESSION_CLEANUP_INTERVAL_MINUTES` minutes and is stopped at shutdown; `0` disables it
- by hand or from cron: `python -m app.cli cleanup-sessions`

The periodic task runs the cleanup in a separate thread (`asyncio.to_thread`), because database access is synchronous. A failed run, for example when the database is temporarily unavailable, is logged and retried at the next interval, without stopping the task.

Every run writes a `Session cleanup completed` log with the number of sessions deleted, and increments the `sentinelcore_sessions_deleted_total` metric.

With several uvicorn workers, each would run its own task. The deletion is idempotent, so the result stays correct, but in that case `SESSION_CLEANUP_INTERVAL_MINUTES=0` with a cron job is preferable.

### 223. An admin revoking a user's sessions

New endpoint:

```http
DELETE /admin/users/{user_id}/sessions
```

Response: `200` with `{"revoked_sessions": 2}`.

Purpose: signing a user out of every device, for example after a suspected compromise, without deactivating the account. The user can sign in again right away.

The rules are the same as for status changes:

| Situation | Response |
| --- | --- |
| The actor is not `admin` or `owner` | 403, `Insufficient permissions` |
| Missing user | 404, `User not found` |
| One's own account | 403, `Use /auth/logout-all to revoke your own sessions` |
| The target is an `owner` | 403, `Cannot revoke the sessions of an owner` |
| An `admin` acting on another `admin` | 403, `Only an owner can revoke the sessions of an admin` |

The hierarchical rules are implemented once, in `_ensure_can_manage_account()`, used by both endpoints; each action supplies its own messages.

The revocation and the events are saved in a single commit, through `_commit_user_change()`:
- an `ALL_SESSIONS_REVOKED` audit log
- a new `USER_SESSIONS_REVOKED` security event, with `INFO` severity
- message: `Admin revoked 2 session(s) for user_id=5`

The new value is added by the migration `c96113ce371b_add_user_sessions_revoked_security_event.py`. The sessions migration (`232fc184b0d7`) was not edited, because it had already been applied to the development database.

> Update (Account Containment - Phase 1, sections 250 and 253): the endpoint became `POST /admin/users/{user_id}/revoke-sessions`, with a mandatory reason, open to `security_analyst` too and governed by `_ensure_can_contain_account()`.

### 224. Type checking with Pyright

Pylance only checks the files open in the editor, so new files went unchecked. The whole backend was checked with Pyright, the engine Pylance is built on:

```bash
npx --yes pyright@1 --pythonpath .venv/bin/python app tests migrations
```

Pyright found 8 errors, including in files from earlier stages:
- `auth.py`: `constraint_name` can be `None` on a uniqueness error
- `session_service.py`: `rowcount` is not declared on the `Result` type; the row count now comes from `RETURNING id`, correct and explicit
- in tests: parameter dictionaries typed too broadly, a `db.scalar()` that can return `None`, an audit message that can be `None`

After the fixes: `0 errors, 0 warnings`.

Pyright does not run in CI yet; it can be added as a separate step.

### 225. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 184 passed
- the new migration: `upgrade -> alembic check -> downgrade -> upgrade -> alembic check` on a temporary database

The new tests (`tests/test_session_cleanup_and_admin_revoke.py`) cover: deleting only old sessions, the cleanup's metric and log, the periodic task continuing after an error, starting and stopping the task in `lifespan`, the CLI command, and the admin endpoint: access, the matrix of allowed roles, the events, the case with no active sessions, every restriction and the missing user.

Reverse check: each of the following changes is detected: not deleting revoked sessions, a missing retention period, the task stopping at the first error, letting an admin act on another admin. Not sending the cancellation to the task at shutdown blocks the application from stopping, so that test hangs instead of failing.

## Cookie Authentication - Phase 1

### 226. Purpose of the stage

The frontend needs a session in the browser. Keeping the token in `localStorage` or `sessionStorage` would expose it to any injected script (XSS). The token now goes into an `httpOnly` cookie, which JavaScript cannot read.

Authentication through `Authorization: Bearer` stays unchanged for Swagger and for API clients.

### 227. Login from the browser

```http
POST /auth/session
```

It takes the same JSON body as `/auth/login`, uses the same internal function (so the same brute-force protection, the same events and the same session) and answers `204 No Content`, with no token in the body. It sets two cookies:

| Cookie | Contents | `httpOnly` |
| --- | --- | --- |
| `sentinelcore_session` | the JWT | yes |
| `sentinelcore_csrf` | the CSRF token | no, the frontend must read it |

Both have `Secure`, `SameSite=Strict`, `Path=/` and a `Max-Age` equal to the token's lifetime.

`Secure` is controlled by `AUTH_COOKIE_SECURE`, `true` by default. Browsers treat `http://localhost` as a secure origin, so the cookies work locally too.

### 228. CSRF protection

The browser attaches cookies automatically, including to requests started by other sites. That is why every cookie-authenticated request with the `POST`, `PUT`, `PATCH` or `DELETE` method must send the `X-CSRF-Token` header, with the value of the `sentinelcore_csrf` cookie. Otherwise the response is `403 CSRF token missing or invalid`.

The CSRF token is an HMAC-SHA256 of the session id, computed with `SECRET_KEY` (signed double-submit, the variant OWASP recommends). Advantages:
- it is valid only for that session
- it cannot be forged by planting one's own CSRF cookie
- it needs no extra storage

The comparison runs in constant time (`hmac.compare_digest`).

Requests with `Authorization: Bearer` need no CSRF token: the browser never sends that header on its own. If a request carries both the header and the cookie, the header takes precedence.

### 229. Login CSRF

A foreign site could try to sign the victim into the attacker's account by submitting a form to the login endpoint. HTML forms can only send `application/x-www-form-urlencoded`, `multipart/form-data` or `text/plain`, and `/auth/session` accepts only JSON: FastAPI answers `422` for any other content type. A `fetch` request with JSON from another site would need CORS approval, which the backend does not grant.

The behavior is pinned by tests, so a future change cannot weaken it unnoticed.

### 230. Logout

`/auth/logout` and `/auth/logout-all` work for both kinds of authentication. Besides revoking the session in the database, they clear both cookies (`Max-Age=0`).

### 231. Integration with the frontend

In development, the frontend will run on Vite and forward `/api` requests to the backend through a proxy. The frontend and the API thus appear to share an origin: no CORS is needed, and the `SameSite=Strict` cookies work. In production, the same effect comes from serving the frontend and the API through the same reverse proxy.

### 232. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 205 passed

The new tests (`tests/test_cookie_auth.py`) cover: the cookie attributes and the absence of the token from the body, the CSRF token bound to the session, cookie authentication, rejecting non-JSON bodies at login, the shared brute-force protection, the `Secure` setting, every kind of invalid CSRF token, successful requests with a CSRF token, safe methods, Bearer requests without CSRF, header precedence, invalid cookies, logout clearing the cookies, and the token really being revoked.

Reverse check: each of the following changes makes at least one test fail: removing the CSRF check, a CSRF token not bound to the session, a session cookie readable from JavaScript, logout without clearing the cookies, preferring the cookie over the header.

## My Account API - Phase 1

### 233. Purpose of the stage

Until now, security events could be read only by `admin`, `owner` and `security_analyst`. The frontend's "My account" scope needs every user to see their own history and to be able to sign out of their other devices.

### 234. The account's own activity

```http
GET /users/me/activity
```

It returns the security events about the current account, with the same cursor pagination as the administration lists (`items`, `next_cursor`, `before_id`, `limit`). Accepted filters: `event_type`, `severity`, `since`, `until`. Any other parameter (for example `user_id` or `email`) gets `422`, so the endpoint cannot be used to read someone else's events.

What the history includes:
- the events tied to the account through `user_id`
- the failed or blocked login attempts that carry only the account's email: a wrong password does not tie the attempt to the user, but the account's owner must see it
- of the latter, only those after the account was created; attempts on that email before registration stay hidden

The response contains only `id`, `event_type`, `severity`, `ip_address` and `created_at`. The `message` field is left out: it is written for operators, in English, and can name other accounts (for example "Owner changed role for user_id=12"). The frontend describes events by type, in the interface language.

Reading one's own history is not audited: it exposes nobody else's data, and an audit row every time the page opens would bury the entries that matter.

Administrative events are recorded on the actor. An admin sees "You changed a user's role" in their history; the affected user does not see the change yet, because the events have no field for the target. This is a known limitation, noted for a later stage. (Resolved in sections 241-242.)

### 235. Signing out of the other devices

```http
DELETE /users/me/sessions
```

It revokes all of the user's active sessions except the one the request comes from, and answers `{"revoked_sessions": N}`. Unlike `/auth/logout-all`, the user stays signed in. It creates an audit log of the new type `OTHER_SESSIONS_REVOKED`.

`stage_revoke_all_sessions()` takes an optional `keep_session_id` parameter, so the same function serves logout-all, revocation by an admin, and this action.

### 236. Refactoring the filters

`EventFilters` was split:
- `EventPageFilters`: the time range and the cursor, shared by every list
- `EventFilters`: adds `user_id`, `email` and `ip_address`, only for the administration lists

`fetch_event_page()` now applies only the range and the cursor; the identity filters are built by `event_filter_conditions()`. This way, `MyActivityFilters` does not inherit filters that would allow reading other accounts.

### 237. Migrations

- `OTHER_SESSIONS_REVOKED` in `audit_event_types`; on downgrade, the rows become `ALL_SESSIONS_REVOKED`
- an index on `security_events.user_id`, used by the personal history and by the `user_id` filter

### 238. Problem encountered: Alembic ignored `DATABASE_URL`

The database URL was written directly in `alembic.ini`, and `migrations/env.py` did not read the application settings. A command such as `DATABASE_URL=...temp alembic upgrade head` therefore ran against the development database. That is how it was discovered: checking the migrations on a temporary database applied them to the `sentinelcore` database. An immediate downgrade brought it back to its initial state, with no data loss.

`env.py` now sets the URL from `settings.database_url`, and `alembic.ini` holds no connection. The check was rerun on a temporary database: a full upgrade, `alembic check` with no differences from the models, a downgrade, then an upgrade again; the development database stayed untouched.

### 239. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 223 passed

The new tests (`tests/test_my_account.py`) cover: mandatory authentication, the order of events, including failed attempts that carry only the email, hiding other accounts' events and those from before the account was created, the response fields, the filters, pagination, rejecting identity filters, not auditing the read, revoking the other sessions while keeping the current one, isolation from other users, and the CSRF requirement for cookie requests.

Reverse check: each of the following changes makes at least one test fail: removing the time bound for attempts on the email, matching any email, also revoking the current session.

## Organization API - Phase 1

### 240. Purpose of the stage

The frontend's "Organization" scope (events, audit, users, overview) needs a few things the API did not have: the target of administrative actions, search and filters in the user list, an account's history as seen by an operator, and a summary for the overview page. This stage is the first of the scope's four PRs; the other three are frontend pages.

### 241. The target of administrative actions

`security_events` and `audit_logs` have a new column, `target_user_id` (nullable, a foreign key to `users`, indexed). `user_id` stays the actor; `target_user_id` is the account that was acted on. It is filled in for:
- a role change (`USER_ROLE_CHANGED`)
- activating and deactivating an account (`USER_ACTIVATED`, `USER_DEACTIVATED`)
- an admin closing a user's sessions (`USER_SESSIONS_REVOKED` / `ALL_SESSIONS_REVOKED`)
- viewing a user or their history (audit)

Old rows keep a `NULL` target; they name the target only in the message ("user_id=12"). The administration lists accept the new `target_user_id` filter, and the responses contain the field.

This resolves the limitation noted in section 234: the affected user now sees the actions taken on their account in their own history.

### 242. The personal history and the actions received

`GET /users/me/activity` also includes the events whose `target_user_id` is the current account. Every item has the new `as_target` field:
- `false`: the reader took the action (an admin sees "You changed a user's role")
- `true`: someone else acted on the reader's account ("Your role was changed")

For items with `as_target: true`, `ip_address` is `null`: the recorded address is the operator's, and the affected user must not learn it. The operator's identity does not appear either, as before.

### 243. The user list

```http
GET /admin/users?q=...&role=admin&role=owner&is_active=false&limit=50&before_id=...
```

The response now has the same shape as the event lists, `{"items": [...], "next_cursor": ...}`, newest users first. `offset` pagination was replaced by the `before_id` cursor, as in the rest of the API. Filters:
- `q`: a substring of the email or username, case-insensitive (both are stored in lowercase); `%` and `_` are searched as text, not as wildcards
- `role`: one or more roles
- `is_active`: `true` or `false`

Unknown parameters, including the old `offset`, get `422`.

Pagination was moved out of `fetch_event_page()` into a generic function, `fetch_page()` (`app/services/pagination.py`), used by both events and users. Likewise, `CursorPageFilters` (`before_id`, `limit`, rejecting unknown parameters, `describe()`) is the shared base of the filters.

### 244. The security analyst, and noise in the events

- `GET /admin/users`, `GET /admin/users/{id}` and the new `GET /admin/users/{id}/activity` are also open to `security_analyst`, who needs accounts during investigations. Changing the role or the status and closing sessions stay with `admin` and `owner`.
- Reading users no longer creates an `ADMIN_ACCESS` security event. Reads are recorded only in the audit, with the new `USERS_VIEWED` type (for the detail view, with the target). Otherwise the Users page would have flooded the security stream on every load. It is the same rule as for reading the logs: viewing is an audit fact, not a security signal.

### 245. An account's history, for operators

```http
GET /admin/users/{user_id}/activity
```

It returns the same events the account's owner sees in their own history (actor, target, failed attempts on the email after the account was created), but with every field operators need (`message`, `user_id`, `target_user_id`, `email`, `source`). It accepts the same filters as the personal history (`event_type`, `severity`, `since`, `until`, cursor). Reading it is audited as `SECURITY_EVENTS_VIEWED`, with the target.

`MyActivityFilters` was renamed `AccountActivityFilters`, since it serves both endpoints.

### 246. The security summary

```http
GET /security/summary
```

For `admin`, `owner` and `security_analyst`. It returns:
- `last_24h`, `last_7d`: the number of events per severity (`info`, `warn`, `incident`)
- `failed_logins_24h`
- `locked_logins`: how many emails currently have login blocked by the brute-force protection (a `BRUTE_FORCE_DETECTED` event newer than the block duration, the same rule as in `login_protection_service`)
- `top_failed_login_sources`: the top 5 IP addresses by failed logins in the last 24 hours (ties ordered by address)
- `users_total`, `users_inactive`
- `generated_at`: when it was computed

The windows are measured on the database clock, the one that stamps `created_at`. The summary is not audited: the overview page loads it on every visit, and it holds numbers, not records. Opening the events behind a number is audited as usual.

### 247. Migrations

- `06b4f5ced4de`: `target_user_id` with a foreign key and an index, on `security_events` and `audit_logs`
- `370d6e54e7cf`: `USERS_VIEWED` in `audit_event_types`; on downgrade, the rows become `ADMIN_ENDPOINT_ACCESSED`, the type used earlier for reading users

Checked on a temporary database: a full upgrade, `alembic check` with no differences, an insert with the new values, a downgrade (the `USERS_VIEWED` row became `ADMIN_ENDPOINT_ACCESSED`, the columns were gone), then an upgrade and `alembic check` again.

### 248. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 248 passed

The new tests (`tests/test_organization_api.py`) cover: access denied for regular users and allowed for the analyst, auditing reads without security events, the user list filters (search, literal wildcards, roles, status, combinations), pagination and invalid parameters, the `target_user_id` filter, the personal history with received actions (without the actor's IP), an account's history for operators and its auditing, `404` for missing users, the summary (windows, active and expired blocks, top sources, accounts, no audit) and the empty summary. The existing tests now also check `target_user_id` on role changes, status changes and closing sessions.

Reverse check: each of the following changes makes at least one test fail: a history without the received events, a search that does not escape wildcards, the actor's IP shown to the target, the analyst without read access, a wrong block window, an audit log without the target, sources not ordered by count, the 24 hour window ignored, the wrong audit type for listing.

End-to-end check, with the real backend on a temporary database and Vite running, through the proxy:
- after the owner changes `mihai.pop`'s role, that user's own history contains `user_role_changed` with `as_target: true` and no IP, and the owner's history contains the same event with `as_target: false` and the IP
- the analyst searches (`q=MIH`), filters by status, gets `422` for `offset`, reads the account's history and the summary, and gets `403` on a status change
- no `ADMIN_ACCESS` security event was created; the audit log contains `USERS_VIEWED` and `SECURITY_EVENTS_VIEWED`, with the target where it applies
- real Firefox screenshots of the affected account's My activity page, in both themes: the "Your role was changed" row has "—" in the IP column

## Account Containment - Phase 1

### 249. Purpose of the stage

Until now, the security analyst could only read. In a security team, the analyst is usually the first to notice a compromise, and must be able to isolate the account immediately, without waiting for an admin. This stage gives the analyst reversible, time-boxed containment actions; the final decision (deactivation) stays with `admin` and `owner`.

### 250. Closing an account's sessions

```http
POST /admin/users/{user_id}/revoke-sessions
{"reason": "Sign-ins from an unknown country"}
```

It replaces `DELETE /admin/users/{user_id}/sessions`. The action now takes a reason, and a body on `DELETE` has no defined semantics in HTTP and can be dropped by proxies, so it became a `POST` command. The response stays `{"revoked_sessions": N}`.

It is allowed for `admin`, `owner` and `security_analyst`.

### 251. The temporary lock

```http
POST /admin/users/{user_id}/lock
{"duration_hours": 24, "reason": "Valid password used from a new country"}

POST /admin/users/{user_id}/unlock
```

Locking:
- sets the new `users.locked_until` column to the database clock plus the duration (1-168 hours, that is at most 7 days)
- closes all of the account's sessions, in the same transaction
- creates an `ACCOUNT_LOCKED` security event with `incident` severity and an `ACCOUNT_LOCKED` audit log, with the target and the reason in the message
- a new lock on the same account replaces the end time
- expires on its own; there is no cleanup job, and a value in the past means the account is unlocked

Unlocking is allowed only for `admin` and `owner`: the analyst locks, but lifting a lock early is reviewed by someone else. It creates `ACCOUNT_UNLOCKED` (`info`). Unlocking an account that is not locked (or whose lock has expired) changes nothing and creates no events.

`UserRead` contains `locked_until`; the user list accepts the `locked=true|false` filter, and `GET /security/summary` has the new `accounts_locked` field.

### 252. Login and sessions for a locked account

- The password is checked before the lock, as for deactivated accounts: a wrong password gets `401` as usual, so only someone who knows the password learns that a lock exists.
- With the right password, the response is `403` with the `detail` `Account temporarily locked`, without `Retry-After`: during a suspected compromise, whoever knows the password may be the attacker, so they do not learn when the lock ends.
- The attempt with the right password creates `LOGIN_BLOCKED` (`warn`), tied to the account: it is a useful signal for the analyst.
- `get_current_session` refuses a locked account's sessions with `403`. Locking already revokes the sessions, so the check only matters for a login that raced with the lock. It runs after the session is validated, so that a revoked token gets `401` and does not learn about the lock. A test caught the initial version, in which the check came before the session.

### 253. The hierarchy of actions

`_ensure_can_contain_account()` is the rule for the containment actions (closing sessions, locking, unlocking): nobody acts on their own account or on an owner. Unlike status changes, any operator can contain an admin: the actions are reversible, and a compromised admin is the most dangerous case.

`_ensure_can_manage_account()` (status changes) applies the same rule, plus the restriction that only the owner acts on an admin.

Consequence: an admin can now close another admin's sessions, which used to be reserved for the owner.

### 254. The mandatory reason

`revoke-sessions` and `lock` require `reason`: 3-500 characters, after trimming whitespace at both ends. The reason appears in the message of the event and of the audit log (`... Reason: ...`), so operators see it, but the affected user does not: the personal history does not contain the message.

The messages name the actor's role readably: `Security analyst locked user_id=4 ...`, not `Security_analyst`.

### 255. Migrations

`2b5ba1e0d7df`: the `users.locked_until` column and the `ACCOUNT_LOCKED` and `ACCOUNT_UNLOCKED` types in `security_event_types` and `audit_event_types`. On downgrade, the rows become `USER_SESSIONS_REVOKED` / `ALL_SESSIONS_REVOKED` (a lock always closed the sessions) and `USER_ACTIVATED`.

The database clock moved to `app.core.database.database_now()`, used by the brute-force protection, the summary and the locks.

### 256. Local validation

- ruff check -> passed
- ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 281 passed
- the migration: upgrade, `alembic check`, an insert with the new values, a downgrade (rows mapped, column dropped), then an upgrade and `alembic check` again

The new tests (`tests/test_account_containment.py`) cover: access, locking by an analyst, an admin and the owner (including locking an admin), closing the sessions, refusing the login without revealing the lock, the events and messages, the restrictions (own account, owner), validating the duration and the reason, expiry, relocking, unlocking by an admin and the owner, refusing unlock by an analyst, an unlock with no effect, a session that appeared during the lock, the locked account's own history, the `locked` filter and `accounts_locked`. The session closing tests now check the analyst, the reason, and an admin closing another admin's sessions.

Reverse check: each of the following changes makes at least one test fail: a login that ignores the lock, an analyst who can unlock, an unprotected owner, a lock that does not close the sessions, unchecked sessions, a lock without `incident` severity, a `locked` filter that counts expired locks, the admin rule kept for closing sessions, an unlock that always records events, an expired lock that still refuses the login.

End-to-end check, with the real backend on a temporary database and Vite running, through the proxy:
- the analyst: a lock without a reason `422`, locking the owner `403`, locking a user `200`; the user's old token `401`; login with the right password `403` `Account temporarily locked` without `Retry-After`, with a wrong password `401`
- the analyst closes an admin's sessions; the admin's old token `401`
- the analyst cannot unlock (`403`), sees the account under `locked=true` and `accounts_locked: 1`; the admin unlocks, and the user can sign in again
- the events: `ACCOUNT_LOCKED` (`incident`, with the reason), `LOGIN_BLOCKED` on the account, `USER_SESSIONS_REVOKED` with the reason, `ACCOUNT_UNLOCKED`
- real Firefox screenshots, in both themes, of the unlocked account's My activity page and of the login page with the locked account message

## Event Ordering - Phase 1

### 257. The problem

The event lists (`/security/events`, `/admin/audit-logs`, the personal history and an account's history) were ordered by `id`, that is by the order of recording. An event recorded after newer ones, for example one arriving late from an external source, appeared above them, even though it happened earlier. The problem showed up in the screenshots of the Events page, with events inserted with a past date, and would have become real with the ingestion planned in phase A.

### 258. The solution

Events are now ordered by descending `created_at`, and among events with the same `created_at`, by `id`. The order is total, so pagination returns every event exactly once.

Pagination uses a cursor on the `(created_at, id)` pair (keyset), but the API did not change: the cursor stays `before_id`, the id of the last event on the page. The server reads that event's time in a subquery and compares the pairs:

```sql
WHERE (created_at, id) < ((SELECT created_at FROM security_events WHERE id = :before_id), :before_id)
ORDER BY created_at DESC, id DESC
```

An unknown cursor makes the comparison `NULL`, so the page is empty. The user list stays ordered by `id`: accounts have no past dates.

The old test `test_pagination_follows_insertion_order_not_timestamps` was replaced. It started from the correct observation that `created_at` is the start of the transaction, so it can be out of recording order; a cursor on time alone would have skipped or repeated events. The cursor on the pair solves exactly that case.

### 259. Indexes

The migration `fae4d7e28eb6` adds `ix_security_events_created_at_id` and `ix_audit_logs_created_at_id` on `(created_at, id)`. On 50,000 events, `EXPLAIN` shows a backward index scan, with the pair comparison as an index condition and no sort.

### 260. Local validation

- ruff, bandit, pyright -> no problems
- pytest -> 284 passed
- the migration: upgrade, `alembic check`, downgrade (the indexes disappear), then an upgrade and `alembic check` again

New tests: events recorded late appear at their time, pagination by time with equal and out-of-order times returns every event once, an unknown cursor returns an empty page, the audit log is ordered by time.

Reverse check: ordering only by `id`, no tie-break on `id`, a cursor compared only on time, and a cursor compared only on `id` each make at least one test fail.

End-to-end check: two events inserted last, with times in the past, appear through the API and on the Events page at the end of the list, at their time.

## Public Readiness

### 261. Purpose of the stage

Preparing the repository to become public. Checks made first:
- Gitleaks over the whole git history: no secrets
- `backend/.env` is ignored and was never tracked
- the workflows use `pull_request`, not `pull_request_target`, so PRs from forks get no secrets and no token with write access

### 262. Changes

- **PostgreSQL on localhost only**: `docker-compose.yml` now publishes `127.0.0.1:5432`, not `5432` on every interface. The development password is public, so the database must not be reachable from the network. Prometheus and Grafana already listened only on `127.0.0.1`. The existing container picks this up with `docker compose up -d postgres`; the data stays in the volume.
- **Minimal CI permissions**: both workflows declare `permissions: contents: read`, so the GitHub token has no write access, regardless of the repository's settings. Validated with actionlint.
- **MIT license** (`LICENSE`), mentioned in the README.
- New commits use the GitHub noreply address (configured locally in the repository); old commits stay unchanged, with no history rewrite.

Pinning the GitHub actions to SHAs and OpenSSF Scorecard are left for phase C (supply chain).

### 263. Local validation

- `docker compose config` -> valid; the recreated PostgreSQL container listens only on `127.0.0.1:5432`, and the development data was kept
- actionlint -> no problems
- pytest on the recreated container -> 284 passed

## English Documentation

### 264. Translating the documentation

Once the repository was public, the documentation moved to English, and it stays in English from here on. The READMEs and `docs/00`-`docs/03` were translated; the journals keep their numbered sections, so references between documents still hold. The interface stays bilingual (Romanian by default, English available).

Two documents were also reorganized while translating:
- `docs/00`: the current status is a summary grouped by area, instead of a chronological list of every stage (the history stays in the journals), and the finished Sprint 1 plan was replaced by the roadmap
- `docs/02`: the decisions are grouped under one heading per stage, in the original order, exact duplicates were removed, and decisions replaced later are marked *Superseded*

`backend/README.md` had two "Migrations" sections; they were merged, and the session cleanup moved under "Sessions".

## Detection Rules - Phase 1

### 265. Purpose of the stage

Until now there was one detection, brute force on one email, built into the login. Phase A adds the detections that make SentinelCore a SIEM-light, each mapped to the MITRE ATT&CK technique it detects, and a common place where they run, so the ingestion endpoint of the next stage feeds the same rules.

### 266. The engine

`app/services/detection_service.py` holds the rules. Each rule names the event types it watches and the alert type it raises:

| Rule | Watches | Alert | Severity | Technique |
| --- | --- | --- | --- | --- |
| Password spray | `LOGIN_FAILED` | `PASSWORD_SPRAY_DETECTED` | `incident` | T1110.003 |
| Dormant account | `LOGIN_SUCCESS` | `DORMANT_ACCOUNT_LOGIN` | `warn` | T1078 |
| Privileged role | `USER_ROLE_CHANGED` | `PRIVILEGED_ROLE_GRANTED` | `warn` | T1098 |

`run_detection(db, event)` runs after the watched event is committed: by `create_security_event` and by `_commit_user_change` in `user_service`. The alerts it raises are security events like any other, with the `detection` source, so they appear in the event log, the summary, the metrics and the activity of the accounts they name.

- **Alerts only.** The rules do not block anything; responding stays with the operators, through containment. A false positive never locks anyone out. Brute-force protection keeps its block on the email and stays in `login_protection_service`, mapped to T1110.001.
- **No loops.** No rule watches an alert type, and a test checks it.
- **Never in the way.** A failing rule is logged (`Detection failed`) and its alerts are dropped; the action that triggered it, a sign-in for example, still succeeds.
- **Time.** Windows are measured back from the triggering event's own `created_at`, so a late event, once ingestion exists, is judged against the events around it.

`MITRE_TECHNIQUES` in `models/security_event.py` maps each detection type to its technique, and `SecurityEventRead` has the new `mitre_technique` field (`null` for events that are not detections).

### 267. Password spray

A password spray tries one or a few common passwords against many accounts, staying under each account's lockout. The rule counts the different emails that failed to sign in from the event's address within `DETECTION_SPRAY_WINDOW_MINUTES` (15). At `DETECTION_SPRAY_MIN_ACCOUNTS` (10) it raises an `incident` with the address and no account, since the attack targets many.

Counting starts after the latest spray alert for that address, so a continuing attack raises a new alert only after enough new emails, as brute-force protection does after a lockout. Many failures for one email count once: that is brute force, the other rule. Events without an address are skipped.

### 268. Dormant account

A sign-in to an account with no sign-in for `DETECTION_DORMANT_DAYS` (90) days raises a `warn` on the account: an old account that comes back to life is a classic sign of stolen credentials (Valid Accounts). An account that never signed in counts from its creation. The account sees the alert in its own activity.

### 269. Privileged role

Giving an account the `admin` or `security_analyst` role, both of which reach every other account, raises a `warn` with the owner as the actor and the account as the target. Only the owner changes roles, so the alert matters most when the owner's account is the compromised one (Account Manipulation). The role is read from the account after the change; a demotion raises nothing.

### 270. Migrations

`da3df9063709`: the three alert types in `security_event_types`, and the `ix_security_events_ip_type_created` index on `(ip_address, event_type, created_at)`, which serves the spray rule's per-address lookups. On downgrade the alert rows are deleted rather than relabelled: no older type means the same, and each is derived from events that stay.

### 271. Local validation

- ruff check, ruff format --check -> passed
- bandit -> No issues identified (`PASSWORD_SPRAY_DETECTED` is marked `nosec B105`: an event type, not a password)
- pyright -> 0 errors
- pytest -> 302 passed
- the migration: upgrade, `alembic check`, an alert row and a regular event inserted, a downgrade (the alert deleted, the event kept, the index dropped), then an upgrade and `alembic check` again

The new tests (`tests/test_detection.py`) send sign-ins from a fixed address through a test client of their own, since the default one has none. They cover the spray threshold, the alert's fields and message, a continuing spray, one email failing repeatedly, the window, separate addresses, thresholds from settings; a dormant sign-in after a previous one and after creation, recent and new accounts, an old account in regular use, the account's own activity; granting admin and analyst, and a demotion; a failing rule that does not fail the sign-in, no rule watching an alert, the metrics, and `mitre_technique` in the event log. The organization test that filters by target now expects the privileged-role alert beside the role change.

Reverse check: each of the following changes makes at least one test fail: a spray threshold off by one, counting failures instead of emails, ignoring the previous spray alert, ignoring the window, measuring dormancy from creation only, leaving the analyst role out, and dropping either call to `run_detection` or the rule guard.

End-to-end check, with the real backend on a temporary database and Vite running, through the proxy: ten failed sign-ins for ten different emails raised one `password_spray_detected` incident (T1110.003, source `detection`); the first sign-in of an account created 200 days earlier raised `dormant_account_login` ("200 days after the account's creation"); the owner promoting a user to admin through the browser session raised `privileged_role_granted` with the target. The event log returned each with its `mitre_technique`, the summary counted them, and real Firefox screenshots of the event log, in both themes, showed the new names.

## Event Ingestion - Phase 1

### 272. Purpose of the stage

SentinelCore so far saw only its own sign-ins. A SIEM collects signals from the systems around it: a VPN, an identity provider, a cluster's audit log. This stage lets other systems send security events through an API key, and runs the same detection rules on them. It is also how the attack simulator of the next stages will reach the rules: every sign-in to this application comes from the address of its client, so attacks from many addresses can only arrive as reported events.

### 273. API keys

```http
POST /admin/api-keys
{"name": "Corporate VPN", "source": "vpn", "expires_in_days": 90}

GET  /admin/api-keys
POST /admin/api-keys/{key_id}/revoke
```

- Only the owner creates and revokes keys: a key writes into the detection pipeline, and could flood it or mislead it. Admins and analysts list them; the listing is audited (`API_KEYS_VIEWED`).
- A key reads `sck_<prefix>_<secret>`. The 8-character prefix finds the key and is safe to show; the secret is 32 random bytes. The full key is in the creation response only; the database keeps the prefix and a SHA-256 hash of the secret. A fast hash is enough here, unlike for passwords: the secret is random and long, so it cannot be guessed back from its hash.
- Every key expires after 30, 90 or 365 days, chosen at creation, and can be revoked at once. Revoking a revoked key changes nothing.
- `source` (2-50 characters, letters, digits, `_.-`, stored lowercase) is stamped on every event the key sends. `backend` and `detection` are reserved, so an ingested event can never pass for one of the application's own.
- Creating and revoking a key are recorded in the audit log and as security events (`API_KEY_CREATED`, `API_KEY_REVOKED`, `info`), together with the change, in one transaction.

### 274. The ingestion endpoint

```http
POST /ingest/events
Authorization: Bearer sck_1f9fb450_...
{"events": [{"event_type": "login_failed", "occurred_at": "2026-10-09T08:15:00Z",
             "email": "mihai.pop@example.com", "ip_address": "203.0.113.77",
             "user_agent": "Mozilla/5.0 ..."}]}
```

- **Authentication.** A missing, malformed, unknown, revoked or expired key, a wrong secret, or a user's token all get the same `401 Invalid API key`. The secret's hash is compared in constant time. The key's `last_used_at` is updated with each request.
- **What is accepted.** Only sign-ins (`login_success`, `login_failed`), 1-500 per request, all or nothing. `occurred_at` must carry a time zone, be at most 5 minutes ahead of the server and at most a year old. Unknown fields are refused, so a sender cannot set the severity, the source or the message: the server sets the severity (`info` for a success, `warn` for a failure) and writes the message (`Failed sign-in for <email>, reported by <source>`).
- **Storage.** Each event keeps the time it happened as `created_at`, so the event log shows it at that time. A successful sign-in is linked to the account with that email, if there is one; a failed one names only the email, as for the application's own sign-ins.
- **Detection.** The events are stored in one transaction, then go through the detection rules in the order they happened.
- **The answer** is `202` with `{"accepted": N}`. Alerts the events raised are not reported: a sender with a stolen key must not learn what the rules catch.
- The new `sentinelcore_ingested_events_total{source}` metric counts them; there is one series per key source.

### 275. Brute-force protection and reported sign-ins

The lockout protects this application's own sign-in, so it counts only events from the `backend` source. Reported failures reach the detection rules but never lock anyone out of this application, and a reported success never resets this application's failure count, which would otherwise let a stolen key keep a brute-force attack under the limit.

### 276. The user agent of sign-ins

Security events have a new `user_agent` column, filled for this application's sign-ins (success, failure, blocked) from the `User-Agent` header, and for ingested ones from the event. `SecurityEventRead` returns it. The next stage's rule compares devices with it.

### 277. Migrations

`3acb81248c5a`: the `api_keys` table, the `security_events.user_agent` column, `API_KEY_CREATED` and `API_KEY_REVOKED` in both event types, and `API_KEYS_VIEWED` in the audit types. On downgrade the key events are deleted, as no older type means the same, and the table and column are dropped.

### 278. Local validation

- ruff check, ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 344 passed
- the migration: upgrade, `alembic check`, a key, key events, an ingested sign-in with a user agent and an audit row inserted, a downgrade (key events deleted, the ingested sign-in kept, the table and column dropped), then an upgrade and `alembic check` again

The new tests (`tests/test_api_keys.py`, `tests/test_ingestion.py`) cover: a key shown once and stored as a hash, its lifetime, the events and messages; the listing without secrets and its audit entry; only the owner issuing and revoking; invalid names, sources (reserved, also in capitals), lifetimes and extra fields; revoking once and an unknown key; ingested events stored with their source, time, severity, account link and user agent; every kind of missing or invalid key, a wrong secret, revoked and expired keys, a user token; invalid events (type, severity or source set by the sender, future, too old or naive times, bad email, IP or user agent) refusing the whole request; batch bounds; the spray rule firing on ingested events; reported failures and successes leaving the lockout alone; the metric; and the user agent of this application's sign-ins.

Reverse check: each of the following changes makes at least one test fail: accepting a revoked key, accepting an expired key, skipping the secret comparison, storing events at the time they arrive, linking failed sign-ins to accounts, skipping detection for ingested events, counting reported failures toward the lockout, letting a reported success reset it, dropping the reserved-source check, letting admins issue keys, and not recording the user agent. Two of these were not caught at first; the lockout test was tightened and the reset test added.

End-to-end check, with the real backend on a temporary database and Vite running, through the proxy: the owner created a key (a cookie request without the CSRF header got `403`), an admin's attempt got `403`; twelve failed sign-ins for twelve emails from `203.0.113.77` and a sign-in from `198.51.100.20` were accepted (`202`, `{"accepted": 13}`) and raised one `password_spray_detected` incident; a wrong key got `401`; after the owner revoked the key, it got `401` too. The database held the prefix and a 64-character hash, without the secret. Real Firefox screenshots of the event log in both themes and of the audit log.


## Detection Rules - Unfamiliar Network and Device

### 279. Purpose of the stage

Stolen credentials work from anywhere, so a sign-in that is valid but comes from a place and a machine the account has never used is a classic sign of Valid Accounts (T1078). This stage adds that rule, on the `user_agent` column the ingestion stage introduced. It uses no GeoIP database: the network is the address's block, and the device is the browser and system named by the user agent.

### 280. The rule

`detect_unfamiliar_sign_in` in `app/services/detection_service.py` watches `LOGIN_SUCCESS` and raises `UNFAMILIAR_SIGN_IN` (`warn`, T1078) on the account:

- **Network.** Addresses in the same /24 (IPv4) or /64 (IPv6) count as one network, since a home or office router hands out addresses from one such block (`network_of`).
- **Device.** The user agent without its version numbers (`device_of`), so `Firefox/143.0` and `Firefox/144.0` are the same device and a browser update does not look like a new machine.
- **Both.** Only a new network *and* a new device alert. Each alone is common (a trip, a café, a new laptop at home), and alerting on either would bury the real cases.
- **Habits.** The account's sign-ins of the last `DETECTION_UNFAMILIAR_LOOKBACK_DAYS` (90) days that recorded both an address and a user agent. Older sign-ins are forgotten.
- **Learning.** With fewer than `DETECTION_UNFAMILIAR_MIN_SIGN_INS` (3) such sign-ins the account is not judged, so a new account, or one whose history predates the `user_agent` column, does not alert on its first sign-ins.
- **Not judged.** A sign-in without an address, a valid address, a user agent or an account (an ingested sign-in for an unknown email).
- **Once.** A flagged sign-in becomes part of the habits, so repeated sign-ins from the same new place alert once.

The habits are read with one grouped query, `(ip_address, user_agent, count)`, measured back from the sign-in's own time; an ingested sign-in that arrives late is judged against the sign-ins before it. With the default settings, where the lookback and the dormancy period are both 90 days, a dormant account that signs in from a new place has no habits in the lookback, so it raises the dormant alert only.

The alert carries the sign-in's address and user agent: the `Alert` dataclass gained a `user_agent` field, and `run_detection` stores it. The message names the network: `Sign-in to user_id=7 from an unfamiliar network (203.0.113.0/24) and device`.

### 281. Limits

- The rule learns from every successful sign-in, including an attacker's: after the first alert, the same place is familiar. The alert is the signal; it is not repeated.
- An attacker who copies the victim's user agent and signs in from a new network is not flagged. The user agent is sent by the client, so the device is a hint, not a proof.
- Addresses behind carrier-grade NAT or a VPN change networks often; the "and device" condition is what keeps those quiet.

### 282. Migrations

`1c12aa5d76da`: `UNFAMILIAR_SIGN_IN` in `security_event_types`. On downgrade the alerts are deleted (each is derived from sign-ins that stay) and the type is recreated without the value.

### 283. Local validation

- ruff check, ruff format --check -> passed
- bandit -> No issues identified
- pyright -> 0 errors
- pytest -> 356 passed
- the migration: upgrade, `alembic check`, an alert row inserted, a downgrade (the alert deleted, the value gone from the type), then an upgrade and `alembic check` again, on a temporary database

The new tests (`tests/test_detection.py`) sign in from any address and user agent through a client of their own, after recording earlier sign-ins for the account. They cover the alert's fields and message; a known device on a new network, a new device on a known network and a browser update, none of which alert; IPv6 grouped by /64; the learning period; the lookback; sign-ins without a user agent, which teach nothing and are not judged; one alert for repeated sign-ins; and an ingested sign-in judged at its own time.

Reverse check: each of the following changes makes at least one test fail: "or" instead of "and", no version stripping, /32 instead of /24, /128 instead of /64, no learning period, no lookback, no upper time bound, counting sign-ins without a user agent, judging a sign-in without one, dropping the alert's user agent, `incident` instead of `warn`, and the rule left out of `RULES` (12 of 12).

End-to-end check, with the real backend on a temporary database and Vite running, through the proxy: the owner created a key and sent seven sign-ins for one account through ingestion (three from a home network with Firefox, then a Firefox update, a known Firefox on a new network, and two Chrome sign-ins from a new network). Exactly one `unfamiliar_sign_in` alert was raised, for the first Chrome sign-in, naming `203.0.113.0/24`; the response said only `accepted: 7`. The account's real sign-in through the browser, from a new network with its known Firefox, raised nothing. Headless Firefox, signed in as the owner and as the account, loaded the organization's event log (light, dark, phone width) and the account's own activity (light, dark at phone width); each page's event request returned `200` and was audited.

## Attack Simulator and Detection Evaluation

### 284. Purpose of the stage

The detection rules were tested one by one, each against the case it was written for. That says they work, not how well: how many attacks they catch, how often they alarm on ordinary behaviour, and how long an attack runs before it is seen. The attack simulator measures exactly that, and its report is the evaluation of the detection part of the project.

### 285. How it runs

`backend/simulator/` is a separate package, not part of the deployed application, run with `python -m simulator`. It talks to a running instance over HTTP through the public API, as an outside system would: an owner account signs in, creates an API key with the `simulator` source, and revokes it at the end, even after a failure. The same code runs in the tests over FastAPI's `TestClient`, which is an httpx client.

- `population.py`: 26 synthetic people (20 active, 5 dormant, 1 back from leave), their devices (user agents) and 30 days of routine sign-ins, all from one seeded random generator.
- `attacks.py`: the attacks, five per rule, and the alert that would mean each was caught.
- `client.py`: the API calls.
- `runner.py`: plays the routine, then the attacks step by step, and records the alerts after each step.
- `evaluation.py`: turns the observations into metrics; it makes no requests, so it is tested directly.
- `report.py`: the Markdown and JSON report.

The simulator only attacks `localhost` unless `--allow-remote` is given. The owner's password comes from `SENTINELCORE_OWNER_PASSWORD` or a prompt, never the command line. The synthetic people's passwords are random, kept out of `repr`, and never written.

### 286. The routine and the benign cases

Thirty days, oldest first, through ingestion: office sign-ins on workdays from one shared address (`192.0.2.10`, an office behind NAT), with a typo now and then; evening and weekend sign-ins from home, each from a new address in the person's home network (/24, or /64 for a quarter of them on IPv6), on a phone or the laptop; every browser updated on day 15. On the first day everyone signs in from both the office and home: the organization is older than the window, and that day stands for the months before it. Without it, every person's first evening at home would be a new network and a new device.

Benign cases are routine that a rule could take for an attack. Three must stay quiet: a trip with a known laptop, a new phone at home, and the routine itself. Three are known limits of the rules' design and are expected to alert: a new laptop bought on a trip (unfamiliar network and device), a return after more than 100 days of leave (dormant account), and a password change day on which twelve people type their old password once behind the office's single address (password spray).

### 287. The attacks and the metrics

| Attack | Technique | How it is played | Alert |
| --- | --- | --- | --- |
| Password spray | T1110.003 | 10-14 emails (real ones and guesses), one failed attempt each, 30 seconds apart, from one address, through ingestion | `password_spray_detected` |
| Dormant account | T1078 | a sign-in to an account unused for over 100 days, from the attacker's network and computer, through ingestion | `dormant_account_login` |
| Unfamiliar network and device | T1078 | a sign-in to an active account from the attacker's network and computer, through ingestion | `unfamiliar_sign_in` |
| Brute force | T1110.001 | eight wrong passwords for one account through the real `POST /auth/login`, since the lockout counts only this application's own sign-ins | `brute_force_detected` |
| Privileged role | T1098 | the owner makes an account an admin through the real API | `privileged_role_granted` |

Each attack targets people of its own. Ingested attack steps are dated in the hour before the run, so they keep a real attack's pace; brute force and role changes happen when they are sent.

After every step the simulator reads the alerts newer than the last one it saw. An attack is detected when an alert it would raise appears (right type, naming its address, email or account); every other alert is a false positive. Routine alerts are put down to the benign case whose emails or addresses they name. The metrics:

- **detection rate**, per rule and overall;
- **false positives**, with their cause, per 1,000 routine sign-in attempts, and **precision** (the share of alerts that point at an attack);
- **time to detect** in attack time, from the attack's first step to the one after which the alert appeared, and in steps;
- **pipeline latency**, the duration of the request that raised the alert. Detection runs inside that request, so the alert exists when it returns.

Reading alerts is a read of individual events and is audited: a run leaves about 120 `SECURITY_EVENTS_VIEWED` entries, the trace of an operator watching the alerts.

### 288. Results, and what the simulator found

On a fresh database (`docs/evaluation/report.md`, seed 42): 25 of 25 attacks detected; 3 false positives over 796 routine sign-in attempts (3.8 per 1,000), exactly the three benign cases expected to alert; 89% precision. A spray is seen at its tenth email, 4.5 minutes into it; brute force at the fifth wrong password; the others at their first step. Every alert exists within about 10 ms of the request that raised it (60 ms for brute force, which includes password hashing).

A second run on the same database detected **0 of 5** sprays. The spray rule counts failures after the latest spray alert for the address (§267), and alerts are stamped with the server's clock when they are raised, while ingested failures carry the time they happened. Once an address has an alert, failures reported later but dated before that alert are never counted. With real-time ingestion the two clocks agree and nothing is lost; with a delayed or replayed log, a spray from an address that already raised an alert goes unseen. The same run showed a correct side effect: two runs' brute force attempts, all from `127.0.0.1`, failed for ten different emails within 15 minutes, which is a spray from that address. The report therefore warns when the database already held alerts, and the simulator should be run on a fresh one.

### 289. Limits of the evaluation

- The attacks are played the way the rules expect them. Evasive variants (a spray slower than the window, a copied user agent) come next, to measure what the rules miss.
- Five attacks per rule against one synthetic organization: the rates describe this scenario, not real attacks in general.
- The seed fixes the people, devices and behaviour; the calendar follows the day of the run (workdays, weekends), so counts can differ slightly between days.
- The accounts are registered at the start of the run, after their ingested history; the rules do not read creation dates except for an account that never signed in, so this does not change the results.

### 290. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified; CI now scans `simulator` too
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 367 passed; `tests/test_simulator.py` runs the whole simulation in-process and requires every attack detected and exactly the three expected false positives
- the same outcome on six seeds (1, 2, 3, 42, 99, 1234), checked once
- the real backend on a temporary database: the command line run above, the key revoked afterwards, the report regenerated on a fresh database

Reverse check: each of the following changes makes at least one test fail: an alert of the right type naming something else counted as detection, steps to detect off by one, time measured from the wrong step, no cause for routine alerts, alerts raised during an attack but naming something else dropped, every benign case marked as expected, the key left unrevoked, the routine without its first day, alerts from before the run counted, no `localhost` guard, routine alerts not collected, a spray without its pace, a used database not noticed, and the report without its warning (14 of 14).

## Alert Event Time

### 291. Purpose of the stage

The attack simulator found that a second run on the same database detected 0 of 5 password sprays (§288). The cause was not the spray rule's counting but two clocks mixed in one comparison: alerts are stamped with the server's clock when they are raised (`created_at`), while ingested events carry the time they happened. The spray rule counted failures after the latest spray alert for the address, by `created_at`. Once an address had an alert, any failure reported later but dated before that alert was never counted, so a spray in a delayed or replayed log went unseen. Logs from the systems SentinelCore is meant to watch (a cluster's audit log, a runtime detector, a cloud trail) often arrive in batches, minutes or hours late, so every rule that looks at earlier alerts needs the event's time, not the server's.

### 292. occurred_at on alerts

`security_events.occurred_at` (nullable) holds, for alerts, the time of the event that raised them. `created_at` stays the time the alert was raised, so a new alert still appears at the top of the event log and in the overview's last 24 hours, where an analyst looks. Other events leave it empty: their `created_at` is already their own time.

- `run_detection` sets it to the triggering event's `created_at` for every rule's alert.
- The brute-force incident sets it to the database clock: it is raised by this application's own sign-in, as it happens.
- `SecurityEventRead` returns it (`null` for events that are not alerts). The difference between the two times is the delay with which the event reached SentinelCore.

### 293. The spray rule

`detect_password_spray` now looks for the latest spray alert for the address **by `occurred_at`, and only up to the event's own time**. Counting starts after that alert, inside the window, as before. In consequence:

- a spray reported late is detected, whether the address's other alert is about an earlier or a later spray;
- a log delivered twice raises no second alert: the replayed failure that crossed the threshold finds the alert about itself;
- in real time nothing changes, since both clocks agree.

Brute force did not need the change: its lockout counts only this application's own sign-ins, which carry the server's time.

### 294. Migrations

`394273cbc522`: the `occurred_at` column. Existing alerts get their `created_at`: the triggering event's time was not kept, and for events recorded as they happened it is the same moment. Downgrade drops the column.

### 295. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 371 passed
- the migration on a temporary database: an alert and a regular event inserted before it, an upgrade (the alert gets its `created_at`, the event stays empty), `alembic check`, a downgrade (the column gone, the rows kept), then an upgrade and `alembic check` again

The new tests cover a spray reported late beside an alert about an earlier and about a later spray, a replayed spray, the time kept on an alert and on the brute-force incident, and the field in the event log.

Reverse check: each of the following changes makes at least one test fail: looking up the latest alert by `created_at` again, dropping the "up to the event's time" bound, no deduplication at all, alerts without `occurred_at`, the brute-force incident without it, and the API without it (6 of 6).

Simulator: on a fresh database, the same results as before (25 of 25, 3 false positives; report regenerated). Two runs back to back on one database: the second now detects 5 of 5 sprays (0 of 5 before), at the fifth to seventh email instead of the tenth, because the two runs use the same attacker addresses at the same times of day and their attempts add up into one spray per address. Its brute force attempts, all from `127.0.0.1`, likewise add up with the first run's into a spray from that address. Both are correct, and the reason the simulator should still run on a fresh database.

## Attack Simulator - Evasive Variants

### 296. Purpose of the stage

The first evaluation played each attack the way its rule expects it, and all 25 were caught. That measures whether the rules work, not where they stop working. This stage adds attacks built to pass under one rule each, the way a careful attacker would, so the report also shows what the rules miss and why.

### 297. The variants

`plan_evasions` in `simulator/attacks.py`, five of each, played before the other attacks and dated between four hours and 75 minutes before the run:

| Variant | Technique | Passes under | How |
| --- | --- | --- | --- |
| `slow-spray` | T1110.003 | Password spray | 10-14 emails from one address, one attempt every 2 minutes: at most eight fall in the 15-minute window |
| `distributed-spray` | T1110.003 | Password spray | 12 emails, each from another address (a botnet or residential proxies): the rule counts per address |
| `copied-user-agent` | T1078 | Unfamiliar network and device | a stolen password used from the attacker's network with the victim's own user agent, which a phishing page can record |
| `idle-account` | T1078 | Dormant account | an account unused for 85 days, under the 90-day threshold, with too few recent sign-ins for the unfamiliar sign-in rule to judge it |

The organization grew to 36 people: five more active ones, whose user agents are copied, and five idle accounts. Why each variant passes assumes the default thresholds.

Slow brute force is not simulated: its lockout counts only this application's own sign-ins, in real time, so it cannot be replayed in seconds through ingestion. Waiting out the window for real would make a run take hours.

### 298. Counting them

An `Attack` with an `evasion` (the reason it passes) is evasive. It counts as caught by **any** alert that names its addresses or emails, whichever rule raised it: defence in depth would count. Evasions are reported apart from the detection rate, in their own table (variant, technique, the rule it passes under, why, how many were caught and by which alert), and marked in the list of attacks. The detection rate stays that of the attacks the rules are built for; mixing the two would blur "the rule works" with "the rule has a limit by design".

### 299. Results

On a fresh database (`docs/evaluation/report.md`, seed 42): 25 of 25 attacks detected, **0 of 20 evasive variants**, and the same 3 explained false positives, now over 1,040 routine sign-in attempts (2.9 per 1,000). No rule catches any variant indirectly. These are limits to state, not bugs to fix here: lowering the spray threshold or widening its window trades them for more false positives on a busy office address, counting across addresses needs another signal (many emails failing at once, whatever the address), and a user agent is chosen by the client. They are the starting points for future rules.

### 300. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 373 passed; the in-process simulation now also requires every evasive variant to pass unseen, so a rule that starts catching one shows up as a changed result
- the same outcome on six seeds (1, 2, 3, 42, 99, 1234), checked once
- the real backend on a temporary database: the command line run, the report regenerated

Reverse check: each of the following changes makes at least one test fail: an evasion caught only by the rule it targets, evasions counted in the detection rate, a slow spray at full speed, a distributed spray from one address, a copied user agent that is not copied, an idle account past the threshold, the catching alert not recorded, and the report without evasion rows (8 of 8).

## Invitations Instead of Public Sign-Up

### 301. Purpose of the stage

`POST /auth/register` was public: anyone who could reach the API could create an account and join the organization with the `user` role. Its answer, "Email already registered", also told an outsider which emails had accounts, the list a password spray starts from. An organization decides who joins, so accounts now come only from invitations, and the first owner from the command line.

### 302. Invitations

The `invitations` table (`app/models/invitation.py`) keeps the email, the role, the author, the expiry and when the invitation was accepted (and by which account) or revoked. Endpoints (`app/api/routes/invitations.py`):

- `POST /admin/invitations`: admins offer `user` or `security_analyst`, the owner also `admin`; `owner` is refused by validation (`422`), anything else above the caller's reach with `403`. An email with an account gets `409`. An open invitation for the same email is revoked and replaced, and the event says so. A partial unique index on `email` where neither `accepted_at` nor `revoked_at` is set is the last guard when two operators invite the same email at once (`409`).
- `GET /admin/invitations` for operators, audited as `invitations_viewed`; `POST /admin/invitations/{id}/revoke` for whoever could have made it.
- `POST /auth/invitations/preview` and `/accept`, without an account. The token is in the body, never in the path, so it does not reach access logs. Acceptance takes the username and password, creates the account with the invitation's email and role, and marks the invitation used.

### 303. The token

A token reads `sci_<prefix>_<secret>`, built exactly like an API key. The code that issues, splits and compares them moved from `api_key_service.py` to `app/core/secret_tokens.py`, shared by both: 32 random bytes, a SHA-256 hash stored, compared in constant time, with the same work when the prefix is unknown. Invitations last `INVITATION_EXPIRE_HOURS` (72 by default, 1-720).

`find_open_invitation` accepts a token only if it is known, matches, is neither used, revoked nor expired, and its author is still active and may still grant its role. Every failure gives the same `404`, "This invitation is not valid. Ask for a new one.", so a token cannot be probed for which one it is. On acceptance the row is read `FOR UPDATE`: a second request with the same token waits, then finds it used.

A taken username returns `400`: only someone holding a valid invitation can ask, and sign-in is by email. An email that got an account since the invitation, caught before creating the account or by the unique index in a race, returns the same `404` as any unusable token.

### 304. Accounts and the T1098 rule

`create_user` became `stage_user` and `commit_account_created` (`app/services/user_service.py`): the account and its `user_registered` audit and security events are committed together. The account is now the events' target too, and the privileged role rule also watches `user_registered`: joining as `admin` or `security_analyst` raises `privileged_role_granted` (T1098), as a role change does. Without this, an invitation would be a way to create a privileged account no rule sees.

### 305. The first owner

`python -m app.cli create-owner --email ... --username ...` reads the password from `SENTINELCORE_OWNER_PASSWORD` or asks for it twice without echoing it, and refuses once the organization has an owner. Validation errors name only the field and the problem, never the value, which could be the password.

### 306. Tests and the simulator

Tests created their accounts through `/auth/register`. They now use `tests/accounts.py`, which goes through `stage_user` and `commit_account_created`, the same path an accepted invitation takes, in a database session of its own. Two tests that checked the IP address on the registration event now check it on sign-ins; the invitation tests check it on acceptance.

That helper exposed a hidden problem: pytest loaded `conftest.py` as the module `conftest`, while `from tests.conftest import ...` loaded it a second time as `tests.conftest`, with a second engine. The fixture disposed of only the first engine's connections between tests, so the second kept server-side prepared statements bound to the previous test's enum types (`cache lookup failed for type`). An empty `tests/__init__.py` makes both names the same module.

The simulator invites each of its people as the owner and accepts on their behalf (`add_person` in `simulator/client.py`); its test creates the owner through `create_owner`, as the command line does.

### 307. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 405 passed, 51 of them in `tests/test_invitations.py`
- the migration on a temporary database: upgrade, `alembic check`, downgrade, upgrade, `alembic check`
- the real backend on that database: the owner created from the command line (a second attempt refused), the simulator run through invitations with the same results (25 of 25, 3 false positives), an admin invited and accepted over HTTP raising the T1098 alert, `/auth/register` answering `404`, and the token absent from the server's log
- Gitleaks on `backend/app`, `tests`, `simulator` and `migrations` -> no leaks

Reverse check: each of the following changes makes at least one test fail: an admin allowed to invite an admin, an inactive author's invitation accepted, an expired, revoked or used token accepted, the author's role not checked again, no row lock, the secret not compared, the old invitation kept open, the T1098 rule blind to new accounts, a second owner allowed, the command line echoing the input, a distinct answer for an expired token, an admin revoking an owner's admin invitation, the email race reported as a taken username, an existing account invited, the token stored as is, a used invitation revoked, and public sign-up still answering (19 of 20). The one that passes lets the analyst through the route's role check; the table of grantable roles refuses them with the same `403`, so the behaviour does not change.

## Security Trends in the Summary

### 308. Purpose of the stage

The interface gained a threat status band above every organization page and seven-day trends on the overview. Both read `GET /security/summary`, which now returns the counts they need. The endpoint stays unaudited: everything it returns is a count, never a record.

### 309. New fields

`get_security_summary` (`app/services/security_event_service.py`) adds:

- `hourly` and `daily`: 24 windows of an hour and 7 of a day, oldest first, each with its start and its counts per severity. Windows are measured back from `generated_at` on the database clock, not aligned to calendar hours or days, so there is no time zone to choose, the hours add up to `last_24h` and the days to `last_7d`. One grouped query per series computes each event's age in whole windows; an event stamped exactly at the start of the oldest window counts in it, as in the totals.
- `techniques_7d`: alerts per MITRE ATT&CK technique over 7 days, the most frequent first, with the event types behind each, so the interface opens them in the event log without its own copy of the mapping. T1078 gathers `dormant_account_login` and `unfamiliar_sign_in`.
- `threat_level`: `incident` when an incident was recorded in the last 24 hours, `warn` when an alert from the `detection` source was, `calm` otherwise. Ordinary warnings, such as blocked sign-ins, do not raise the level: with real traffic it would stay at `warn`.
- `latest_detection`: the technique and time of the newest event mapped to a technique in the last 24 hours, or null. No account or address, which would make the summary a read of a record.

### 310. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 411 passed

The new tests place events in their hour and day, check the window starts and that the windows add up to the totals, merge the two T1078 alert types and order the techniques, keep the latest detection free of accounts and addresses, and set the threat level for no events, a blocked sign-in, a detection alert, an incident, and an alert older than a day.

Reverse check: each of the following changes makes at least one test fail: windows listed newest first, the level ignoring detection alerts, warnings from any source raising it, techniques counted per event type, techniques least frequent first, and the latest detection taken from all time (6 of 6).

## Demo Data

### 311. Purpose of the stage

`make demo` shows the application with a history behind it: ninety days of a synthetic organization, built in one run on a separate `sentinelcore_demo` database, then served until Ctrl+C. It reuses the attack simulator rather than a second generator, so the demo's people, routine and attacks are the ones the evaluation measures.

### 312. How the history is built

`simulator/demo.py`, run by `scripts/demo.sh`:

- `build_organization` takes the number of days (90 here, 30 for the evaluation, unchanged) and can run the routine up to the current moment, so the demo shows this morning's sign-ins. People's emails drop the run tag when none is given.
- `plan_attacks` is reused as is. `place_in_history` then moves each attack that goes through ingestion to a random moment of a day in its window: any day for sprays; after the first two weeks for a stolen password used from an unknown place, which needs the victim's habits; the last ten days for dormant accounts, last used 100 days before the run; the last eight for the idle accounts, which must stay under three sign-ins in the 90 days before the attack. Each gap within a burst is stretched or shrunk by up to 30 %.
- Routine and attacks are reported together, oldest first, in batches of 500. Detection judges each event against the events before its own time, so the alerts are those the evaluation would raise.
- Brute force and admin role grants cannot be backdated, so two and one of them happen live. Operators then respond through the API: the analyst closes a brute-forced account's sessions and locks the account used from an unknown place, the admin deactivates two dormant accounts and invites three people, revoking a fourth invitation, and the owner promotes someone to analyst and retires an old API key.
- The simulator's client now signs in as any operator and covers invitations, status, locks and session revocation.

### 313. Alerts at their event's time

Lists, time ranges, the summary and the threat band order and count alerts by `created_at`, the detection time, as an alert queue should: a late-reported attack must still reach the top. In a history built in one run, every alert would carry the time of the run. `place_alerts_at_event_time` therefore sets each alert raised from the history to its `occurred_at` plus 2 to 40 seconds, the latency of a log shipper and the pipeline. It is the only step that writes to the database directly, and it runs only when the database is `sentinelcore_demo`. Alerts raised live keep their time.

The module loads every model, as `migrations/env.py` does: run on its own, it must resolve the foreign keys of the alerts it updates. A real run caught this; a test now runs the check in a fresh interpreter.

### 314. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 420 passed
- shellcheck on `scripts/demo.sh` -> no issues

The new tests place every attack in its window and before midnight, keep each burst's drift within bounds, spread the attacks over the history, give the same history for a seed and a different one for another, run the routine up to the moment of the run only when asked, and run the whole demo in-process: every planned alert raised, each historical alert moved to seconds after its event and before the day of the run, the live attacks and role grants of the day, the morning's routine, the operators' response, both API keys, and the refusal of other databases and remote hosts.

Reverse check: 15 of 19 changes make at least one test fail: windows ignored or widened, no drift or too much, no morning routine in the demo or in the population, routine kept past the moment of the run, the fix-up skipped, without delay or moving the day's alerts, no database or host guard, the operators' lock, revocation or key retirement left out. The other four change nothing observable: reporting the attacks after the routine (rules compare event times, not arrival order), dropping the alert source from the fix-up (only alerts have `occurred_at`), a different number of live brute force attacks (the test reads the same setting), and loading the user model alone (the invitation model loads it).

End-to-end check: `scripts/demo.sh` on this machine created the database, migrated it, created the owner, seeded 2,959 sign-ins and 38 attacks, moved 18 alerts and served the app; stopping the frontend stopped the backend too. Headless Firefox took the overview (dark, light at phone width), the alerts over all time (light) and the audit log (dark). The first run showed an empty day before the run's own actions; the routine now reaches the moment of the run.

## Organizations

### 315. Purpose of the stage

SentinelCore now keeps several organizations apart, the first of five stages decided in one design session (see the decisions log). This stage gives every record an organization and lets the platform owner manage organizations. Reads are not limited yet; the next stage scopes every endpoint and adds row-level security after it.

### 316. Model and migration

- `organizations` (`app/models/organization.py`): a unique name, a unique slug that never changes, and `suspended_at`. None is ever deleted.
- `organization_id` on `users`, `invitations` and `api_keys` (required on the last two) and on `security_events` and `audit_logs` (empty for the platform's own records). A check constraint, `ck_users_owner_has_no_organization`, makes the database itself refuse an owner with an organization or anyone else without one.
- Migration `98e290d25920` moves everything already stored into an organization named "Default", created only when there is something to move. The owner's own sign-ins and sessions, and failed sign-ins of this application naming no account, stay with the platform. The backfill was checked on a database holding each kind of row; the first version skipped rows whose `user_id` was empty, because `NULL IN (...)` is neither true nor false, and every comparison is now wrapped in `COALESCE(..., false)`. New event types: `organization_created`, `organization_renamed`, `organization_suspended`, `organization_reactivated`, and the audit type `organizations_viewed`; the downgrade recreates both enum types.

### 317. Which organization a record belongs to

`app/services/tenancy.py` holds one rule for every event and audit record that does not name its organization itself: an action on an account belongs to that account's organization, even when the platform owner takes it; otherwise the record belongs to the organization of the account that acted or signed in; otherwise, for a sign-in naming an email, to the organization of the account with that email; otherwise to the platform. Records about something an organization owns name it explicitly: invitations, API keys, the organization's own changes, ingested events (the key's organization) and the alerts they raise (the triggering event's organization).

Ingestion now links a successful sign-in only to an account of the key's own organization, so a key cannot attach events to another organization's account.

### 318. Organizations API and suspension

- `GET`, `POST /admin/organizations`, `PATCH /admin/organizations/{id}` (name only), `POST .../suspend` and `.../reactivate`, for the owner alone. Each change is recorded in the organization's own logs, so its members will see what the platform did.
- Suspending closes every member's session in the same transaction. While it lasts, `may_sign_in` (`user_service.py`) refuses members at sign-in and on every request with the same `403 Inactive user` a deactivated account gets; `authenticate_api_key` refuses the organization's keys as unknown keys (`401 Invalid API key`); `find_open_invitation` refuses its invitations with the usual `404`. Nothing new can be made in it (`409`).
- Invitations name their organization: the owner sends `organization_id` (`422` without it, `404` unknown, `409` suspended); an admin invites into their own and gets `403` for naming one. Accepting puts the account in the invitation's organization. API keys take an `organization_id` from the owner the same way.
- The simulator creates an organization before inviting its people; the demo puts its people in "Acme".

A limit of one account per email across the platform: an admin who invites an address that already has an account, in any organization, learns that it exists. It is recorded for the threat model.

### 319. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 447 passed
- migration: upgrade, `alembic check`, downgrade, upgrade on a temporary database, with the backfill checked on rows of each kind

Test accounts now join an organization named "test" (`tests/accounts.py`), and `set_role` clears the organization when a test makes an account the owner.

The new tests cover: only the owner manages organizations; creating one, with its events in its own logs and the listing on the platform's; unique names and slugs; slug format; renaming that keeps the slug, refuses a taken name and leaves nothing half done; suspension closing sessions and refusing members exactly as deactivated accounts, keys exactly as unknown keys and invitations exactly as invalid ones; nothing new made in a suspended organization; the owner naming the organization and the account joining it; an admin inviting only into their own; sign-ins, failed sign-ins and lockouts belonging to the account or the platform; the owner's action on an account and the owner's read of an account belonging to its organization; ingested events and their alerts belonging to the key's organization, never linked to another's account; the database refusing an owner with an organization and an account without one.

Reverse check: each of the following changes makes at least one test fail: the actor's organization taking precedence over the target's, no lookup by email, ingestion linking other organizations' accounts, ingested events or alerts without an organization, sign-in or sessions ignoring suspension, keys or invitations ignoring it, suspension keeping sessions, an admin naming an organization, the owner not naming one, new things made in a suspended organization, organization, key, invitation or lockout events left on the platform, no rollback after a taken name, a changeable slug, and admins managing organizations (20 of 20).

End-to-end check: `make demo` built the demo in organization "Acme"; through the running API, a new member and a new key worked, were refused during a suspension (`403 Inactive user`, `401 Invalid API key`) and worked again after reactivation.

## Isolation between organizations

### 320. Purpose of the stage

The second of the five stages: every read is now limited to the caller's organization. Members see only their own organization's records; the platform owner sees every organization and the platform's own records, or one organization they name. Row-level security in PostgreSQL follows in the next stage, behind this filtering.

### 321. Scopes

- `Scope` (`app/services/tenancy.py`) says which records a read may return: one organization's, or everything. `scope_of(user)` gives everything to the owner and their own organization to anyone else; `Scope.conditions(column)` turns it into the `WHERE` condition, and `Scope.includes(id)` checks one record.
- `read_scope` (`app/api/deps.py`) works out a listing's scope from the optional `organization_id` query parameter: only the owner may send it (`403 Insufficient permissions` for anyone else, even naming their own), and an unknown one answers `404 Organization not found`. The filter models accept `organization_id` (`EventFilters`, `UserFilters`), since they reject unknown parameters; `GET /admin/invitations`, `GET /admin/api-keys` and `GET /security/summary` take it as a plain parameter.
- Scoped: the security event, audit log, user, invitation and API key listings, and every figure of the summary (severities, failures and their addresses, locked logins, accounts, trends, techniques, the threat level and the latest detection).
- Read schemas now carry `organization_id` (`UserRead`, `SecurityEventRead`, `AuditLogRead`; invitations and keys already did), for the owner's organization column in the interface.

### 322. Records of another organization

- `_get_user_or_404` (`admin_users.py`) and `_get_invitation_or_404` (`invitations.py`) look a record up through the caller's scope, so an account or invitation of another organization answers with the same `404` and body as a missing one, for reads and actions alike. The owner's account is outside every organization, so a member now gets `404` for it where they used to get `403 Cannot ... an owner`.
- Pagination: `fetch_page` used to look up the cursor's time by id alone. A member passing the id of another organization's record got their own records older than it, which tells when that record was made. The cursor is now looked up under the same conditions as the page, so a foreign cursor gives an empty page, as an unknown one does.
- An account's history (`list_user_activity`, for its owner and for operators) leaves out failed sign-ins that only name its email when another organization's systems reported them.

### 323. The owner's reads in the audit log

`audit_read` (`app/services/audit_service.py`) records a listing. A read inside one organization, by a member or by the owner naming it, is recorded in that organization. The owner's read of everything is recorded in each organization whose records it returned, so every organization sees when the owner saw its data, and on the platform when it returned the platform's own records or nothing at all. A read of one account was already recorded in the account's organization.

### 324. Detection within one organization

`detect_password_spray` counts failed sign-ins from an address, and looks for its earlier alerts, only within the event's organization, or within the platform's events for failures naming no account. Before, failures at two organizations added up to one spray, and one organization's alert restarted another's count. The account rules (dormant account, unfamiliar sign-in, privileged role) follow one account, which belongs to one organization, so they needed no change; the module docstring now says so.

### 325. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 500 passed
- Gitleaks on `backend` and `docs` -> no leaks found
- no migration in this stage

`tests/test_tenant_isolation.py` (16 tests, 57 cases) sets up two organizations and the owner. It covers: each listing showing a member (admin or analyst) only their organization; the owner seeing all, or the one named; the owner's account missing from a member's user list; `organization_id` refused to members on every listing and the summary, and an unknown one answering `404` to the owner; nothing in another organization changing any figure of the summary, and an organization without detections staying calm beside others that have some; a cursor from another organization answering as an unknown one; every account read and action, on another organization's account and on the owner's, answering exactly as a missing account and changing nothing; the same for an invitation; an account's history leaving out another organization's reports for its email; the owner's reads recorded in each organization they showed, in the one named, and on the platform for an empty page, and visible in the organization's own audit log; a spray counted within one organization, a spray on unknown emails belonging to the platform, and another organization's alert not restarting the count.

Seeded records in older tests now belong to the test organization, and the rows where a member targets the owner moved from the `403` tables to the isolation tests, where they answer `404`.

Reverse check: each of the following changes makes at least one test fail: a scope with no condition, a scope including everything, a member naming an organization, an unknown organization accepted, the owner's filter ignored, the owner's reads recorded only on the platform, an empty read not recorded, a filtered read recorded on the platform, the spray counting or restarting across organizations, an account's history showing other organizations' reports, each of the eight summary queries without its scope, each of the five listings without its scope, the account and invitation lookups without the scope, and the cursor looked up outside the page's conditions (27 of 27).

## Row-level security

### 326. Purpose of the stage

The third of the five stages: PostgreSQL holds the organization boundary itself, behind the application's filters. A query that forgets its `WHERE` clause, or a new endpoint written without one, still gets one organization's rows only.

### 327. Two database roles

- The migrations sign in as the owner of the tables (`MIGRATIONS_DATABASE_URL`; without it, `DATABASE_URL`). The API signs in as `sentinelcore_app`, which migration `5d1a3c7e9b20` creates without the right to sign in. `python -m app.cli grant-api-login` then lets it sign in with the password in `DATABASE_URL`, and refuses a role that is a superuser or has `BYPASSRLS`. Roles belong to the whole server, so the development, test and demo databases share it, with the same public development password.
- Superusers and the owner of a table bypass its policies, so the API must never sign in as either. `/health/ready` answers `503` with `"database": "unsafe role"` when it does, and logs why.
- The API gets only what it uses: `SELECT, INSERT, UPDATE` on organizations, users, API keys and invitations, `DELETE` on sessions as well, and only `SELECT, INSERT` on `security_events` and `audit_logs`, so it cannot rewrite history. The demo moves its alerts' times as the owner of the tables.

### 328. Policies and the transaction's scope

- One policy, `organization_boundary`, on `organizations`, `users`, `user_sessions`, `security_events`, `audit_logs`, `api_keys` and `invitations`. A row is visible when the transaction names everything (`sentinelcore.everything = 'on'`) or the row's organization (`sentinelcore.organization_id`). A session row is visible when its account is. Without a `WITH CHECK` clause the same condition applies to written rows, so an organization cannot add or move rows into another one or onto the platform.
- `restrict_rows(db, scope)` (`app/core/row_security.py`) stores the scope on the SQLAlchemy session, and a listener on `after_begin` writes both settings with `set_config(..., true)` at the start of every transaction. They last until the end of the transaction, which keeps them out of pooled connections. A request commits more than once, so each new transaction writes them again.
- Fail closed: a session given no scope names nothing and sees no rows. `get_db` starts there. `get_current_session` looks the account and session up with everything visible (`SYSTEM`), then narrows to `scope_of(user)`: one organization for members, everything for the owner. The owner's `organization_id` filter narrows the listing only, not what the database shows, since the owner may act in any organization. Sign-in, invitation previews and acceptance use `get_system_db`. An ingestion request finds its key with everything visible, then sees the key's organization only. The session cleanup and the command line ask for everything themselves.

### 329. Invitations within one organization

- An admin's check that an invited email has no account now sees only their own organization's accounts, so the `409` no longer tells them that an address has an account at another organization. That invitation fails when it is accepted, with the answer an invalid invitation gets. The owner still gets `409`.
- The partial unique index on open invitations is now per organization (`organization_id, email`). Before, an admin's invitation revoked another organization's open invitation for the same email: a write across the boundary, which the policy now refuses. Each organization keeps its own, and the first one accepted takes the email. The downgrade revokes all but the newest open invitation of each email before restoring the platform-wide index.

### 330. Tests on the migrated schema

- `tests/conftest.py` builds the test schema once per run with the migrations, signed in as the owner, and empties the tables before each test, so the tests see the policies and privileges production has. The application's sessions sign in as the owner and take `sentinelcore_app` at once (`options=-c role=...`), so the tests need no second password; as with `SET ROLE`, the policies and privileges of that role apply.
- A request served by the test client starts with no scope, as with a fresh session in production (`serve_requests_from`); test code that seeds or inspects sees everything (`system_session`), and code that moves events in time does it as the owner (`rewriting_history`).
- Older tests changed where the database now disagrees with them: events seeded without an organization now carry their account's, two concurrency tests on invitations use sessions that see everything, and the open-invitation index test names the organization.

### 331. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 544 passed
- Gitleaks on `backend` and `docs` -> no leaks found
- migration on a temporary database: upgrade, `alembic check` (no changes), downgrade with two organizations holding open invitations for one email (the older revoked, policies and privileges gone), upgrade again; the database was dropped after

`tests/test_row_level_security.py` (18 tests, 44 cases) covers, directly against the database: a session naming no one sees no row of any of the seven tables; an organization sees only its own rows in each, and everything shows every row; the scope survives commits; an organization can neither insert rows of another organization or of the platform, nor change another's rows, nor move its own into another; the API's role cannot update or delete security events or audit records, is no superuser, has no `BYPASSRLS` and cannot read `alembic_version`. Through the API: with the application's listing filter removed on purpose, a member still sees only their organization in each listing; with the single-record check removed, another organization's account still answers `404`; the database is told the member's organization, the owner's everything (also when filtering), sign-in everything, and ingestion the key's organization. Also: an admin inviting an email of another organization's account learns nothing and the acceptance fails; an invitation leaves another organization's open invitation alone; readiness fails on a role that bypasses row security; the command grants a throwaway role its sign-in without printing the password, and refuses a superuser.

Reverse check: each of the following changes makes at least one test fail: the scope not written again after a commit, a new scope not applied to the open transaction, no scope showing everything, a signed-in request keeping the system scope, the session lookup without it, `get_system_db` without it, ingestion keeping it after the key is found, invitation acceptance on a plain session, the session cleanup and `create-owner` without it, readiness and the command accepting a role that bypasses row security, every policy showing every row, each of the seven tables without its boundary, security events or the audit log writable by the API, and open invitations unique across the platform (23 of 23).

End-to-end check: on a temporary database, the API ran as `sentinelcore_app` after `grant-api-login`: readiness answered `ok`; the owner created an organization, invited and listed events from every organization; a Globex admin who joined by invitation saw only Globex's events and themselves among users, got `404` for the owner's account, invited an email that has an account elsewhere (`201`), and signed out. `make demo` ran with the two roles: 38 people, 18 alerts moved to their event's time as the owner, readiness `ok`.

## Organizations in the interface: API support

### 332. Purpose of the stage

The fourth of the five stages is the interface, which needed two things the API did not give yet: a member's organization by name, and each organization's state for the platform owner's overview.

### 333. The signed-in account's organization

`GET /users/me` now answers with `CurrentUserRead` (`app/schemas/user.py`): the account's usual fields plus `organization`, its id, name and slug (`OrganizationBrief`, `app/schemas/organization.py`), or `null` for the platform owner. Only this endpoint carries it, so the account lists do not look up an organization per row. The request's session is already limited to the reader's organization, so the lookup can only find their own; members still cannot list organizations.

### 334. Organizations by level in the summary

- `GET /security/summary` gains `organizations` (`OrganizationLevel` in `app/schemas/security_event.py`), filled only for a scope of everything: the owner without `organization_id`. Members and the owner looking at one organization get `null`.
- One row per organization, suspended ones included and marked, and one for the platform's own records (`id`, `name` and `slug` null), each with its level and counts over the last 24 hours. Two grouped queries: the events since the start of the window by organization, with a count per severity and of detection alerts, then the organizations.
- The level follows one rule for the band and the table (`_level_of` in `app/services/security_event_service.py`): an incident outweighs a detection alert; with neither, calm. Rows are ordered by level, then incidents, then warnings, then name, with the platform after the organizations at the same counts.
- Like the rest of the summary it holds counts, not records, so it is not audited.

### 335. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 548 passed
- Gitleaks on `backend` and `docs` -> no leaks found

The new tests in `tests/test_tenant_isolation.py` cover: the owner's ranking of Globex (an incident), Acme (detections only), the platform (a failed sign-in on an unknown email, which is no detection) and a suspended Initech, with each organization's row matching its own summary; the field left out for an admin, an analyst and the owner filtering by one organization; and `/users/me` naming Acme for its admin and nothing for the owner.

Reverse check: each of the following changes makes at least one test fail: the list given to every reader, detections not raising the level, rows not ranked, the platform's row left out, suspension not shown, and `/users/me` without the organization (6 of 6).

## Demo with three organizations

### 336. Purpose of the stage

The last of the five stages: `make demo` shows the platform as it is meant to run, with several organizations kept apart, instead of one.

### 337. Three organizations

- **Acme** is the demo as before: 36 people, an admin, an analyst, the attacks spread across ninety days, today's live attacks and the operators' response. Its addresses moved from `sim.example.com` to `acme.example`, and the spray's guessed addresses now take the organization's domain (`spray_targets` in `simulator/attacks.py`). For a seed, its history is the same as before: the refactoring below was checked to give the same sign-ins for several seeds.
- **Globex** (12 people) and **Initech** (6) are quiet: their people keep to the plain routine only, with nobody back from a long leave, travelling, on a new device or changing a password. `build_quiet_organization` (`simulator/population.py`) builds them from the same day of routine as Acme's people (`usual_day`, taken out of `build_organization`). Each has its admin, whose role raises the only alert of the organization (T1098), and its own VPN key.
- Each organization has its own email domain, reserved for examples (RFC 2606), its own office address and its own range of home networks. Usernames are unique across the platform, so the quiet organizations' people are drawn among names no one else has taken. They are drawn after Acme's attacks are planned, so Acme's history does not depend on them.
- Today, besides Acme's events, three sign-ins fail at this application's own login on emails no account has: they belong to the platform, and are too few for a password spray. Last, the owner suspends Initech through the API: its members are signed out and its key refused from then on. Nothing is backdated: the suspension happens at the time of the run.
- The owner's overview ranks Acme (an active incident), Globex and Initech (a warning each, from the admin joining) and the platform (calm).

### 338. Accounts for a presentation

`python -m simulator.demo --accounts-dir DIR` writes each admin's password to `DIR/<organization>-admin.txt`, created with mode 600 and set to it if the file was there already (`write_accounts`); `make demo` passes `.demo/`, beside the owner's file. The passwords are never printed, and `Account` keeps them out of its `repr`. Signing in as Globex's admin shows Globex alone; Initech's admin is refused as a deactivated account is.

### 339. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` and `simulator` -> 0 errors
- pytest -> 551 passed
- Gitleaks on `backend`, `docs` and `scripts` -> no leaks found

The new tests cover: the whole demo in-process with three organizations, Initech suspended and the others not, each organization's people on its own domain, Globex and Initech raising only their admin's alert, the platform's failures on unknown emails with no alert, everything Acme's key reported on Acme's domain, each quiet organization's routine reported through its key, Globex's admin seeing only Globex and Initech's admin refused; a quiet organization's people, homes, office and domain, none of another organization's usernames, and never as many failures in a day as a spray needs; and the account files written for the user alone, also over an older file.

Reverse check: each of the following changes makes at least one test fail: other organizations' usernames allowed, the domain ignored, home networks not offset, the office address ignored, the spray guessing on the old domain, a password change day in a quiet organization, Initech not suspended, no platform failures, the quiet organizations without their own key, an admin's file not written (Acme's or another's), and an older file keeping its mode (12 of 12).

End-to-end check: `make demo` on this machine built the three organizations (58 people, 4,812 sign-ins, 35 attacks in the history and 3 today, 18 alerts placed at their event's time) and served the app; the four account files had mode 600. Through the running API, the owner's summary ranked Acme (incident), Globex and Initech (warning, Initech suspended) and the platform (calm); Globex's admin signed in and saw Globex's events only, named "Globex"; Initech's admin got `403 Inactive user`; Acme's admin signed in.


## Security headers

### 340. Purpose of the stage

The first of the five residual risks in the threat model (T-01, T-03). No response carried a Content Security Policy or anything against framing. A script injected into a page would have run, and another site could show the console in a frame and trick an operator into clicking an action (clickjacking). The choices below were decided in a grilling session, each with the recommended answer.

### 341. Headers on every response

`SecurityHeadersMiddleware` (`app/api/security_headers.py`) is a plain ASGI middleware. It is registered last in `app/main.py`, so it wraps the request middleware and every response the application produces. JSON answers get:

- `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`: a browser that opens an API answer as a page runs, loads and frames nothing;
- `X-Content-Type-Options: nosniff`, so an answer is never read as HTML because of what it contains;
- `X-Frame-Options: DENY`, which does the job of `frame-ancestors` in browsers that predate it;
- `Referrer-Policy: no-referrer`;
- `Cache-Control: no-store`, which keeps security data out of the browser's and proxies' caches;
- a `Permissions-Policy` that turns off the camera, microphone, location and payments;
- `Cross-Origin-Opener-Policy: same-origin`.

The headers replace any a route sets itself. No route sets its own today.

### 342. Unhandled errors

Starlette answers an unhandled error in `ServerErrorMiddleware`, which sits outside every middleware the application adds, so its `500` would leave without the headers. `internal_error_handler` answers instead, with the same body (`Internal Server Error`) plus the headers. The error still reaches the server, which logs it.

### 343. The documentation pages

`/docs`, `/docs/oauth2-redirect` and `/redoc` are pages. Swagger UI and ReDoc load from `cdn.jsdelivr.net`, and Swagger UI starts with an inline script.

- **Scripts from the CDN.** Their policy allows the two packages only (`swagger-ui-dist@5`, `redoc@2`), not the whole CDN, which would let an injected tag load any package published on npm.
- **The inline script.** Swagger UI's inline script is allowed by its SHA-256 hash rather than by `'unsafe-inline'`. The middleware holds these pages until their body is complete, hashes each inline script and names it in the policy. The policy follows FastAPI's page as it is, and no other inline script runs.
- **Styles, fonts and images.** Styles stay inline, since both tools style their elements as they draw them. ReDoc's fonts come from Google Fonts, and the images are FastAPI's favicon and ReDoc's logo.
- **Framing** is refused on these pages too.

The code from the CDN is a supply chain risk that the policy narrows but does not remove. The threat model records it as T-58.

### 344. HSTS

`HSTS_MAX_AGE` (seconds, default `0`) adds `Strict-Transport-Security: max-age=<n>`, after which browsers refuse plain HTTP to the host. It stays off by default: browsers remember it, so a host still on plain HTTP would become unreachable to them. `includeSubDomains` is not sent, since the application does not own its domain's other hosts.

### 345. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 564 passed
- Gitleaks on `backend` and `docs` -> no leaks found

The new tests cover:
- the API's headers on a `200`, `401`, `404`, `405` and `422`, and on an unhandled error's `500`;
- Swagger UI's pages allowing each of their inline scripts by hash, never `'unsafe-inline'`, and the package rather than the whole CDN;
- ReDoc's package, with no inline script;
- neither documentation page allowed in a frame;
- HSTS sent only once configured.

Reverse check: each of the following changes makes at least one test fail (12 of 12):
- no middleware, or no error handler;
- the API's policy without `frame-ancestors`, no `nosniff`, or no `Cache-Control`;
- the documentation pages without their hashes, with `'unsafe-inline'` scripts, allowing the whole CDN, given the API's policy, or allowed in a frame;
- HSTS always sent, or never sent.

End-to-end check: a backend on a temporary database answered through `vite preview` with the API's headers. In headless Firefox, Swagger UI and ReDoc drew the API's schema with no policy violation, and a page on another origin that framed `/docs` got Firefox's refusal.

## API documentation setting

### 346. Purpose of the stage

T-58 in the threat model: Swagger UI and ReDoc load their code from a public CDN, and cookies do not separate ports, so wherever the documentation shares the console's host, a compromised package could act with the operator's session. The schema at `/openapi.json` also maps every route, administration included. Neither is needed outside development, so both are off unless a setting turns them on.

### 347. The setting

`API_DOCS_ENABLED` (default `false`) turns on `/docs`, `/docs/oauth2-redirect`, `/redoc` and `/openapi.json` together. `.env.example` sets it to `true`, with a comment on the risk.

- **Off,** FastAPI is built with `docs_url`, `redoc_url` and `openapi_url` set to `None`, so the routes are not registered and their paths answer `404` like any unknown path. A `403` or a "documentation disabled" message would tell a caller how the server is configured.
- **The headers follow.** `SecurityHeadersMiddleware` takes `documentation`: off, the documentation's paths are unknown ones and get the API's policy, so their `404` matches any other, header by header.
- **On,** the pages keep the policy of stage 343. In development they are opened at `http://127.0.0.1:8000/docs`: a host other than the console's `localhost`, to which the console's cookies are never sent.

No line is logged at startup: `APP_ENV` is not read, so the API cannot tell production from development, and the setting is visible in the environment.

### 348. An application factory

`create_app(settings)` in `app/main.py` builds the application, its lifespan, middleware and routers from the settings it is given. `app = create_app(settings)` stays, so `uvicorn app.main:app` is unchanged.

The shared `app` is built once, from the local `.env`, which turns the documentation on in development and is absent in CI. Tests that need the documentation on or off build their own application with `build_app(**changes)` (`tests/conftest.py`), and the two tests that read the schema call `app.openapi()`, which builds it whether or not it is served. The suite passes the same way with the setting on or off in the environment.

### 349. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 577 passed, and the same with `API_DOCS_ENABLED=true` in the environment
- Gitleaks on `backend` and `docs` -> no leaks found

The new tests cover:
- the setting off by default;
- off, each documentation URL unset and each path answering `404`, with the same body and headers as an unknown path;
- on, each path served.

Reverse check: each of the following changes makes at least one test fail (8 of 8):
- the setting on by default, or read inverted;
- Swagger UI, ReDoc or the schema served regardless of the setting;
- the headers middleware not told the documentation is on, told it is always on, or ignoring it.

Serving Swagger UI or ReDoc regardless of the setting first went unnoticed: FastAPI registers those pages only along with the schema, so the behaviour did not change. A test now checks that each URL is unset in its own right.

Server check: uvicorn with the setting off answered `404` with the API's policy on all four paths; with it on, `200` with the documentation's policy on the pages.

## Ingestion rate limit

### 350. Purpose of the stage

Residual risk 2 of the threat model is the misuse of a valid ingestion key. Its first half, T-38: nothing limited how much one key could send. Detection runs on every event, so a stolen key sending full batches could keep the API busy and fill the event table. Each key now has a rate limit; an alert when a key's volume departs from its usual level (T-34) is the next stage.

### 351. A token bucket per key

- **The settings.** `INGEST_BURST_EVENTS` (default 5,000, at least 500, the largest batch) and `INGEST_EVENTS_PER_MINUTE` (default 1,000, at least 1). A key may send the burst at once, then the rate: `make demo` loads about 3,000 events on one key and the evaluation about 1,270 on a fresh one, both in one burst. The limit counts events, not requests, and cannot be turned off.
- **The state.** Two columns of `api_keys` (migration `bd90cd9c562a`): `rate_tokens`, the events the key may still send, and `rate_refilled_at`, when they were counted. Both are empty until the key's first batch, which finds the bucket full, so existing keys need no backfill.
- **Taking tokens.** `take_tokens` in `app/services/ingestion_service.py` reads the key's row under `SELECT ... FOR UPDATE`, so requests with the same key take their tokens one after another and never spend the same ones. It refills the bucket for the time since `rate_refilled_at`, by the database clock, up to the burst; takes the batch's tokens if they are there; otherwise takes none and returns the whole seconds until the batch fits. A request that waited for the lock may have started before the one that held it, so the refill time never moves backwards.
- **The refusal.** The route takes the tokens once the key is checked and the batch is valid: a wrong key still gets `401`, and an invalid batch (`422`) takes nothing. A batch that does not fit gets `429 Too Many Requests` with `Retry-After` and the same message every time, and nothing of it is stored.
- **What a refusal leaves.** `refuse_events` updates the key's last use, counts the events in `sentinelcore_ingest_refused_events_total` by source and logs `Ingestion rate limit reached` with the key's prefix. It records no security event: one per refusal would let a flood fill the table the limit protects.

### 352. What it leaves

- A flood of invalid keys from one address costs a lookup by prefix and a hash each; it is left to the per-address limit of residual risk 5 and to the ingress of phase B.
- Every key has the same limit; a limit per key, chosen by the owner, is not planned yet.
- A stolen key can still send false events within its limit (T-34); the volume alert is the next stage.

### 353. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 591 passed
- migration on a temporary database: upgrade, `alembic check` (no changes), downgrade, upgrade again
- Gitleaks on `backend` and `docs` -> no leaks found

The new tests (`tests/test_ingestion.py`) cover:
- a new key's burst, then a refusal;
- a batch over the limit refused whole, with nothing stored and no tokens taken;
- `Retry-After` from an empty and from a partly refilled bucket;
- the refill over time and its cap at the burst;
- a bucket per key;
- invalid batches taking nothing, and a wrong key still answered `401`;
- the key's last use on a refusal;
- the metric and the log line, without the key's secret;
- two requests holding the same key, one after the other;
- the refill time never moving backwards;
- the settings' minimums and defaults.

Reverse check: each of the following changes makes at least one test fail (15 of 15):
- the row lock removed;
- the bucket not capped at the burst, not refilled, or empty for a new key;
- a refusal taking tokens, or a wait that ignores the tokens left;
- the refill time allowed to move backwards;
- a refusal not updating the last use, not counted or not logged;
- the limit not enforced, or no `Retry-After`;
- a burst below the largest batch allowed, a rate of 0 allowed, or a lower default burst.

The refill time moving backwards first went unnoticed; a test now sets the last refill after the request's clock.

Server check: uvicorn on a temporary database with the default limit. A fresh key sent eleven batches of 500: ten were accepted, the eleventh got `429` with `Retry-After: 24`, since the bucket had refilled while the first ten were stored. A wrong secret still got `401`. The metric counted 500 refused events, and the log line named the key's prefix only. The attack simulator then ran as usual: 25 of 25 attacks detected, 3 false positives, 1,045 routine sign-ins in 2.2 s.

## API key volume alert

### 354. Purpose of the stage

The second half of residual risk 2, T-34: a stolen key could send events within its rate limit and nobody would notice that the key behaved differently. A key that sends far more than it usually does within one hour now raises an alert, `api_key_volume_spike` (T1499, Endpoint Denial of Service). With the rate limit of the previous stage, residual risk 2 is done.

### 355. Counting arrivals, then comparing

- **The counts.** A new table, `api_key_usage` (migration `8975371eccc3`), holds one row per key and UTC clock hour: `received` (every event of a valid batch, refused or not), `refused`, the key's `organization_id` and `alerted_at`. Its primary key is the key and the hour. The API's role may select, insert, update and delete its rows, and the `organization_boundary` policy keeps them to their organization like every other table.
- **Counted at arrival.** `record_arrival` in `app/services/api_key_usage_service.py` adds each batch to the current hour with `INSERT ... ON CONFLICT DO UPDATE`, by the database clock (`date_trunc('hour', now(), 'UTC')`), in the same transaction that stores or refuses the batch. The times the events claim are not used: a sender chooses them, and a flood stamped last week still arrives now. A wrong key (`401`) or an invalid batch (`422`) is never counted.
- **The usual level.** `usual_busiest_hour` in `app/services/detection_service.py` takes the busiest hour of each UTC day on which the key sent anything, over the `DETECTION_VOLUME_LOOKBACK_DAYS` (14) days before today, and returns their median. With fewer than `DETECTION_VOLUME_MIN_DAYS` (7) such days, the key is still learning and is not judged.
- **The rule.** `detect_volume_spike` runs after every batch, accepted or refused, with the hour it was counted in. The hour alerts when it holds at least `DETECTION_VOLUME_FACTOR` (3) times the usual level and at least `DETECTION_VOLUME_MIN_EVENTS` (100) events. It then claims the hour with an `UPDATE ... WHERE alerted_at IS NULL`: a batch that waited for the row finds it claimed, so an hour raises one alert at most. The alert is a `warn` from the `detection` source, in the key's organization, with the sending address, and a message naming the key's prefix and name, the hour's count and the usual level; the ingestion answer does not mention it. A failing rule is logged and never fails the batch.
- **Keeping the counts.** `API_KEY_USAGE_RETENTION_DAYS` (30, at least the lookback) whole UTC days are kept. `delete_old_usage` runs in the periodic cleanup next to the stale sessions, and its count is logged.
- **The settings.** The five values are validated together: the minimum number of days cannot exceed the lookback, nor the lookback the retention, and the factor must be above 1.

### 356. What it leaves

- Fake events at the key's usual volume are not caught (T-34 stays partly mitigated), and events record the key's source, not the key.
- A key that falls silent raises nothing (T-59, accepted).
- The alert's message gives the count when the hour crossed the threshold; later batches of that hour raise no new alert, and the full count stays in `api_key_usage`.
- The demo and the simulator cannot show the rule: a baseline counted at arrival cannot be backfilled, so their keys stay in learning. The evaluation report says so.

### 357. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 616 passed
- migration on a temporary database: upgrade, `alembic check` (no changes), downgrade (table and alert type gone), upgrade again; row-level security, the policy and the four privileges checked in the catalog
- Gitleaks on `backend`, `frontend`, `docs` and `README.md` -> no leaks found

The new tests (`tests/test_api_key_volume.py`, and `api_key_usage` added to the row-level security tests) cover:
- each batch counted in its key's current UTC hour, at arrival, refused ones included, and nothing for a wrong key or an invalid batch;
- a key counted apart from another;
- the alert's fields, the factor, the minimum events, the learning period, the lookback, today left out of the usual level, the median and the busiest hour;
- one alert per hour, and a new one in the next hour;
- a flood refused by the rate limit still alerting;
- a failing rule not failing the batch, and the alert not returned to the sender;
- the retention by whole days and the periodic cleanup;
- the settings' validation and defaults.

Reverse check: each of the following changes makes at least one test fail (21 of 21):
- refused events not counted, or counts replaced instead of added;
- accepted or refused batches not judged;
- today in the usual level, or no lookback bound;
- a mean instead of the median, or a day's total instead of its busiest hour;
- no learning period, no minimum of events, no factor, or no once-per-hour claim;
- the alert without the sending address or outside the key's organization;
- a rule failure not contained;
- the retention off by a day, or the cleanup skipping the counts;
- either settings check removed;
- the table without row-level security, or the API without the right to delete old counts.

Server check: uvicorn on a temporary database seeded by the attack simulator (25 of 25 attacks detected, 3 false positives, no volume alert: its key is new). Two new keys got seven earlier days of 30 events an hour, written into the table. On the first, 99 events raised nothing, the 100th raised the alert, and 50 more in the same hour raised no second one. A third key, with no history, sent 500 events and raised nothing. The second key sent eleven batches of 500: ten were accepted, the eleventh refused with `429`, and one alert was raised; its hour counted 5,500 received and 500 refused. A wrong secret still got `401`. No alert message held a key's secret.

## Sign-in limit per address

### 358. Purpose of the stage

Residual risk 5 of the threat model: the lockout counts failures per email, so one address could try a common password on every account (T-10, a spray), or lock a victim out again each time the lock ended, with five requests every fifteen minutes (T-12). Failed sign-ins are now limited per address too, whatever email they try.

### 359. A token bucket per address

- **The buckets.** A new table, `sign_in_address_limits` (migration `02ba8f21ff4e`), holds one row per address: `address`, `tokens` and `refilled_at`. An address belongs to no organization, so the table has no `organization_id`; row-level security is on, with a policy that lets only the scope that sees every row reach it. Sign-in and the periodic cleanup are the only callers, and both use that scope. The API's role may select, insert, update and delete rows.
- **The address.** `address_key` in `app/services/sign_in_limit_service.py` keeps an IPv4 address as it is and an IPv6 address as its /64 network, which one customer usually holds whole; an IPv4 client of an IPv6 socket counts as IPv4. A request whose address is not known counts as `unknown`, one bucket for all of them, so an unknown address is no way around the limit.
- **Taking a token.** `_log_in` in `app/api/routes/auth.py` calls `take_attempt` first, before the email's lockout and the password. It inserts the row if missing, locks it (`SELECT ... FOR UPDATE`), refills it by the time since `refilled_at` on the database clock, up to `LOGIN_ADDRESS_BURST` (20), at `LOGIN_ADDRESS_FAILURES_PER_HOUR` (6), and takes one token. It commits at once, so the row is not held while the password is checked. As in the ingestion bucket, a request that waited for the lock never moves `refilled_at` back.
- **Giving it back.** Only a successful sign-in returns its token (`give_back`). A wrong password, an unknown email, an inactive account, a suspended organization, an account locked by an operator and an email already locked all keep it: the last one matters, since each attempt on a locked email writes a `login_blocked` event.
- **Refusing.** An address with no token gets `429` with the lockout's own detail and a `Retry-After` until the next token, before anything else is checked: even the right password is refused. Nothing tells the address's limit from the email's. The refusal writes no event, only the counter `sentinelcore_login_refused_total` and a log line, so one address cannot fill the event table.
- **Recording.** The failure that takes the last token still gets its own answer (`401`, `403` or the lockout's `429`), and records one `login_address_limited` security event (`warn`, source `backend`, MITRE T1110, Brute Force) and an audit record of the same type. Both belong to the platform, with the sending address and a message naming the bucket; only the owner sees them. A sign-in event of this kind is a control of the application, not a detection rule, so it runs no rule.
- **Cleaning up.** A bucket untouched for `burst / rate` hours (3 h 20 min by default) is full again and means the same as no row; `delete_full_buckets` deletes such rows in the periodic cleanup, which logs how many.
- **The settings.** The API refuses to start unless `LOGIN_ADDRESS_BURST` exceeds `DETECTION_SPRAY_MIN_ACCOUNTS`, so a spray from one address raises its alert before the address is limited, and is at least `LOGIN_MAX_FAILED_ATTEMPTS`, so the email's lockout still works.
- **The simulator and the demo.** Both play every attacker from one address: five brute-force attacks of eight wrong passwords each would pass the limit and stop reaching the lockout they measure. Their servers run with `LOGIN_ADDRESS_BURST=1000` (`scripts/demo.sh`, the README's simulator section, the tests' fixtures), and the evaluation report says the limit is not measured there.

### 360. What it leaves

- A spray or a lockout spread over many addresses passes the limit (T-10 stays medium; T-12 is low, not closed).
- One address can still keep a victim locked about 15 minutes in every 50: any refill at all lets it save up five failures.
- Clients behind one address share its bucket: a company's NAT, or every client behind a proxy that runs without `--proxy-headers` (T-60, accepted). There is no manual unlock.
- Floods of wrong ingestion keys are not limited per address; they are left to phase B's ingress (T-38).

### 361. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations`, `simulator` -> 0 errors (two settings tests now type their keyword dictionaries, which pyright 1.1.414 flagged)
- pytest -> 641 passed
- migration on a temporary database: upgrade, `alembic check` (no changes), downgrade with rows of the new type in both tables (rows deleted, table and type value gone), upgrade again; row-level security, the policy (the scope that sees every row only) and the four privileges checked in the catalog
- Gitleaks on `backend`, `frontend`, `docs`, `scripts` and `README.md` -> no leaks found

The new tests (`tests/test_sign_in_address_limit.py`, 25) cover:
- the bucket's key: an IPv4 address alone, an IPv6 address with its /64, an IPv4 client of an IPv6 socket, an unknown address;
- an address refused after its burst, with the lockout's answer and a `Retry-After` up to ten minutes;
- a refused attempt not checked (even the right password), writing no event, counted in the metric;
- one event and one audit record, the platform's, by the failure that spends the last token;
- a successful sign-in spending nothing, and attempts on a locked email spending tokens;
- each address apart, an IPv6 network together, unknown addresses together, and the limit on all three sign-in paths;
- the spray alert before the limit;
- the refill, the cap, the clock that never runs back, and two attempts that cannot spend one token (a second session waits for the row);
- the cleanup of full buckets only, also in the periodic task;
- row-level security on the table;
- the settings' validation and defaults.

Reverse check: each of the following changes makes at least one test fail (24 of 24):
- no refusal, or a refusal that writes an event or answers differently;
- a successful sign-in keeping its token, or a locked email's refusal giving it back;
- no record when the last token is spent, the record in an organization, or without its audit;
- an unknown address skipping the limit, IPv6 counted by address, an IPv4-mapped address counted as IPv6;
- no row lock, no refill, no cap, the clock moved back, the last token never noticed, a wrong `Retry-After`, no metric;
- the cleanup too early or skipped;
- either settings check removed;
- the table's policy open to every scope;
- the event without its MITRE technique.

Two of them first passed and the tests were strengthened: without the row lock, the concurrency test still saw a wait, on the update rather than the read, so it now lets the second attempt arrive while the first only holds the row and spends the token after; and the settings case for the spray check also broke the lockout check, so each case now breaks one.

Server check: uvicorn on a temporary database, first with `LOGIN_ADDRESS_BURST=1000` for the attack simulator (25 of 25 attacks detected, 3 false positives, as before), then with the defaults, on three processes over the same database: two on `127.0.0.1` and one on `::1`.
- From `::1`, 20 failed sign-ins got `401` (and two spray alerts), the 21st `429` with `Retry-After: 599`; the owner's right password was refused too, with no token; a forged `X-Forwarded-For` changed nothing. The three refusals wrote no event and raised the metric by 3. One `login_address_limited` event and one audit record were written, both the platform's, with the address `::1`; the bucket was `::/64`.
- The owner still signed in from `127.0.0.1`.
- From `127.0.0.1`, ten failures on one process and ten on the other spent one bucket: the 21st was refused on either process.
- The bucket of `127.0.0.1`, left at 960 tokens by the run with the raised limit, was read capped at the new burst.
- No server log held the owner's password.

## Sprays across organizations

### 362. Purpose of the stage

Residual risk 3 of the threat model (T-40): every detection rule counts within one organization, so an address that tries a few emails in each organization stays below every organization's spray threshold. One platform rule now counts across all of them.

### 363. One rule for the platform

- **What it counts.** `detect_cross_organization_spray` in `app/services/detection_service.py` runs on each `login_failed` event of this application's own sign-in (source `backend`). It counts the distinct emails that failed from the same address in the spray window, across every organization, and the places they belong to: each organization, plus the platform for emails no account has. Ten emails (`DETECTION_SPRAY_MIN_ACCOUNTS`) in 15 minutes (`DETECTION_SPRAY_WINDOW_MINUTES`) from at least two places raise an alert; no setting is new.
- **Own sign-ins only.** Ingested logs are left out. Their private addresses mean different machines in different organizations, a tenant could forge events to raise or hide an alert, and ingestion runs inside its key's organization under row-level security, where other organizations' rows cannot be read. This application's sign-in runs before the caller is known, in the scope that sees every row.
- **The address.** It counts as the limit on sign-ins counts it (`address_key`): an IPv4 address alone, an IPv6 address with its /64 network, an IPv4 client of an IPv6 socket as its IPv4 address. `counts_in` turns that into a PostgreSQL condition (`inet <<= cidr`). Since other systems' events may name anything as their address, only values that `pg_input_is_valid` accepts as `inet` are converted: the database may test the address before the other conditions.
- **The alert.** `cross_organization_spray_detected` (migration `a5eaa2f50fd1`), an incident with source `detection`, MITRE T1110.003 (Brute Force: Password Spraying), the exact address of the failure that raised it and its time in `occurred_at`. A new `platform` flag on `Rule` makes `run_detection` store it with no organization, so only the owner sees it. The message gives the address or /64 network, the number of emails, the number of organizations and of emails with no account, never an organization's name or an email.
- **Repeats.** As for the spray rule, only failures after the latest such alert for the same address count, so a continuing spray alerts again only after ten new emails, and a failure seen twice raises nothing.
- **Next to the organizations' rule.** A spray that stays in one organization is left to that organization's own rule. One that reaches an organization's threshold and also another place raises both alerts: the organization learns of its own spray, and only the owner learns that the address tried others too.

### 364. Measured by the simulator, shown in the demo

- **The simulator.** Five `cross-org-spray` attacks sign in for real, each from a loopback address of its own (`127.0.0.11` to `127.0.0.15`). Each tries 10 to 14 emails: three people of the simulated organization, four of a second one created in the run (`add_neighbour`, ten people, no routine) and guesses no account has, fewer than ten in each place. People take turns, so no email fails five times and turns into blocked attempts. A benign case, `shared_vpn`, has four people of both organizations mistype their password once behind one address, and must stay quiet.
- **Sending from other addresses.** `SentinelCore` takes a `from_address` factory. The command line makes it with `loopback_senders`, an httpx client bound to the chosen local address, which Linux allows anywhere in `127.0.0.0/8`; `localhost` is reached as `127.0.0.1`, since an IPv4 source cannot reach `::1`. Against any other server the factory is missing and the sprays across organizations are left out; the tests pass a `TestClient` with the address as its client.
- **The demo.** Today's work adds one spray across Acme, Globex and four guessed emails, from `127.0.0.11`, after the morning's other failures, which stay below the rule (two emails of Acme and three with no account, from `127.0.0.1`). The platform's view shows the incident; Globex sees nothing of it.
- **The report.** `docs/evaluation/report.md` was generated again: 30 of 30 attacks detected, 5 of 5 for the new rule at the tenth email, the same 3 false positives, and `shared_vpn` quiet. The Scope section says the sprays need a server on the same machine and that ingested sprays across organizations are not played.

### 365. What it leaves

- A spray split across organizations in ingested logs passes: T-40 is partly mitigated, rated low.
- A spray over many addresses passes this rule as it passes the organizations' (T-10).
- The overview's technique counts list the new type under T1110.003 for every scope, for the link to the events; an organization's count never includes the platform's alerts.

### 366. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` -> No issues identified
- pyright on `app`, `tests`, `migrations`, `simulator` -> 0 errors
- pytest -> 664 passed
- migration on a temporary database: upgrade, `alembic check` (no changes), downgrade with a row of the new type (deleted, the other rows kept, the type value gone), upgrade again
- Gitleaks on `backend`, `frontend`, `docs` and `README.md` -> no leaks found

The new tests (`tests/test_cross_organization_spray.py`, 17) cover:
- a spray across two organizations raising one platform incident with its message, and no organization's alert;
- a spray inside one organization, or on emails no account has, left to the organizations' rule;
- emails no account has counting as a place;
- an organization's own alert next to the platform's;
- each address apart, an IPv6 /64 together, an IPv4 client of an IPv6 socket together with its IPv4 address;
- the window, the repeats, the threshold from the settings;
- ingested failures, a value that is no address, and a failure without an address;
- the alert seen by the owner and not by an organization's admin.

`tests/test_simulator.py` checks the five new attacks caught at the tenth email, the shared VPN quiet with its four failures in two organizations, the run without other addresses (25 attacks, none of the new kind), and the loopback senders; `tests/test_demo.py` checks the demo's incident, the platform's only alert.

Reverse check: each of the following changes makes at least one test fail (16 of 16):
- ingested failures counted, one place enough, emails with no account no place;
- the exact address instead of its /64, an IPv4-mapped address not matched;
- no repeat rule, no window, a fixed threshold, the rule not registered;
- the alert stored in the event's organization;
- the `inet` check removed (first missed: the database filtered the other conditions first; a test of the address condition alone now catches it);
- the simulator's sprays from its own address, or inside one organization, the shared VPN not played (first missed: the case was listed but not played; the test now counts its failures), `localhost` not reached as `127.0.0.1`;
- the demo's spray from the owner's address.

Server check: uvicorn on `127.0.0.1:8100` over a temporary database, with `LOGIN_ADDRESS_BURST=1000`. `python -m simulator` detected 30 of 30 attacks with 3 false positives; the database held this application's failures from `127.0.0.1` (25), `127.0.0.11` to `127.0.0.15` (10, 10, 10, 13, 13) and `127.0.0.20` (4), so the server saw each attacker's own address.

## Sealed audit history

### 367. Purpose of the stage

Residual risk 4 of the threat model, the last of the five (T-45): the API may only add to the history, but the owner of the tables, a superuser, can change or delete any audit record without trace. The audit log is now sealed, so such a change shows when it is checked.

### 368. The seal

- **One chain per organization, one for the platform.** Every audit record carries its place in its chain (`chain_seq`, from 1) and a seal (`chain_hash`, 64 hex characters). A unique constraint on `organization_id` and `chain_seq`, with `NULLS NOT DISTINCT` so the platform's chain is unique too, keeps one record per place (migration `40600bbb2d90`).
- **What the seal is.** `seal` in `app/core/audit_seal.py`: an HMAC-SHA256, keyed with the new required setting `AUDIT_CHAIN_KEY`, over canonical JSON (sorted keys, no spaces, UTF-8) of the place, the previous record's seal (64 zeros for the first), the type as the database stores it, the actor, the target, the organization, the email, the address, the message and the time in UTC with microseconds. The id is left out: the database assigns it on insert, and the API's role may not update the row afterwards. The key is at least 32 bytes and may not equal `SECRET_KEY`.
- **Sealed on flush.** A `before_flush` listener in `app/models/audit_log.py` groups the new records by chain, takes each chain's transaction-scoped advisory lock (`pg_advisory_xact_lock`, in one order so two writers cannot deadlock), reads the chain's head, sets the time from the database clock when the record has none, and seals the records in order. A concurrent writer of the same chain waits for the commit and continues from the new head; a request inside one organization sees, under row-level security, exactly the chain it writes. None of the nine places that write audit records changed.
- **The existing history.** The migration adds the columns, seals the records already there in the order they were written, then makes the columns required; the downgrade removes them and recreates the security event type without the new alert.

### 369. The check

- **`verify_chains`** (`app/services/audit_chain_service.py`) reads every chain, the platform's first, and reports for each its length, its head and the first place that does not verify: `changed` when the seal does not match, `missing` when a place is skipped.
- **The periodic check.** `check_audit_chains` runs in the cleanup task, after its deletions; a failure is logged as `Audit chain check failed` and leaves them done. It remembers each chain's length in the process, so a chain shorter than at the last run is `truncated`. Each chain's length and head go to the log (`Audit chain checked`, an error when broken) and to the gauges `sentinelcore_audit_chain_records{chain}` and `sentinelcore_audit_chain_intact{chain}`, both outside the database.
- **The alert.** A break raises `audit_chain_broken`: an incident with source `detection`, MITRE T1070 (Indicator Removal), on the platform. The message names the chain and the place, for example "Audit history of Acme (organization 2) broken at record 17: changed", never the record's contents. An advisory lock and a lookup of the same message keep it to one alert per break, whichever process finds it.
- **The command.** `python -m app.cli verify-audit-chain` prints one line per chain with its length and head, and exits with 1 when one is broken. It only reads and raises no alert.
- **The demo and the report.** `make demo` checks the seal after seeding. The evaluation report's Scope says the simulator, a client of the public API, cannot break a chain, so the alert is not measured there.

### 370. What it leaves

- Security events are not sealed.
- Whoever holds both `AUDIT_CHAIN_KEY` and the database can seal a new history.
- The newest records deleted while no process remembers the chain's length show only against the logged lengths or Prometheus's history; there is no Prometheus alerting rule yet.
- The check runs at the cleanup's interval and is off with it (`SESSION_CLEANUP_INTERVAL_MINUTES=0`), when `cleanup-sessions` from cron runs it instead.
- There is no key rotation: a new key makes the sealed history fail its check.
- `AUDIT_CHAIN_KEY` is required, so an existing `.env` needs it before the API starts or the migration runs.

### 371. Local validation

- ruff check, ruff format --check -> passed
- bandit on `app` and `simulator` -> No issues identified
- pyright on `app`, `tests`, `migrations` -> 0 errors
- pytest -> 700 passed, with every audit chain checked after every test that used the database
- migration on a temporary database holding 3,000 unsealed records in three chains: upgrade (sealed in under a second), `alembic check` (no changes), `verify-audit-chain` intact; with another key, every chain broken at record 1; downgrade with a row of the new type (columns, type value and row gone), upgrade again, intact; a message changed with `psql` found at its exact place
- Gitleaks on `backend`, `frontend`, `docs`, `scripts` and `README.md` -> no leaks found

The new tests (`tests/test_audit_chain.py`, 36) cover:
- one chain per organization and one for the platform, each seal recomputed; records added together; an account's creation, written outside `create_audit_log`, sealed too;
- the database clock of the transaction in the seal; an organization sealing its chain under row-level security; four concurrent writers with 60 records and no shared place;
- each sealed field changed, a record moved to another organization, a deleted record, a deleted first record, a record forged with another key or none;
- the periodic check: no alert and the heads in the log and gauges when intact; one platform incident (T1070) for two checks of one break, its message free of the record's contents; a new alert for a new break; a truncated chain and a chain deleted whole; two processes raising one alert; the cleanup task running the check, and its deletions kept when the check fails;
- the command's output and exit codes, without an alert;
- the key required, at least 32 bytes and not `SECRET_KEY`;
- the migration sealing records written before it, in the order they were written.

Reverse check: each of the following changes makes at least one test fail (21 of 21):
- the message, the previous seal or the time left out of the seal; a plain SHA-256 instead of the HMAC;
- no advisory lock; one chain for every organization; the application's clock for the time;
- skipped places or wrong seals not reported; no memory of the lengths;
- no lookup or no lock before the alert; the alert in the chain's organization, a warning, or without its technique; the gauge never at 0;
- the cleanup without the check; the command exiting with 0 on a break;
- a short key, or `SECRET_KEY`, accepted; the migration sealing in reverse order.

The deadlock-free lock order has no test of its own.

Server check: uvicorn on `127.0.0.1:8100` over a temporary database, with the cleanup every minute. `python -m simulator` detected 30 of 30 attacks with 3 false positives, and the 560 audit records it caused in three chains verified. A message changed with `psql` in the simulated organization's chain was reported at the next run (`changed` at record 3, an error log line, the gauge at 0) and raised one platform incident over two runs. The platform chain's two newest records deleted were reported at the next run as `truncated` at record 78, with a second alert and the records gauge at 77.

## Container images (phase B, B1)

### 372. Purpose of the stage

Phase B runs SentinelCore on a local Kubernetes cluster. Its first step builds the two images the cluster will run, hardened, and the server that gives the console its security headers outside Vite.

### 373. The backend image

- **One image** (`backend/Dockerfile`) for the API, its migrations and its command line: `app/`, `migrations/` and `alembic.ini` on `python:3.12-slim`, pinned by digest. The tests, the simulator and any `.env` stay out (`backend/.dockerignore`).
- **Pinned dependencies.** `backend/requirements.lock` lists every runtime package for Python 3.12 on Linux with its hashes, written by `make lock` (`uv pip compile --generate-hashes`; uv joins the dev dependencies for that). The build installs it with `pip install --require-hashes` into a virtual environment; the application's code is copied next to it rather than installed, which would have fetched setuptools without a hash.
- **Non-root, read-only.** The final stage runs as UID 10001 with bytecode compiled at build time, so the root filesystem can be read-only and only `/tmp` is written. `uvicorn` starts with `--proxy-headers` and `--no-server-header`; `FORWARDED_ALLOW_IPS` (default `127.0.0.1`) names the proxies it believes.
- **CI on the same pins.** The backend workflow installs `requirements.lock` before the tests, and a new step fails when the lockfile no longer matches `pyproject.toml`. uv keeps the pins already in the file, so a new release upstream does not fail it.

### 374. `make verify`

`scripts/verify.sh` runs every check due before a commit and prints one line for each, with the full logs in `.verify/` (git-ignored): Ruff, the format check, Bandit, Pyright, the lockfile, the migrations (up, check, down, up on a database of its own, dropped after), the frontend's lint, types, tests, build and audit, Gitleaks on each top-level path, and the backend tests on Python 3.12 with the image's pinned dependencies, in a container, while the rest runs. `VERIFY_SKIP` skips named checks. It exits with 1 if any check failed and shows the failing log's last line.

### 375. What it leaves

- The images are built and tagged locally (`make images`); there is no registry, scanning, SBOM or signature until phase C.
- The lockfile covers Python 3.12 on x86_64 Linux only.
- The local virtual environment may hold other versions than the lockfile; `make verify` runs the tests on the locked ones.

### 376. Local validation

- `make verify`: 13 of 13 checks passed (pytest 700 on Python 3.12.15 with the locked versions, vitest 255, Pyright 0 errors, migrations up and down, Gitleaks on 9 paths).
- The images run as Kubernetes will run them (non-root, read-only root filesystem, no capabilities, `no-new-privileges`) on a temporary network with a temporary PostgreSQL: migrations, `grant-api-login` and `create-owner` from the backend image, then the API behind the console's nginx. An assertion script passed 18 of 18 checks (headers, caching, routes, hidden metrics, the client's address, the ingestion limit, users, read-only filesystem, image defaults).
- Reverse check: 12 of 12 changes caught. Two image changes (the backend's user set to root, every proxy trusted) first passed, because the test run set both at run time; the script now also checks the images' own configuration. The console's user set to root stopped nginx at startup.

## Local Kubernetes cluster (phase B, B2)

### 377. Purpose of the stage

`make up` runs the images of B1 on a local Kubernetes cluster made with kind, from two Helm charts, with the security properties of phase A kept: the API on a role bound by row-level security, the console's headers, the client's real address and the sealed audit history.

### 378. Tools and cluster

- **Pinned tools.** `scripts/tools.sh` downloads kind 0.31.0, Helm 3.19.0 and kubectl 1.35.7 into `.tools/` (git-ignored) and refuses a file whose SHA-256 differs from the one written in the script. `make up` always uses these, whatever the system has; kubectl stays within one minor version of the cluster, as Kubernetes supports.
- **One node.** `kind/kind-config.yaml` creates the cluster `sentinelcore` on `kindest/node:v1.35.0`, pinned by digest, and maps the console's NodePort, 30080, to `127.0.0.1:8080` only.
- **Its own kubeconfig.** The cluster's credentials go to `.kind/kubeconfig` (mode 600, git-ignored); `~/.kube/config` is left alone.

### 379. The charts

- **`charts/postgresql`**: a StatefulSet of the official `postgres:17`, pinned by digest, with a 2Gi disk, a headless Service and readiness and liveness from `pg_isready`. The owner's password is mounted as a file (`POSTGRES_PASSWORD_FILE`), not passed in the environment.
- **`charts/sentinelcore`**: the backend Deployment (two replicas, one uvicorn worker each, probes on `/health` and `/health/ready`) behind the Service `sentinelcore-backend`, the name nginx sends `/api` to; the console Deployment behind a NodePort Service with `externalTrafficPolicy: Local`; and the migration Job, a `pre-install,pre-upgrade` hook that runs `alembic upgrade head`, then `grant-api-login`. A failed Job is kept for its logs and not retried.
- **Settings.** The API runs with `APP_ENV=production`, debug and the API documentation off, JSON logs and `HSTS_MAX_AGE=0` (no HTTPS yet); `FORWARDED_ALLOW_IPS` is the pod network, `10.244.0.0/16`, so the API believes `X-Forwarded-For` from nginx only.
- **Hardening.** Every pod, PostgreSQL included, runs as a user other than root with seccomp `RuntimeDefault`, a read-only root filesystem with `emptyDir` volumes where it writes, every capability dropped, no privilege escalation, its own ServiceAccount with no token, and CPU and memory requests and limits.
- **Images.** `image.tag` is required. `make up` also passes each image's ID as a pod annotation, so a rebuild under the same `-dirty` tag replaces the pods that run it, and only those.

### 380. `make up`, `make down`, `make cluster-check`

- **`make up`** builds the images (`make images`), then `scripts/cluster.sh up`: the cluster if missing, the images loaded into it, the secrets if missing, PostgreSQL (`--wait`), the application (`--wait`, migrations first), then the first owner. A second run changes nothing it does not need to.
- **Secrets.** Three Secrets, generated with `openssl rand` the first time: `sentinelcore-postgresql` (the owner's password), `sentinelcore-api` (`SECRET_KEY`, `AUDIT_CHAIN_KEY`, `METRICS_TOKEN` and the API role's `DATABASE_URL`) and `sentinelcore-migrations` (the owner's `MIGRATIONS_DATABASE_URL`). The values reach `kubectl` on its standard input, never on a command line or on disk. The API pods get the first two only; the migration Job also gets the third. Since the audit history is sealed with `AUDIT_CHAIN_KEY` and the database holds the passwords, a partial set is refused rather than completed with new values.
- **The first owner.** A Job runs `create-owner --if-missing` (`owner@example.com` by default; `OWNER_EMAIL` and `OWNER_USERNAME` change it), with a random password passed through a Secret that is deleted with the Job. The password is written to `.kind/owner.txt` (mode 600) only when the Job created the owner. `--if-missing` is new in the command line: an existing owner is then not an error.
- **`make down`** asks for the cluster's name, then deletes the cluster, its data and `.kind/`; `.tools/` stays.
- **`make cluster-check`** (`scripts/cluster-check.sh`) checks the running cluster, one line each: readiness through nginx, the console's headers against the build's, the console's routes, metrics and API documentation hidden, the sender's address recorded rather than a spoofed one or nginx's, nginx's ingestion limit, and for each pod a user other than root, a read-only root filesystem, no capabilities and no token; then that the API pods lack the owner's URL, that the API's role is bound by row-level security and that the audit history is intact. The address check signs in as the owner, successfully: every local request comes from one address, and failures would count towards its sign-in limit and the spray rule.

### 381. What it leaves

- The owner of the tables is still a superuser, as in Docker Compose and CI; only the migration Job signs in as it. Splitting it from the superuser is left to phase E.
- Locally, every request reaches nginx from the Docker network's gateway, so all of them share one address for the sign-in limit and the ingestion limit.
- Kubernetes Secrets are stored unencrypted in the cluster's etcd; External Secrets come with phase E. The secrets are never rotated by `make up`.
- No NetworkPolicy, Pod Security admission, Ingress or Gateway, and no Prometheus in the cluster (phases D and E). `/api/metrics` is reachable inside the cluster with `METRICS_TOKEN`, but nothing scrapes it yet.
- Two API replicas both run the session cleanup and the audit chain check; the deletions are idempotent and an alert is raised once.

### 382. Local validation

- `make verify`: 13 of 13 checks passed (pytest 703 on Python 3.12 with the locked versions, vitest 255, Pyright 0 errors, migrations up and down, Gitleaks on 11 paths).
- `make up` from nothing: 1 min 36 s to a ready cluster; a second run replaced no pod. `make cluster-check`: 21 of 21.
- Reverse check: 15 of 15 changes caught, 10 on the running cluster (a writable root filesystem for the console and PostgreSQL, the backend as root, capabilities kept by the backend and PostgreSQL, a token for the console, the owner's URL in the API pods, no proxy trusted, the API's role with `BYPASSRLS`, a changed audit record), 3 in the scripts (a partial set of secrets, a wrong checksum, no image tag) and 2 on `--if-missing`. Three first passed: a user other than root cannot write to `/` or hold effective capabilities anyway, so the checks now read the mount's `ro` flag and the bounding set of capabilities.
- Firefox, headless, through `http://localhost:8080`: sign-in through the form, the session cookies kept with `Secure` and `HttpOnly` on plain-HTTP localhost, and four pages in both themes, both languages, at desktop and phone width, with no policy violation and no horizontal overflow: 132 of 132.

## Deployment checks in CI (phase B, B3)

### 383. Purpose of the stage

The last step of phase B checks the deployment automatically: its files on every pull request, and a real cluster whenever the deployment changes. It also brings the threat model up to date with the cluster.

### 384. `make deploy-lint`

`scripts/deploy-lint.sh` runs, without a cluster: `helm lint --strict` on both charts; `helm template` of both, validated by kubeconform in strict mode against Kubernetes 1.35.0's schemas, pinned to one commit of `yannh/kubernetes-json-schema`, with no resource allowed to lack a schema; hadolint on both Dockerfiles, failing on warnings; and shellcheck on every script. kubeconform 0.8.0, hadolint 2.15.1 and shellcheck 0.11.0 join `scripts/tools.sh`, checked by SHA-256. Exceptions are written next to the line they excuse, with the reason: three single-quoted commands in `cluster-check.sh` expand in the pod, not on the host. `make verify` runs it as the check `deploy`.

### 385. CI

- **Deployment CI** (`.github/workflows/deploy-ci.yml`): `make deploy-lint` on every pull request, and on pushes to `main` that change the deployment.
- **Cluster CI** (`.github/workflows/cluster-ci.yml`): `make up`, then `make cluster-check`, on a GitHub runner, when a pull request changes the charts, kind's configuration, the Dockerfiles, the console's nginx and headers, the lockfile, the migrations, the command line or the scripts, and on demand. A newer push cancels a run still going. When a step fails, the job prints the cluster's pods, their descriptions, recent logs and events, never the Secrets.
- Both run with read-only permissions and use only GitHub's own actions (`checkout`, `setup-node`); every other tool comes from `scripts/tools.sh`.

### 386. The threat model

`docs/04` gains a diagram of the cluster (§5.3) with its boundary, TB6, and a new element, E11, with five threats: the Secrets unencrypted in the cluster's store (T-61) and the lack of NetworkPolicies (T-62), both accepted for phase E; a tool, image or schema changed at its source (T-63), mitigated by checksums and digests; the owner of the tables still a superuser (T-64), accepted, with its credentials kept from the API pods; and an escape from a pod (T-65), mitigated by the pods' hardening and checked by `make cluster-check` in CI.

### 387. What it leaves

- Policy scanning of the manifests (kube-score, Checkov, Trivy), image scanning, an SBOM, signing, and actions pinned by commit are phase C; so is the Gitleaks image, still `:latest`.
- The cluster job takes several minutes and runs only when the deployment's files change, so a change elsewhere that breaks the cluster (a new required setting, say) shows only on the next deployment change or a manual run.

### 388. Local validation

- `make verify`: 14 of 14 checks, `deploy` included.
- `make deploy-lint`: 2 charts linted, 11 of 11 resources valid, both Dockerfiles and every script clean.
- Reverse check: 5 of 5 changes caught (an unknown field in a pod spec, `replicas` as text, a broken template, `cd` in a Dockerfile's `RUN`, an unquoted argument in a script). A first script change, an unquoted constant, passed rightly: shellcheck knows it cannot split.
- On GitHub, on the pull request: Deployment CI passed (11 of 11 resources valid); Cluster CI passed in 2 min 16 s, `make up` from nothing in 2 min 6 s and `make cluster-check` 21 of 21.

## Phase C, PR C1: supply-chain checks

### 389. Purpose of the stage

Phase C checks what enters the build and what it deploys. C1 pins the tools, actions and images already used, checks dependencies for known vulnerabilities and deployment files for misconfigurations, and adds weekly scans.

### 390. Pinned actions, tools and images

- **Actions pinned to commit SHAs.** Every `uses:` names a full commit SHA, with the version in a comment: checkout v5.1.0, setup-python v6.3.0, setup-node v5.0.0 and codeql-action v4.39.0. `make deploy-lint` checks this as "pinned actions".
- **Gitleaks v8.30.1.** A binary pinned by SHA-256 in `scripts/tools.sh` replaces the image tagged `:latest`, locally and in CI. The script now takes tool names, so `scripts/tools.sh gitleaks` downloads only that tool; no arguments still means all. Both scans use `--redact` to keep secrets out of logs. The required check name, "Run Gitleaks secret scan", stays the same.
- **Images pinned by digest.** Docker Compose's PostgreSQL, Prometheus and Grafana images, and the backend CI's PostgreSQL service, now name digests. The service image is updated by hand: Dependabot does not read workflow service images.

### 391. Dependabot and CodeQL

- **Dependabot.** Five ecosystems (`github-actions`, `pip`, `npm`, `docker`, `docker-compose`), checked weekly on Monday, with updates grouped within each ecosystem. A seven-day cooldown keeps a new release out until it has aged; security updates skip the wait. Versions in `scripts/tools.sh` stay manual.
- **CodeQL.** `.github/workflows/codeql.yml` runs `security-extended` queries for `python`, `javascript-typescript` and `actions`, on pull requests to `main`, pushes to `main`, weekly and on demand. Only the analysis job may write security results; repository contents stay read-only.

### 392. `make scan`

`scripts/scan.sh` runs pip-audit on `backend/requirements.lock` with `--require-hashes --disable-pip`, without installing the application's dependencies, against the default PyPI advisories. Checkov reads both rendered Helm charts, both Dockerfiles and every workflow. `scripts/scan_gate.py` reads their reports and fails on any finding not covered by `security/exceptions.yaml`. `make verify` includes it as `scan`; the local `npm audit` now uses `--audit-level=high`, as CI already did.

Each exception has exactly five fields: `tool` (`checkov` or `pip-audit`), `id` (the check or vulnerability), `resources` (resource or package patterns), `reason` and `expires` (`YYYY-MM-DD`). Expiry may be at most 180 days ahead. An expired exception, a missing field or any pattern that covers no reported finding fails the scan. A match needs both the check and the resource; Checkov's own skip can suppress the same check on other resources too.

### 393. The scanners' own dependencies

Checkov 3.3.29 and pip-audit 2.10.1 are pinned in `security/scanners.in`, with every dependency and its hashes in `security/scanners.lock`. The selected versions are at least seven days old. `scripts/tools.sh` installs the lock with `--require-hashes --only-binary :all:` into `.tools/scanners`, a virtual environment of its own, rebuilt when the lock changes. `make lock-scanners` regenerates the lock. The backend's dev dependencies are not hash-locked, so the scanners stay outside them.

### 394. Fixed and excepted findings

The backend Deployment and migration Job now state `runAsUser: 10001` and `runAsGroup: 10001` in the chart, matching the image. This fixes a Checkov finding instead of excepting it.

The 27 findings accepted for now belong to seven checks, each limited to its resources and with a reason and expiry:

- **C3:** images without a digest (`CKV_K8S_43`) and a pull policy other than `Always` (`CKV_K8S_15`). The local images are built and loaded into kind; C3 brings published images deployed by digest.
- **E:** no NetworkPolicy (`CKV2_K8S_6`, T-62), secrets passed in the environment rather than mounted as files (`CKV_K8S_35`, T-61), the rendered resources in the default namespace (`CKV_K8S_21`), and nginx and PostgreSQL using their images' users, 101 and 999, below UID 10000 (`CKV_K8S_40`).
- **Kubernetes probes:** no Dockerfile `HEALTHCHECK` (`CKV_DOCKER_2`). Kubernetes ignores it and uses the charts' startup, liveness and readiness probes. The exception still expires for review.

### 395. CI and private reporting

`.github/workflows/supply-chain-ci.yml` runs `make scan` on pull requests to `main`, pushes to `main`, weekly and on demand, with read-only repository permissions. The weekly run checks unchanged dependencies against new advisories. `SECURITY.md` asks for private reports through GitHub's private vulnerability reporting, gives a seven-day response time and supports the latest commit of `main` only.

### 396. Local validation

- `make scan`: 0 open; pip-audit 0 findings; Checkov 27 findings, 27 excepted.
- `make deploy-lint`: clean, 11/11 resources valid.
- Mutations: 7/7 caught (expired exception, expiry beyond 180 days, missing field, stale pattern, new chart finding, unpinned action, vulnerable package `jinja2==3.1.2` in the lock).
- `make verify`: 15 of 15 checks (pytest 703 passed, vitest 255 passed, `scan` 0 open).
- `make up` and `make cluster-check` after the chart change: 21 of 21.
- On GitHub, on the pull request: #45, all 10 checks green; CodeQL 0 alerts; Gitleaks 81 commits, no leaks; Cluster CI passed in 2 min 43 s; Supply chain CI passed in 39 s.

## Phase C, PR C2: image scans and GHCR

### 397. Purpose of the stage

C2 lists the packages in the two built images, checks them for known vulnerabilities and publishes the scanned images to GHCR. A weekly scan checks main's published images against new advisories without rebuilding them.

### 398. After C1

- **Repository rules.** After #45 merged, `sha_pinning_required` and GitHub-created actions only were turned on. The ruleset "Code scanning on main" blocks CodeQL security alerts rated high or higher, and analysis errors.
- **Dependabot's first run.** Pull requests for Grafana, Ruff, the actions (v7) and Node 22 to 25. The Node update was closed: 25 is not LTS. Whether Dependabot regenerates `requirements.lock` is still open; Ruff is not in that lock, so its update does not answer it.

### 399. `make scan-images`

- **Pinned tools.** Syft v1.54.1 and Grype v0.120.1 join `scripts/tools.sh`, downloaded by its `anchore` function and checked by SHA-256.
- **One SBOM per image.** `make scan-images` builds with `make images`, then `scripts/scan-images.sh` has Syft write an SPDX JSON SBOM for each image and Grype scan that SBOM. Grype checks for a fresh vulnerability database on each run. SBOMs, JSON reports and `gate.txt` go to `.scan/`, ignored by git; explicit image arguments scan images already in the local Docker daemon.
- **The gate.** `scripts/scan_gate.py` gains `grype`: only Critical and High findings with a fixed version fail; the others are counted by severity, with fixable counts in brackets. Exceptions in `security/exceptions.yaml` use `tool: grype`, the vulnerability id and a resource such as `console/zlib` (`<image>/<package>`), with the same reason, expiry and unused-pattern checks as C1.
- **Outside `make verify`.** Building both images takes minutes, so image scanning has its own command and workflow.

### 400. CI and publication

- **Images CI** (`.github/workflows/images-ci.yml`): on pull requests to `main` touching the images, scan scripts, tools, security files, Makefile or this workflow; on every push to `main`; weekly and on demand. The scan job has read-only repository permissions and checks out with `persist-credentials: false`.
- **Publish the scanned images.** On a push to `main`, the scan job saves both images with `docker save`. A separate publish job, dependent on a successful scan and the only job with `packages: write`, loads those exact images with `docker load`, tags and pushes them. It does not rebuild. The token reaches only the push step, with `docker login --password-stdin`; plain Docker commands replace `docker/*` actions because only GitHub-created actions are allowed.
- **Commit tags.** Every main commit publishes `ghcr.io/samlittlej/sentinelcore-backend:<12-char sha>` and `ghcr.io/samlittlej/sentinelcore-console:<12-char sha>`, with no `latest` tag; digests go to the job summary. `REVISION` now uses `git rev-parse --short=12` so local and GHCR tags agree, still marked `-dirty` locally when the tree has changes. Both Dockerfiles already carried OCI source and revision labels since B1.
- **Weekly rescan.** A separate job with `packages: read` pulls main's published images and scans them again. SBOMs and reports are uploaded as artifacts for 90 days; the saved images for publication are kept for one day.

### 401. The first image finding

The console's nginx-unprivileged base contained zlib 1.3.2-r0 with CVE-2026-85091, fixed in 1.3.2-r1, but the base image had not been rebuilt. `frontend/Dockerfile` now installs `apk add --no-cache zlib=1.3.2-r1`; remove this patch when the base digest includes the fixed package. After the fix the console has one High finding without a fix and three Medium. The backend has 55 High findings, none with a fix: reported, without failing the gate.

### 402. Dependabot limits and what follows

Dependabot ignores Docker major updates, Python image minor updates and Compose major updates; digest and patch updates still come. A new runtime or a PostgreSQL data-format change is reviewed as a change of its own. Signing, build provenance and deployment by digest follow in C3; a commit tag alone does not prevent someone with registry write access from replacing it.

### 403. Local validation

- `make scan-images`: 0 open; backend high 55 (0 fixable), medium 59 (11), low 11 (1), negligible 47 (1); console high 1 (0), medium 3 (0).
- Mutations: 3/3 caught (Grype checksum changed, refused; zlib fix removed, fixable High fails; the same finding passes only with a valid `grype` exception).
- `make verify`: 15 of 15 checks (pytest 703 passed, vitest 255 passed).
- `make up` and `make cluster-check`, with 12-character tags and the patched console: 21 of 21.
- On GitHub, on the pull request: #51, all 11 checks green, `publish` and `rescan` skipped as intended; CodeQL 0 alerts; the image scan took 2 min 44 s with the same counts as locally; Cluster CI 2 min 35 s.
- First publication on `main` (run 39640175112): each new package's first push created it and was then `denied`; a rerun published it (the backend on the second run, the console on the third). `aaa8f0eda0c7` of both images is public and pulls anonymously.

## Phase C, PR C3: signed images and provenance

### 404. Purpose of the stage

C3 lets anyone check where a published image came from. Every image main publishes is signed and carries attestations of how it was built and what it contains. The cluster can now run those images instead of a local build, and only after the checks pass.

### 405. Signing and attestations

- **The publish job** (`.github/workflows/images-ci.yml`) gains `id-token: write` and `attestations: write`; no other job has them. It checks out the repository without credentials, loads the scanned images and their SBOMs from the scan job, pushes the images and records each digest.
- **cosign** 3.1.3, pinned in `scripts/tools.sh` by SHA-256, signs each digest with `cosign sign --yes`. The signature is keyless: Sigstore's Fulcio issues a short-lived certificate for the job's OIDC token, Rekor logs the signature, and GHCR stores it next to the image.
- **`actions/attest`** v4.2.2, pinned by SHA, attests each digest twice, with `push-to-registry: true`: the SLSA v1 build provenance, then the SPDX SBOM that Grype scanned. Both are also listed under the repository's attestations. `create-storage-record` is off, since GitHub records storage only for organization-owned repositories.
- **The last step** runs `scripts/verify-images.sh` on the commit, reading the images back from GHCR as a user would. The registry login stays from the push step to the attestations and is removed at the end, even after a failure.

### 406. `scripts/verify-images.sh`

- **Inputs.** It takes a 12-character commit that this repository knows. A `-dirty` tag or an unknown commit is refused before any network call, with a hint to commit first or pass `REVISION=`.
- **One digest.** Each tag is resolved once through GHCR's registry API, with an anonymous pull token. A missing tag says the commit was not published and points to `make up`. Every later check and the pull use that digest only.
- **Three proofs, all required.** First, `cosign verify` with the exact certificate identity `https://github.com/SamLittleJ/SentinelCore/.github/workflows/images-ci.yml@refs/heads/main`, GitHub's OIDC issuer, and the certificate's repository, ref, full commit SHA and `push` trigger. Then `gh attestation verify --bundle-from-oci`, once for the provenance and once for the SBOM: same repository, signer workflow, `refs/heads/main`, source commit, `--deny-self-hosted-runners`, and the predicate type (`https://slsa.dev/provenance/v1`, `https://spdx.dev/Document/v2.3`).
- **Then the pull.** Only when both images pass are they pulled by digest and tagged `sentinelcore-<name>:<revision>`. A failure stops before that, so nothing unverified gets the name `make up` loads.
- **Requirements.** `gh` must be signed in: it refuses to verify without a GitHub token, even for bundles read from the registry.

### 407. `make up FROM=registry` and the rescan

- **`make up FROM=registry`** replaces the `images` prerequisite with `make verify-images`, then runs the unchanged `scripts/cluster.sh up` on the verified, retagged images; any other `FROM` value stops Make. The chart still names the commit tag: deploying by digest behind an admission policy is phase E, so the Checkov exceptions for digests and pull policy now point there.
- **The weekly rescan** verifies main's images before scanning them, pulls them by the verified digest, and needs no registry permission since the packages are public. It also runs on a manual run from `main`, so the verification can be checked outside the publish job.
- **The scanners** no longer run with `--quiet`, which hid the error of a failed Syft or Grype run on #54.

### 408. Local validation

- Negative cases of `scripts/verify-images.sh`, each with exit 1 and nothing tagged: the unsigned published `aaa8f0eda0c7` (no signatures), a commit with no published images (`17b464ea8b09`), a 7-character revision, an unknown commit, a `-dirty` revision through `make up FROM=registry`.
- Mutations: 3/3 caught (a wrong cosign checksum is refused and nothing installed; without the signature check the unsigned image is still refused, by the provenance check; without any check it is accepted and tagged, which the negative case catches).
- `make deploy-lint`: clean, 11/11 resources valid. `make scan`: 0 open; Checkov 27 findings, 27 excepted.
- `make verify`: 14 of 15 checks (pytest 703 passed, vitest 255 passed). `npm audit` failed on two new advisories unrelated to C3: undici 8.0.0 to 8.12.1 (Dependabot #59 updates it) and zod below 4.6.6.
- Not verifiable before merge: the positive case and the identity mutations (another identity, another commit, another predicate type) need images signed by `main`; they run on the first signed commit.

### 409. The SBOM artifacts were never uploaded

The first push to `main` after C3 (`f2b20e1`) failed in the publish job, at "Get their SBOMs": the `image-scan` artifact did not exist, so nothing was pushed, signed or attested. The scan job's upload had only warned, "No files were found", on every run since C2. `.scan/` is a hidden directory, and `actions/upload-artifact` leaves hidden files out unless `include-hidden-files` is true. The `images` artifact, from the same directory, was uploaded; its paths name the files exactly, which is the likely reason, not confirmed. Until C3 nothing downloaded the SBOMs, so the gap went unnoticed. All three uploads in `images-ci.yml` now set `include-hidden-files: true` and `if-no-files-found: error`, so a missing file fails the job instead of warning. The paths stay explicit, so no other hidden file is included.

### 410. Local validation

- `make deploy-lint`: clean.
- On this pull request, the scan job must upload `image-scan` with the two SBOMs, the two Grype reports and `gate.txt`; before the fix, no pull request run had any artifact.


### 411. The first signed publication

The push of the fix (`5bb9867`, #63) published, signed and attested both images; "Verify the published images" passed in the same job (run 40372905817). `make up FROM=registry` then verified the signature and both attestations of each image, pulled them by digest and installed them on kind. This closes the cases §408 left for the first signed commit.

- Positive case: `make up FROM=registry` on `5bb986795d91`, both images with a signature from `images-ci.yml` on `main` at that commit and with the provenance and SBOM attestations; `make cluster-check` 21/21 on the installed release.
- Identity mutations against the signed backend image, each refused while the exact checks pass: cosign with another workflow (`backend-ci.yml`), another ref, another issuer and another commit (`f2b20e1`); `gh attestation verify` with another `--source-digest` (`f2b20e1`), another `--predicate-type` (CycloneDX), another signer workflow and another repository. 8/8 refused.
- `scripts/verify-images.sh f2b20e19a925`: refused, that commit has no published images.

## Audit fix: the trend lost events

### 412. Events from a clock ahead

`_severity_buckets` in `services/security_event_service.py` counts the summary's events per hour and per day. An ingested event may be dated up to five minutes ahead (`MAX_CLOCK_SKEW`), and its window number is then -1; the clamp puts it in the newest window, with this hour's events. Each grouped row assigned its count to the window instead of adding it, so one of the two rows replaced the other: three warnings from now and one from ahead showed as one or as two, while the 24-hour total next to the chart said three. The same happened in the oldest window, for an event stamped exactly at its start. Rows that share a window are now added.

### 413. Local validation

- `pytest tests/test_organization_api.py tests/test_tenant_isolation.py`; new test `test_summary_adds_events_from_a_clock_ahead_to_the_last_hour`.
- Mutation: 1/1 caught (assigning instead of adding fails the new test).

## Audit fixes: the simulator's guesses and the ingestion limit check

### 414. A wrong password answered with an error

`sign_in_with_wrong_password` in `simulator/client.py` ignored the answer. A server error then counted as a guess, and a rule that never saw it showed in the evaluation report as a missed detection rather than as a failed run. Only 401 (the guess was refused) and 429 (the email or the address is limited) are guesses now; any other status stops the run with a `SimulatorError`, like every other call of the client.

### 415. The ingestion limit check could fail on its own

`scripts/cluster-check.sh` sends 160 ingestion requests, 40 at a time, and looks for a 429. With `grep -q`, grep exits at the first 429; the requests still writing to the closed pipe die of SIGPIPE, xargs reports it, and `pipefail` failed the check although the limit held. `grep -c` reads to the end, and still fails when no 429 comes back.

### 416. Local validation

- `pytest tests/test_simulator.py`: 25 passed, among them six new cases (200, 403, 422 and 500 stop the run; 401 and 429 are guesses).
- Mutations: 2/2 caught (no status check; 500 accepted as a guess).
- The pipe: with `pipefail`, 3000 lines of `429` through `xargs -P 40` into `grep -qx 429` failed 3 of 3 times (exit 125, signal 13); into `grep -cx 429` passed 3 of 3, and failed with no 429.
- `make deploy-lint`: clean. `make cluster-check`: 21/21, twice.

## Lean pass after the audit

### 417. What was removed and merged

The decisions log ("Lean pass after the audit") lists every removal and merge. On the backend: three unused settings, the `/users/admin-only` route, four functions with no caller or that only called `db.get`, one shared `role_name`, the sign-in's four audit-and-event pairs folded into one `record` in `_sign_in`, `grant_admin` through `change_role` and the simulator's `Person.devices`. `REVISION` in the `Makefile` now also sees new files.

### 418. Local validation

- Auth tests (`test_auth`, `test_cookie_auth`, `test_login_protection`, `test_protected_routes`, `test_sign_in_address_limit`, `test_detection`): 145 passed before the new test.
- Mutations on `record`: 5/5 caught (no audit record; no security event; the event without its user; without its user agent; the audit record without the email). The last one first survived, before and after the change; `test_login_unknown_email_is_recorded_with_that_email` now catches it.
- `REVISION` in a temporary worktree: clean gives the commit; a new file under `backend/app` and a changed tracked file both give `-dirty`.
- `make verify`: 15 of 15 checks (pytest 711 passed, vitest 257 passed, npm audit 0 vulnerabilities).

## Phase E1: admission policies

### 419. What the cluster refuses

`make up` now installs Kyverno 1.19.1 (Helm chart 3.9.1, downloaded by `scripts/tools.sh` against its SHA-256; 3.9.2 was six days old, inside the seven-day cooldown) before the application, with only its admission controller and its images pinned by digest (`kyverno/values.yaml`). The namespace carries the `restricted` Pod Security Standard label, so Kubernetes itself refuses root, privilege escalation and added capabilities. `kyverno/pod-rules.yaml`, a `ValidatingPolicy` (CEL), adds what that standard lacks: a read-only root filesystem, CPU and memory requests and limits, no service account token, and images pinned by digest, except our own local builds, which carry the commit as their tag. Kyverno also applies it to Deployments, ReplicaSets, StatefulSets, Jobs and CronJobs, so a bad workload is refused before its pods are attempted. The policies use the `policies.kyverno.io/v1` types: Kyverno 1.19 marks `ClusterPolicy` as deprecated.

### 420. Signed images in the cluster

With `make up FROM=registry`, `scripts/verify-images.sh` no longer pulls and retags the images: it records their verified digests in `.kind/verified-images`, and the chart names them as `ghcr.io/samlittlej/sentinelcore-*@sha256:…` (`image.digests`), which the node pulls. `kyverno/signatures.yaml` is applied only then: an `ImageValidatingPolicy` requires the cosign signature, the SLSA v1 provenance and the SPDX SBOM attestation from `images-ci.yml` on main, and a `ValidatingPolicy` refuses our images under a local name. Kyverno's verifier reads cosign 3's Sigstore bundles and GitHub's attestations alike. A plain `make up` deletes the signature policies again, since its images are unsigned. The signature checks run for pods only (`autogen` off): they take 21 to 25 seconds on a cold cache, under the 30 seconds Kubernetes allows a webhook, and about 14 once warm.

### 421. Fail closed, and when not

Every policy has `failurePolicy: Fail`. With Kyverno's Service pointing nowhere, the API server refuses the probe pod. Kyverno deletes its own webhooks when its Deployment is deleted or scaled to zero (`IsGoingDown` in `pkg/utils/runtime/utils.go`), so a cluster admin can switch the checks off; that is accepted (T-73).

### 422. Local validation

- `make cluster-check`: 28 checks, 7 of them new: a probe pod meeting every rule is admitted, and one each running as root, able to gain privileges, with a writable root filesystem, without limits, with a token and with an image by tag only is refused, each for its own reason. Without the Kyverno policy the four Kyverno checks fail; without the namespace label the two Pod Security checks fail.
- Registry mode, by hand on `95f40c1337d2`: the signed images run; `aaa8f0eda0c7`'s unsigned backend, a local name and another signing identity (the policy's subject changed to another workflow) are refused; changing the policy's provenance or SBOM predicate type refuses the signed image.
- Kyverno unreachable: the probe pod is refused. Scaled to zero: its webhooks are gone and the probe is admitted (T-73).
- `make deploy-lint` also validates the chart as registry mode renders it.

## Phase R1: independent evaluation

### 423. The rules on data not written for them

`backend/simulator/rba.py` (`make evaluate-rba`, `scripts/evaluate-rba.sh`) replays the *Login Data Set for Risk-Based Authentication* (Wiefling et al., 2022, CC BY 4.0) through a SentinelCore running on a fresh `sentinelcore_eval` database, and writes `docs/evaluation/independent-rba.md` and `.json`. The data (1.1 GB, 31,269,264 sign-ins of 4,304,857 users from 2020-02-03 to 2021-02-28) is downloaded once into `.rba/` and refused unless its SHA-256 matches. Of its two labels, 3,096,977 sign-ins come from addresses on a list of known attackers (82,975 addresses), and 141 sign-ins of 138 users are takeovers confirmed by the service's incident response.

Over the last 360 days of the data, experiment A takes the 116 users with a takeover there (22 more had theirs only before) and 20,000 others drawn in proportion to how often they sign in, as accounts of one organization written directly to the database; experiment B takes every sign-in of three random weeks (1,592,494), each in its own organization. Both go through the ingestion API, with the backend's rate limit raised for the run; their times are moved to end an hour before it. The thresholds are the application's settings.

### 424. Results (seed 42)

- **Unfamiliar network and device (T1078).** 9 of the 118 successful takeover sign-ins are flagged (7.6%, 95% CI 4.1–13.9%). Most takeover victims have almost no history: only 29 of those sign-ins came after the three successful sign-ins in 90 days the rule needs to compare with, and of those it flags 9 (31.0%, 17.3–49.2%). The rule raised 2,517 alerts on 78,842 sign-ins: 31.8 false alarms per 1,000, a precision of 0.4%.
- **Dormant account.** 43.5 alerts per 1,000 sign-ins: most of the sampled users sign in a few times a year. The data has no label to judge them.
- **Password spray (T1110.003).** No attacker address in any of the three weeks failed on more than five emails within 15 minutes, half the rule's threshold of ten: the data holds no spray of the shape the rule looks for, and the rule flags none (recall 0 of about 4,300 attacker addresses a week), with one false alarm in each of two weeks.
- **B1, this application's lockout, replayed.** It would deny 50–53% of the attacker addresses' attempts, and 32–46 sign-ins a week that would have succeeded, of 22–35 legitimate users (about 0.02% of their sign-ins).

### 425. What the data can and cannot show

The synthesis generated a new address for each distinct real one, so two addresses of one real network rarely share a /24: on this data the T1078 rule recognises little more than exact addresses, which raises its false alarms. The times contain randomness, which may spread out bursts. The spray result therefore says that these attackers try a few emails each, slowly (the simulator's `slow-spray` variant, which also passes), not that sprays of the rule's shape pass. The B1 metric was first defined over every attempt from an address not marked as an attacker; the first run showed that most such attempts fail (the data's sign-ins fail 60% of the time), so many are attacks the label misses, and the metric now counts only sign-ins that would have succeeded. The thresholds were not changed.

### 426. Local validation

- `tests/test_rba.py`: 13 tests (Wilson intervals, proportional strata, weeks, the plan's window, the data's end, the event and its time, the lockout replay, the spray peak, eligibility, and two end-to-end runs through the API: a takeover from a new network and device caught and matched; a spraying address flagged and a slow one not). Mutations 9/9 caught; three first survived (every alert counted as a spray flag, takeovers after the window counted as before it, the spray peak without its window) and are caught by tests added for them.
- `make evaluate-rba`: 51 minutes. A first run was stopped at its start, since `rba.py` was being mutated for the checks above as it loaded; two full runs followed with the same plan, the second after the B1 metric fix, with identical results for everything else; the report's `-dirty` commit is the working tree of this branch, whose `rba.py` differs from the committed one only by a `# nosec B105` comment added after the run.


## Stage: Kyverno policy apply waits for its webhook

### 427. The race and the retry

Cluster CI failed on `main` after #80 and #81 with `connection refused` from Kyverno's policy webhook: `helm --wait` returns once Kyverno's pod is ready, but its Service may not route to it yet, so the first `kubectl apply` of `kyverno/pod-rules.yaml` is refused. `scripts/cluster.sh` now retries that apply every two seconds for a minute, then applies once more so a real error still stops `make up`. The policy itself is unchanged; a refused apply creates nothing, so retrying is safe.

## Phase R2: baselines and thresholds

### 428. The replay, and why it is trusted

`simulator/rba_offline.py` replays the T1078, dormant account and password spray rules in Python on R1's sample, so a threshold can be tried in seconds instead of an hour through the API. It mirrors what the API stores and when each rule sees it: invalid addresses skipped, user agents cut to 255 characters, sign-ins at one moment not seeing each other for the account rules, every failure of its moment for the spray rule, a first sign-in never dormant (the accounts are created after the moved times). At the application's thresholds it must reproduce every number of `independent-rba.json`, or `make evaluate-rba-offline` writes nothing; it did, exactly. A test also runs a small scenario through the API with batches of four and compares the alerts one by one.

### 429. B2, the Freeman et al. risk score

`simulator/freeman.py` scores each successful sign-in as Wiefling et al. applied Freeman et al.'s model to this data's source: p(x)/p(x | u, legit) for the address and the user agent, times p(u | attack)/p(u | legit), without the reputation term the data cannot give. Each feature is estimated at three or four levels (address, ASN, country; user agent, browser, OS, device type), smoothed by Freeman's Eq. 8 and combined by Eq. 11 with Wiefling's published weights. Reading those weights as Eq. 11's coefficients is our interpretation, and the report says so. p(x) counts every successful sign-in of the whole data before the one scored; the user's history is their sign-ins of the last 90 days in R1's window. Every address in the data has one ASN and country, and every user agent one browser, OS and device type, which lets one count per value serve every level (a `shortcut:` comment names the limit).

### 430. Results (seed 42)

- **B2 against T1078**, on the 29 takeover sign-ins with enough history for the rule: area under the curve 0.31, below the 0.5 of random scores; at the rule's false alarm rate (11.2% of those sign-ins) it detects none, where the rule detects 9 (31%). On all 118: 0.48.
- **Why.** Splitting the score into its terms: the takeovers are more unfamiliar to their users than other sign-ins (1 / p(x | u) higher), but their addresses had never been seen anywhere in the data and their user agents are about ten times rarer, and p(x), Freeman's stand-in for the attacker's distribution, lowers their score more. Freeman et al. correct it with reputation data this set lacks; the attacker label would fit the baseline to the labels it is judged by.
- **A variant added after seeing that**, marked as such: p(x | attack) uniform, so only the novelty to the user counts. Area 0.82, and 19 of 29 (66%) at the rule's false alarm rate. Chosen after seeing this data, it is a hypothesis for other data, not a finding.
- **T1078 thresholds.** Counting an ASN as the familiar network instead of a /24 keeps the 9 of 29 and cuts false alarms from 31.8 to 8.3 per 1,000 sign-ins; a new ASN alone, without a new device, detects 21 of 29 at 17.6. The application does not know ASNs, and these too were seen on the evaluation data.
- **Spray.** Lowering the threshold to 4 emails flags 0.2–0.3% of the attacker addresses with 25–29% precision; to 3, 3–5% with 18–22%. No setting reaches the attackers here, who try a few emails each, slowly.
- **B1.** A limit of 10 failures instead of 5 still denies 49–52% of the attackers' attempts and at most one legitimate user a week, instead of 22–35.

### 431. What it does and does not change

No setting changes: these thresholds were tried on the data they are judged by, and one data set, synthesized for privacy, cannot settle them. They are leads for the dissertation's discussion and for a later, separate change, which would need other data to confirm.

### 432. Local validation

- `tests/test_rba_offline.py` (16 tests) and `tests/test_freeman.py` (7): the replay against the API alert by alert; each rule's boundaries (same moment, lookback, minimum, missing user agent, idle period, spray window and repeat); the score against a hand computation; Eq. 8 and 9 per level; back-off; scoring before learning; the curve, its area and operating points; the rule placed on the same sign-ins. Mutations 22/22 caught; five first survived: two were code that changed no result (removed), three became new assertions.
- `make evaluate-rba-offline`: about 10 minutes; the replay reproduced R1 exactly.

## Stage: Python 3.12.16 base image

### 433. The finding and the fix

Images CI failed on `main` after #85 (a Prometheus bump in `docker-compose.yml`), and on every open Dependabot pull request, with one Critical finding: CVE-2026-115557 in the backend's Python 3.12.15, fixed in 3.12.16. The change being tested had nothing to do with it; Grype's database had added the advisory after the last green build. Upstream had already rebuilt `python:3.12-slim` with 3.12.16, so `backend/Dockerfile` (both stages) and the image `scripts/verify.sh` runs pytest in move to the new digest. No package is patched on top.

### 434. Local validation

- `make scan-images`: 0 open (backend high 60, 0 fixable). Before the bump, CI's scan fails with the Critical finding.
- `make verify`: 15/15 (pytest 747, vitest 258).

## Phase E2: network policies

### 435. The flows

`network-policies/sentinelcore.yaml` holds five NetworkPolicies for the `sentinelcore` namespace. `default-deny` refuses all traffic in and out except DNS to kube-dns. The others allow anyone → console on 8080, console → API on 8000, and the API, the migrations Job and the owner Job → PostgreSQL on 5432. Pods are selected by `app.kubernetes.io/name`; the owner Job (`scripts/cluster.sh::create_owner`) now carries that label on its pod. Nothing may reach the internet. This closes threat T-62, and Checkov's CKV2_K8S_6 exception is gone.

### 436. Applied before any pod

`scripts/cluster.sh::create_cluster` applies the directory right after the namespace and its Pod Security label. The migrations Job is a Helm pre-install hook, so policies in the chart would not exist yet when it runs. kindnet, kind's own network plugin, enforces the policies.

### 437. The checks, written first

`make cluster-check` has five new checks: two allowed flows by name (console → API, API → database, which also checks DNS) and three refused ones by IP address (console → database, database → API, API → 1.1.1.1:443), so a policy that broke DNS could not pass them. The console has busybox `nc`; the API and PostgreSQL use `bash` and `/dev/tcp`. On the cluster without policies the three refused checks failed, as intended.

### 438. Local validation

- `make down` then `make up` from scratch: passes in 1 m 40 s, migrations and owner Job included; `make cluster-check`: 33/33.
- Mutations on the running cluster: the API's egress opened to all fails "the API cannot reach the internet"; DNS removed from `default-deny` fails seven checks. Opening the database's ingress, or the API's, alone fails nothing: each refused flow is also refused by the other end's policy.
- `make scan`: 0 open; without the policies, Checkov reports CKV2_K8S_6 for the three pods again. `make deploy-lint`: clean, the policies validated by kubeconform.

## Stage: apt 3.0.4 in the base image

### 439. The finding and the fix

On 2026-11-06 Images CI failed on the pull request of phase E3 (#91) with a High finding unrelated to it: CVE-2026-109518 in the backend's apt and libapt-pkg7.0 3.0.3, fixed in 3.0.4. Upstream had rebuilt `python:3.12-slim` with apt 3.0.4 (Python still 3.12.16), so `backend/Dockerfile` (both stages) and `scripts/verify.sh` move to the new digest, as for Python 3.12.16 (§433).

### 440. Local validation

- `make scan-images`: 0 open (backend high 61, 0 fixable). With the old digest, CI's scan fails with the two apt findings.

## Phase E3: Falco runtime detection

### 441. Falco in the cluster

`make up` installs Falco 0.45.1 and falcosidekick 2.32.0 from the Falco chart 9.2.1 (pinned with its SHA-256 in `scripts/tools.sh`, images by digest in `falco/values.yaml`), in a namespace `falco` labelled `privileged` for Pod Security, before the application. Falco reads system calls with its built-in `modern_ebpf` driver, which needs the kernel's BTF and compiles nothing. falcoctl, which would download rules and the container plugin at start and then follow them, is off: the image's own default rules and plugin run. falcosidekick forwards every alert from Notice up to the API. NetworkPolicies in `network-policies/falco.yaml` let Falco reach only falcosidekick, and falcosidekick only the API on 8000; the API's own policy admits falcosidekick beside nginx.

### 442. The endpoint

`POST /ingest/runtime` (`app/api/routes/runtime.py`) exists only when `FALCO_INGEST_TOKEN` is set (at least 32 bytes); `create_app` adds its router then, so without it the path answers like any unknown one. `make up` generates the token once into two Secrets, `sentinelcore-falco` for the API and `falcosidekick-webhook` for falcosidekick, and restarts both if it had to write a new pair. The token is compared in constant time and a missing or wrong one gets one answer, `401`. nginx answers the path with 404, so it is reached only from inside the cluster.

The body is falcosidekick's payload (`app/schemas/runtime.py`): unknown top-level fields are refused, the output fields are read for the namespace, pod, container (Kubernetes name rules) and file only. `app/services/runtime_alert_service.py` keeps four rules as three types (table in `backend/README.md`), writes its own message and stores the alert with the source `falco` and no organization, at Falco's time. The same message within ten minutes of that time is not stored again. Kept, ignored or repeated, the answer is `204`; `sentinelcore_runtime_alerts_total{outcome}` counts each. The writes need the system scope, since the platform's rows belong to no organization. The owner's threat level now counts `falco` alerts as detections, like the rules' own (`ALERT_SOURCES`).

### 443. What was found on kind

- A shell opened by `kubectl exec -it` is caught only with a real terminal; `script` is not on every system, so the check gives kubectl one with Python's `pty`.
- Our pods run as a user other than root and cannot open `/etc/shadow`, so "Read sensitive file untrusted" never fires there; its recorded alert came from a root pod in the `falco` namespace.
- The network checks of `make cluster-check` (`bash` with `/dev/tcp`) raise "Redirect STDOUT/STDIN to Network Connection in Container" on every run: true alerts, kept as known noise.
- kind's node is itself a container, so the kubelet's `mount` calls raise "Drop and execute new binary in container" (Critical) as pods start; the rule is not kept.
- When falcosidekick restarts, Falco's output to it blocks ("all output channels are blocked") and its alerts arrive up to about two minutes late; without the NetworkPolicies of `falco` the delay did not appear. They are delayed, not lost (T-76).

### 444. The check

`make cluster-check` creates a probe pod with a new name each run (the admission check's probe, sleeping), opens a shell with a terminal in it and waits up to 30 seconds for a `container_shell_detected` alert naming that pod; a new name, because the same alert within ten minutes is stored once. It also checks that nginx answers `/api/ingest/runtime` with 404.

### 445. Local validation

- `pytest`: 777 passed; `tests/test_runtime_alerts.py` (28) uses alerts falcosidekick sent on kind (`tests/data/falco_alerts.json`). Mutations, each failing a test: token check off, every rule kept, deduplication off or widened to 12 minutes, another source, `falco` not reserved, names not required, the endpoint on without a token, a short token accepted, Falco's alerts not counted in the threat level.
- `make down`, `make up` from scratch (about 2 minutes, Falco ready in about 25 seconds), `make cluster-check` 34/34 five times in a row. On the cluster, without falcosidekick in the API's policy or with another token in falcosidekick's Secret, the shell is not reported (falcosidekick logs `401`).
- `make up` over a cluster from before E3 adds Falco, the token and the migration.

## Stage: CVE fixes of 2026-11-18

### 446. The findings and the fixes

On 2026-11-18 the scans failed on every open pull request, all of them Dependabot updates, with findings unrelated to them. `make scan` found CVE-2026-126360 in opentelemetry-api 1.45.1 (pulled in by FastAPI; fixed in 1.45.2) and CVE-2026-128089 in dnspython 2.9.0 (pulled in by email-validator; fixed in 2.9.2). `requirements.lock` moves only these two packages (`uv pip compile --upgrade-package`); both releases are more than seven days old. `make scan-images` found CVE-2026-85091 in the backend's zlib1g; Debian's fix (`1:1.3.dfsg+really1.3.1-1+deb13u1`) is not in any `python:3.12-slim` digest yet, including the one Dependabot proposes (#97), so the runtime stage installs it, pinned, as the console does with Alpine packages. Remove it once the base image's digest includes it.

### 447. Local validation

- `make scan`: 0 open. `make scan-images`: 0 open.
- `make verify`: 14/15, `pytest` 777 passed. Pyright reports 4 errors that are already on `main` (SQLAlchemy 2.1.5 in the lock); they are fixed in the pull request of phase E4.

## Phase E4: OpenTelemetry tracing

### 448. The stack in the cluster

`make up` installs, after Falco and the secrets, four official charts into a namespace `observability` labelled `restricted` for Pod Security, as `sentinelcore` is: the OpenTelemetry Collector 0.163.2 (chart 0.178.1), Tempo 3.1.1 (chart 3.2.1, from `grafana-community`, where Grafana's charts moved), Prometheus 3.15.1, the server alone (chart 29.40.0), and Grafana 13.3.0 (chart 14.2.0). The charts are pinned by SHA-256 in `scripts/tools.sh`, the images by digest in `observability/*.yaml`; all four passed `restricted` with values only, no patches. Each runs as a user other than root, with a read-only root file system, no capabilities, CPU and memory limits, and no Kubernetes token except Prometheus'. Tempo and Prometheus keep their data in an `emptyDir`, a day and two days. NetworkPolicies (`network-policies/observability.yaml`) allow API → Collector (4318) → Tempo (4317), Prometheus → the API's pods (8000) and the Kubernetes API (6443), and Grafana → Prometheus and Tempo; the API's own policy admits Prometheus and lets it reach the Collector.

Prometheus finds the API's pods through the Kubernetes API with a Role on pods in `sentinelcore` only (`observability/rbac.yaml`), not the chart's ClusterRole, and scrapes each with `METRICS_TOKEN`, which `make up` copies into its namespace. Grafana has the dashboard of `infra/grafana` and both data sources, sign-up and anonymous access off, and an administrator password `make up` generates once into `.kind/grafana.txt`. It has no Service outside the cluster: `make grafana` forwards `127.0.0.1:3001` to it (3000 is Docker Compose's Grafana).

### 449. The API's traces

`app/core/tracing.py` traces each request (FastAPI's instrumentation) and its SQL queries (SQLAlchemy's) when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, which the chart does; unset, as in tests and Docker Compose, nothing is traced. Spans leave in batches from a thread of their own (queue 2048, 5-second timeout), so a Collector that is down costs spans, never a request. `/health` and `/metrics` are not traced. The resource names `service.name=sentinelcore-api`, and the chart adds the image tag, `deployment.environment.name=kind` and the pod's name through `OTEL_RESOURCE_ATTRIBUTES`.

A span keeps the method, the route, the path, the status and `sentinelcore.request_id`, the id of the request's logs and `X-Request-ID`. A processor removes, before export, the query string, the full URL, the sender's address and port, the user agent and any captured header, in both the old and the new attribute names; the Collector deletes the query, the URL and headers again. SQL spans carry the statement with its placeholders, never the values. A trace starts in the API: a `traceparent` sent from outside is ignored (a propagator that reads nothing) and nginx removes it and `tracestate`. JSON log lines written inside a traced request carry its `trace_id` and `span_id`.

### 450. What was found on kind

- SQLAlchemy's instrumentation declares SQLAlchemy below 2.1 and instruments nothing on 2.1.5, the locked version, logging only an error; the local virtual environment still had 2.0.49, so the tests passed while the cluster had no SQL spans. With its check skipped, it imports `sqlalchemy.ext.asyncio`, which needs greenlet, and the API did not start. The API attaches the instrumentation's `EngineTracer` to its own engine instead, and the local environment now matches the lock.
- An empty `CompositePropagator` returns no context at all, from which the ASGI instrumentation cannot start a span; the propagator returns an empty context instead.
- Tempo's search leaves out the last 30 seconds by default (`query_end_cutoff`), so a request's trace took 31 seconds to be found; 5 seconds here.
- Grafana was killed twice at a 256Mi memory limit while it migrated its database on the first start; the limit is 512Mi.
- Without the chart's config reloader, a change of Prometheus' scrape configuration reached the ConfigMap but not the running server; `make up` puts the values' hash on the pod, so it restarts.
- A NetworkPolicy does not cut connections already open: blocking the API's egress to the Collector stopped traces only once the API's pods restarted, since the exporter keeps its connection alive.

### 451. The checks

`make cluster-check` sends an ingestion request with an unknown key, whose lookup is a query, and `email=probe@example.com` in its query string, then asks Tempo, through the Kubernetes API's proxy, for the trace with that request's id: found within 30 seconds, with a span carrying `db.statement`, and with no trace of the email. It also checks that Prometheus scrapes every running API pod with the token, and that Grafana answers its health check but nothing else without a password.

### 452. Local validation

- `pytest`: 786 passed; `tests/test_tracing.py` (9) traces into memory with every header captured. Mutations, each failing a test: no attribute filter, `http.url` kept, the user agent kept, captured headers kept, an outside `traceparent` joined, the probes traced, no SQL spans, no request id on the span, no trace ids in the logs, tracing on without an endpoint (10/10).
- `make down`, `make up` from scratch in 216 seconds with the images already built, `make cluster-check` 38/38; no pod of `observability` restarted. On the cluster, with the API's policy missing the Collector (after the pods restarted) the trace checks fail, and with Prometheus' token removed the scrape check fails. Grafana signs in with `.kind/grafana.txt`, lists the SentinelCore dashboard, and both data sources answer.
- Pyright on SQLAlchemy 2.1.5 found four rows typed `str | None` or `datetime | None` where the queries already leave out empty values (`detection_service.py`, `security_event_service.py`, `simulator/rba.py`); the comprehensions now skip them.

## Phase E5: SLOs and alerts

### 453. The objectives and their rules

Three objectives over 30 days, defined in `docs/05-slos.md`: availability 99.5% (requests without a 5xx, without `/health`, `/health/ready` and `/metrics`), sign-in latency 95% of `POST /auth/login` within 0.5 s, and detection freshness 99% of Falco's alerts at the API within 60 s. `observability/slo-rules.yaml` records each SLI over 5m, 30m, 1h, 2h, 6h and 1d and holds four alerts: the two burn-rate alerts (page at 14.4 over 1h and 5m or 6 over 6h and 30m, ticket at 3 over 1d and 2h, each needing 20 requests in its long window), `SentinelCoreRuntimeAlertsLate` (any alert more than 60 s late in 30 minutes) and `SentinelCoreApiDown` (no API pod reached for two minutes). `make up` gives the file to the Prometheus chart with `--set-file` (`ruleFiles`), and the pod's hash annotation now covers the rules too. Each alert's `runbook_url` points to its section of `docs/05-slos.md`. No Alertmanager: alerts show in Prometheus and on the new dashboard, "SentinelCore SLOs" (`observability/dashboards/`), which only the cluster's Grafana loads.

### 454. The freshness histogram

Detection rules run inside the request that brings their event, so the delay worth measuring is Falco's path. `store_runtime_alert` now records, for every alert received (stored, ignored or duplicate), the time from Falco's `time` to arrival in `sentinelcore_runtime_alert_delay_seconds` (buckets 1 to 600 s); a time ahead of the API's clock, which validation allows within five minutes, counts as 0.

### 455. What was found on kind

- 40 sign-ins took 0.40 s at the median and 0.47 s at the 95th percentile from the client: within the objective, with little room, because the password hash is slow on purpose.
- The Python client writes the histogram's bucket as `le="60.0"`, and Prometheus 3.15 keeps it so: a rule on `le="60"` evaluated without an error and matched nothing. The rules take both forms, the tests use the real one, and `make cluster-check` now requires the freshness and availability ratios to have a value.
- With no 5xx yet there is no 5xx series, so the availability ratio was empty instead of 0; its numerator falls back to 0.

### 456. The checks

`make deploy-lint` runs `promtool check rules` and `promtool test rules` (promtool from the release of the cluster's Prometheus server, pinned in `scripts/tools.sh`). The 18 unit tests feed made-up series and check each alert fires when it should and not otherwise: below the threshold, under 20 requests, on `/health` and `/metrics`, on 4xx and 429, for one pod of two down, and after the short windows clear. `make cluster-check` adds three checks: both rule groups loaded and every rule evaluated without an error, the availability and freshness ratios measured, and no SLO alert firing.

### 457. Local validation

- `pytest`: 3 new tests on the histogram (every outcome observed, the delay from Falco's time, a time ahead counted as 0).
- `promtool test rules`: 18 tests pass. Mutations, each failing a test: page factor 14.4 → 144, 6 → 60, no volume guard on availability or on sign-in, `/health` counted, 4xx counted as errors, `SentinelCoreApiDown` after 10 minutes instead of 2, freshness read at 120 s instead of 60 s.
- `make up` over the E4 cluster, then `make cluster-check` 41/41. With Prometheus installed without the rules file, two of the new checks fail (rules evaluated, SLOs measured). The "SentinelCore SLOs" dashboard is provisioned in Grafana.
- `make verify` 15/15: `pytest` 789 passed, vitest 259.
- Two runs of `make cluster-check` started right after another sometimes fail the tracing checks of E4; after a pause they pass. The cause is not established.

## Phase E6: Backups

### 458. The nightly dump

`charts/postgresql/templates/backup.yaml` adds a volume, `sentinelcore-backups`, and a CronJob, `sentinelcore-backup`, at 02:00 UTC: `pg_dump --format=custom` from PostgreSQL's own image, pinned by the same digest, as the owner of the tables, so row-level security hides nothing, without the roles, which `make up` creates. The password reaches `pg_dump` through a pgpass file in `/tmp`, never an argument. The dump is written as `.partial`, renamed once complete, and given its SHA-256; the oldest beyond seven are deleted only after that. Never two at once, and a day's starting deadline lets a laptop asleep at 02:00 still get that day's dump. The pod runs as PostgreSQL's user, with a read-only root and no token; the network policies let it, and the check below, reach only the database.

### 459. The check

`make backup` runs a dump now from the CronJob and waits for it. `make backup-check` (`scripts/backup.sh`) runs a Job built from what runs now: an init container of PostgreSQL's image checks the newest dump's SHA-256 and its age (at most 26 hours), restores it into `sentinelcore_restore_check` and times it; then the backend image runs `python -m app.cli compare-restore` (`app/services/restore_check.py`) as the owner, which verifies the copy's audit chains, finds each chain's last restored record in the live database with the same seal, and requires the audit log and the security events to hold rows, no more than live. It prints counts per table, never contents. The Job and the restored database are removed whatever happened. Cluster CI runs both after `make cluster-check`.

### 460. What was found on kind

- kind's `local-path` binds a volume only once a pod uses it, so `helm --wait` on the PostgreSQL chart waited for the backups' volume until it timed out. `make up` now installs that chart without `--wait` and waits for the database's StatefulSet.
- A changed byte in a dump restored without an error and compared as a match: only the SHA-256 caught it.
- `pg_restore` ignores `PGDATABASE` and needs `--dbname`; the restore steps of `docs/06-backups.md` had it wrong until the exercise.
- `helm upgrade` with no values reuses the last release's, so a value set by hand stays until `--reset-values`.

### 461. Local validation

- `pytest`: 8 new tests on the comparison (a copy passes, an older copy passes, a chain from another database, more rows than live, an empty restore, a broken chain, the command's output and exit code). Mutations, each failing a test: the seal comparison always true, no "more than live" check, no "restored 0" check.
- On kind, each failing `make backup-check` as it should, with the Job and the restored database gone after each: a byte changed in the dump, a dump 30 hours old, a forged dump (an audit record changed, the SHA-256 rewritten). With the checksum check removed, the changed byte passes; with the age check removed, the old dump passes. Pruning keeps 7, and 8 with `keep` set to 8.
- The documented restore over the live database: 1 second, the API back after 5, `make cluster-check` 46/46.

## Phase D1a: GitOps on kind

### 462. Terraform and Argo CD

`make gitops-up` (`scripts/gitops.sh`) runs Terraform (`gitops/main.tf`, v1.17.2 pinned in `scripts/tools.sh`, providers `tehcyx/kind` 0.13.0 and `hashicorp/helm` 3.3.0 locked in `gitops/.terraform.lock.hcl`), which creates the kind cluster `sentinelcore-gitops` (console on port 8081) and installs Argo CD from the `argo-cd` chart 10.18.0 (Argo CD v3.6.1), checked by SHA-256, its images by digest, without Dex, notifications or the ApplicationSet controller. Its state stays in `.kind/gitops/`. The script then creates the namespaces and the Secrets with `scripts/cluster.sh prepare`, never through Terraform, applies the root application at `GITOPS_REVISION` (default `main`), waits for every application to be synced and healthy, and creates the first owner (`cluster.sh owner`). `cluster.sh` takes `CLUSTER`, `STATE` and `URL` from the environment for this.

### 463. The applications

`deploy/` is a chart that the root application renders into twelve Argo CD applications in sync waves: Kyverno; its policies and the network policies; Falco, `charts/observability-config` and the observability Role; the Collector, Tempo, Prometheus, Grafana and PostgreSQL; then SentinelCore, with the signed images of `deploy/images.yaml`. External charts come from their OCI registries by digest (`deploy/values.yaml`), with the values files `make up` uses at the same revision. Sync is automated with prune and self-heal. `charts/observability-config` holds the SLO rules and the dashboards as ConfigMaps, through links to their files, for both paths; Prometheus mounts the rules and its config reloader, now on, picks up a change. `make deploy-pr` (`scripts/deploy-pr.sh`) checks a commit's images, writes their digests to `deploy/images.yaml` on a branch `deploy/<commit>` from `origin/main` in a worktree of its own, and opens the pull request.

### 464. What was found on kind

- Two kind clusters on one machine exceed Linux's default of 128 inotify instances: kube-proxy failed with "too many open files" and the second cluster had no Services. The limits are raised by `sysctl` (`docs/07-gitops.md`).
- Argo CD 3.6 accepts an OCI digest as the revision of a chart; Kyverno's and Grafana's OCI packages differ from the files `tools.sh` pins but render identical manifests.
- Argo CD no longer assesses a child Application's health, so the waves did not wait: its documented health check is restored in `gitops/argocd-values.yaml`.
- The backups' volume (E6) is Pending until its first backup, which Argo CD reads as Progressing forever: a health check for volumes treats Pending as healthy only for one annotated `sentinelcore/bound-on-first-use`.
- An application whose chart has delete hooks (Kyverno) waited forever to be deleted when its namespace was never created; `make gitops-down` deletes the cluster, not the applications.
- A failed Helm release left by a first attempt blocks `terraform apply` with "cannot re-use a name"; it has to be uninstalled once.
- Helm follows links inside a chart, and so does Argo CD's repo server, as long as they stay within the repository.

### 465. Local validation

- `make gitops-down`, then `make gitops-up` from scratch in 351 seconds, all thirteen applications synced and healthy; `make cluster-check CLUSTER=gitops` 48/48 (the 46 of `make up`'s cluster, plus an image of ours not signed by CI refused, and a change made by hand reverted). `make up` with the refactored script, then `make cluster-check` 46/46.
- Self-heal reverted the API's replicas within 2 seconds; a ConfigMap tracked by an application but absent from Git was pruned within 3 seconds.
- Mutations, each failing a check: the signature policy left out of the GitOps cluster; self-heal off for SentinelCore's application; Kyverno's wave after the applications (`make deploy-lint`).

### 466. The first deployment

- `make deploy-pr` failed on its first real run: it passed the revision to `scripts/verify-images.sh` in the environment, while the script reads it as its first argument. It now passes it as the argument. With that change, the images of `96d8b45eeabf` passed the signature, provenance and SBOM checks, and the script opened the deployment pull request (#108).
- Cluster CI on `main` failed once while installing Argo CD: ECR Public answered `429 Too Many Requests` for the Redis image, a limit on anonymous pulls shared by GitHub's runners. It passed when run again, then failed the same way on the deployment pull request. Redis now comes from `mirror.gcr.io`, Google's mirror of Docker Hub, under the same digest, so the image is byte for byte the same.

## Stage: CVE fixes of 2026-11-22

### 467. glibc

On 2026-11-22 `make scan-images` failed on the canary's pull request (#110) with two findings unrelated to it: CVE-2026-19499 and CVE-2026-5435, High, in libc6 and libc-bin 2.41-12+deb13u4 of the backend image. Debian fixed both in deb13u5, which no `python:3.12-slim` digest has yet: the newest is the one pinned. The runtime stage installs libc6 and libc-bin at deb13u5 beside zlib1g, as it did on 2026-11-18, to be removed once the base image's digest includes them. `make scan-images` then reports no open finding.

## Phase D1b: the API's canary

### 468. Argo Rollouts

- On the GitOps cluster the API is a `Rollout` of Argo Rollouts (v1.10.2, chart 2.43.12 by digest), whose controller is an application synced before the API. The chart renders the `Rollout` instead of the Deployment from the same pod template (`templates/_backend-pod.tpl`), so `make up` renders exactly what it did.
- Five replicas; steps of 20% and 60%, each followed by an analysis, then 100%. A Service `sentinelcore-backend-canary` reaches the new pods only.
- The controller holds none of the rights for service meshes or cloud load balancers, runs one replica and reaches only DNS, the Kubernetes API and Prometheus.

### 469. The analysis

- An `AnalysisTemplate` runs two things together: a Job that sends five requests a second to the new pods, and two Prometheus readings, the first after 90 seconds, then every 30 seconds, four in all: the new pods' share of 5xx and the number of requests they answered. A step fails above 1% or below 100 requests.
- The new pods are found by name, which holds the new version's pod-template hash. `make deploy-lint` checks that every selector of both queries has it.
- The traffic (`app/canary_traffic.py`) sends ingestion batches with a well-formed key that does not exist: one read of `api_keys`, then 401, and nothing written. It uses the standard library only and imports nothing of the application; the chart takes it through a link in `files/` into a ConfigMap, and the Job runs it with the backend image's Python and no Secret. Its first version ran as `python -m app.canary_traffic` from the image under test, which failed on the image deployed: that image predated the script.

### 470. What was found

- Prometheus never loaded a changed configuration on the GitOps cluster: its reloader got 403, because E4 had turned off the lifecycle API the reloader calls. It is on again, and `make cluster-check` now compares the scrape jobs Prometheus runs with its ConfigMap.
- The drill's metrics would have counted in the SLOs, which read `sentinelcore_http_requests_total` from every pod: its scrape job renames them `sentinelcore_drill_*`.
- `make gitops-up` waited for applications that were synced, not synced to the revision just applied: right after the root application moved to a branch, the others still reported the old commit as synced. It now waits for every application to report the target commit.
- Kyverno takes 17 to 28 seconds to admit a pod with a new signed image (signature, provenance and SBOM, online with Sigstore), against the webhook's 30 seconds, and keeps no result for this kind of policy. From inside the cluster, GitHub and Sigstore answered in about 0.3 seconds; each check takes about 5.5 seconds from the host too. Several pods at once time out and retry without end; `make gitops-up` restarts its admission controller once when it sees that.
- Argo CD deletes the Deployment as it creates the Rollout, so the API stops for some tens of seconds on that first sync.
- The first real canary of the API was stopped although the version was good: at its first reading, after 60 seconds, the new pod had answered 35 requests. The traffic Job starts only once Kyverno has checked its image (up to half a minute); the first reading now waits 90 seconds.
- In the next ones most of the synthetic requests reached the old pods. Argo Rollouts adds the new version's hash to the canary Service's selector; a selector is replaced whole on apply, so each self-heal of Argo CD removed it and the Service reached every pod. The drill, which Argo CD does not manage, never showed it. Argo CD now ignores that key of the selector (`ignoreDifferences` with `RespectIgnoreDifferences`), and `make cluster-check` checks that the canary Service selects the current version and that the application is synced. With it, the 20% step counted 354 to 646 requests on the new pod instead of 106 to 159.
- Tempo was killed for memory (256 MiB) during a `make cluster-check` that followed canaries: every synthetic request is traced, with its SQL. It has 512 MiB now. Leaving the canary Services' host out of tracing was considered and dropped: nginx passes the client's `Host`, so anyone could have used it to keep requests out of the traces.

### 471. Local validation

- `make cluster-check CLUSTER=gitops`: 65 of 65, the canary drill included (a harmless change promoted, a version answering 500 stopped with the previous one kept, the real Service untouched, nothing written, nothing left behind); the canary adds about 7 minutes. Requests are still traced in Tempo after it.
- Real canaries of the API on the GitOps cluster, from a harmless change pushed to the branch: after the fixes above, both steps passed (0% of 5xx; 354 to 646 requests on the new pod at 20%, 781 to 973 at 60%) and the version was promoted in about 7.5 minutes. The first one, before them, was stopped and the stable version kept, as a failed analysis should.
- `make verify` 15/15 (pytest 806, vitest 259).
- Mutations, each failing a check: the error threshold raised to 110% (the drill's broken version is not stopped); the minimum of requests removed, and the error query reading every pod (`make deploy-lint`); Argo Rollouts synced after the API (`make deploy-lint`); the traffic sent to the sign-in route (`tests/test_canary_traffic.py`).

## Phase D1c: previews of pull requests

### 472. Images and admission

- A pull request of this repository labelled `preview` gets its images from a new workflow, `preview-images.yml`: built from the pull request's head commit, scanned with the same gate as `main`, published to GHCR as `pr-<head commit>`, signed with cosign and attested (SLSA provenance and the SBOM). It runs whatever the pull request changes; forks and Dependabot get no token to publish or sign with.
- Kyverno has policies of its own for the namespaces labelled `sentinelcore/preview` (`kyverno/previews.yaml`): our images signed by `preview-images.yml` on a pull request or by `images-ci.yml` on `main`, the tag resolved to the digest it checked (`mutateDigest`), and `sentinelcore`'s pod rules, except that the Secrets' Job, under its own account, may mount a token. `sentinelcore` keeps accepting `main`'s signature only.

### 473. The applications

- Argo CD's ApplicationSet controller is on. Two ApplicationSets ask GitHub every five minutes, without a token, for the open pull requests labelled `preview`, and make two applications for each, in the namespace `preview-<n>`: its base from the revision the cluster reads (`charts/preview`: the namespace, its network policies, the Job that creates its Secrets; and `charts/postgresql` with a database named `sentinelcore_demo`), and the application from the pull request's head commit (`charts/sentinelcore` with `deploy/preview.yaml`: one API pod, no canary, no traces, no Falco token, no NodePort, and a Job that creates the first owner after each sync).
- Each has an Argo CD project: the base may create a namespace, the pull request's application nothing outside its namespace, nor network policies, roles or quotas in it.
- The Secrets' Job (`backend/app/preview_secrets.py`, from a ConfigMap on `main`'s backend image) creates the four Secrets once through the Kubernetes API, changes nothing once they exist, and stops if only some exist. Its account may only get and create Secrets in its namespace.
- `make preview PR=<n>` waits for both applications, writes the owner's password to `.kind/gitops/preview-<n>.txt` and forwards 127.0.0.1:8090 to the console; `SEED=1` first runs the demo's simulator through port-forwards, with a new mode `--forwarded-for` that names each attacker's address in `X-Forwarded-For`, which a preview's API trusts from `127.0.0.1`.
- `make gitops-up` waits for every application except the previews, which follow pull requests rather than the commit it deploys.

### 474. What was found

- Kyverno 1.19 refuses an attestor with several identities ("multiple identities are not supported at this time") and reported it as an unsigned image: the two identities are one regular expression.
- A `ValidatingPolicy` is applied by default to the Deployments and Jobs that make pods as well, where a pull request's image is still a tag, before the signature policy resolves it in the pod: the preview pod rules apply to pods only.
- Argo CD reports an application healthy while its PostSync hook still runs: the drill waits for the owner's Job. Deleting the applications while that hook ran left the namespace stuck behind the hook's finalizer.
- `kubectl create job --from=` accepts a CronJob only: the drill copies the Secrets' Job with `jq` to run it again.
- A newer push cancelled the images' run of the commit before it between signing and attesting: Kyverno rightly refused those images, and Argo CD kept retrying that commit's sync instead of moving to the next. Runs are no longer cancelled.
- A preview without its own network policies still could not reach `sentinelcore`'s API, whose ingress refuses it, but reached `sentinelcore`'s console, open to any source, and the internet. The drill now checks the console, so that mutation is caught.

### 475. Local validation

- `make verify`: 15 checks; pytest 814, vitest 259; pyright's one error in the new test was fixed after the run and checked alone (0 errors).
- `make cluster-check CLUSTER=gitops` on the GitOps cluster reading the branch: 86 of 86, the preview drill included.
- On pull request #112, labelled `preview`: its images were published and signed by `preview-images.yml`, and its pods ran them by digest; `make preview PR=112 SEED=1` loaded the demo (58 people, 4,823 sign-ins, 18 alerts, from 1,608 addresses) and the owner signed in through the console; an image of the pull request was refused in `sentinelcore` and admitted in its preview; when the pull request was merged, both applications and the namespace were deleted.
- Mutations, each caught: the pull request's identity added to `sentinelcore`'s signature policy (`make deploy-lint`); the Secrets' Job replacing existing Secrets (3 pytest tests); a preview without its network policies (it reached `sentinelcore`'s console and the internet); the namespace not a resource of the application (it stayed after the applications were deleted).

## Phase F2: runbooks and an incident drill

### 476. Runbooks

- `docs/runbooks/` holds one runbook per alert: the four Prometheus alerts, whose `runbook_url` now points there, and the three types of Falco alerts. Each says what the alert means, its impact, the first checks with their commands, how to stop the damage, how to know it is over, when to escalate. `docs/05` keeps one line per alert and a link.
- `make deploy-lint` requires every alert's `runbook_url` to name a file in `docs/runbooks/`.

### 477. The incident drill

- `make incident` (`scripts/incident.sh`) runs on the `make up` cluster only, and refuses another kubeconfig or the GitOps cluster. It starts the incident and nothing more: `python -m simulator.incident` creates an organization of its own, "Northwind (incident drill)", with fourteen members invited, then tries one wrong password on twelve of them from one address, above the spray rule's ten accounts and under the address's twenty failures; then a shell with a terminal runs `id` and `hostname` in a running API container. Each step prints its time.
- The response is by hand, with the runbooks; [`docs/postmortems/2026-11-22-spray-and-shell.md`](postmortems/2026-11-22-spray-and-shell.md) is the first run's blameless postmortem.

### 478. What was found

- **Falco reported no shell in the API's containers**, about 23 hours old, while it reported one in a new probe pod and in the API pod that replaced the old one; restarting Falco restored it. The cause is not known. `make cluster-check` opens its shell in a new pod each run, so it never saw this. The runbooks now say how to tell this blind spot from an outage, and T-76 records it.
- The spray rule needs ten accounts (`DETECTION_SPRAY_MIN_ACCOUNTS`), not the eight first planned, so the drill sprays twelve.
- `kubectl logs -l <selector>` shows only the last ten lines of each pod: the runbooks read Falco's log as `ds/falco` instead.
- A `make up` cluster installed before D1b's Prometheus lifecycle API could not reload its rules (403 to the config reloader) until Prometheus was restarted; a new `make up` has the flag.
- An in-process test of the spray needs a client with an address: the rule skips events with none, and the test client's default host is not one.

### 479. Local validation

- `pytest tests/test_incident.py`: 3 passed.
- `make incident` on the `make up` cluster: the spray alert 0.1 s after the tenth account; the shell, see 478. The response took 4 minutes 55 seconds, from its first command (16:31:55) to `make cluster-check`'s 46 of 46.
- Runbooks: every command run on the `make up` cluster; two that failed were fixed (`audit_logs` has `created_at`, not `occurred_at`; Falco's log through its DaemonSet). `SentinelCoreApiDown` fired for real: API scaled to zero at 16:37:01, pending at 16:37:31, firing at 16:39:31, gone 35 seconds after the runbook's fix. A sensitive read and a shell sent over the network, in a temporary namespace whose pod ran as root, each reached the console within the same second.
- `make verify`: 15 of 15 (pytest 817, vitest 259).

## Stage: CVE fixes of 2026-11-26

### 480. libexpat

On 2026-11-26 Images CI failed on `main` after #117, a change unrelated to the images: the console's build stopped at `apk add`, because Alpine 3.24 replaced libexpat 2.10.0-r0 with 2.11.0-r0 and keeps only the newest build, so the pinned version could no longer be installed. The pin is now 2.11.0-r0, which still includes the fixes for the four CVEs it was added for. `make scan-images` then builds both images and reports no open finding.

## Stage: CVE fixes of 2026-12-03

### 481. libcrypto3, libssl3, libxml2, busybox and cross-spawn

Since 2026-11-30 Images CI has failed on `main` and on every Dependabot pull request. The published console image had six new high findings in libxml2 2.13.9-r3, and new builds stopped at `apk add`, because Alpine 3.24 had replaced libcrypto3 and libssl3 3.5.9-r1 with 3.5.10-r0 and libxml2 2.13.9-r3 with 2.13.9-r5. The pins now name those versions, and busybox, busybox-binsh and ssl_client are pinned to 1.37.0-r32 for a new high finding (CVE-2026-140044). `npm audit` also reported a critical advisory in cross-spawn 7.0.6 (GHSA-ghv9-86vm-4v8m, Windows only, development dependency); `npm audit fix` moved it to 7.1.2 in the lockfile. `make scan-images` builds both images with no open finding, and `make verify` passes.

## Stage: CVE fixes of 2026-12-11

### 482. glibc and OpenSSL in the API image

After #120 Images CI failed on `main` again, this time on the API image: Debian 13 published libc6 and libc-bin 2.41-12+deb13u6 (CVE-2026-84243 and CVE-2026-136270) and OpenSSL 3.5.10-1~deb13u1 (nine high findings in libssl3t64, openssl and openssl-provider-legacy), and the pinned base image still had the older builds. The image now installs those versions next to the zlib1g pin, so Dependabot's newer Python digest (#130) is no longer needed for the fix. `make scan-images` reports no open finding and `make verify` passes.

## Stage: password change and reset links

### 483. Changing one's own password

- `POST /users/me/password` (`app/services/password_service.py:change_password`) needs the current password. A wrong one is recorded as a failed sign-in for the email (`LOGIN_FAILED` in the audit log and as a security event), so it counts towards the email's lockout and the spray rules like a wrong password at sign-in; the attempt that reaches the limit locks the email and answers `429`. A locked email is refused before the password is checked.
- On success the new password is hashed, every session but the current one is revoked, and `PASSWORD_CHANGED` is recorded. The new password follows the sign-up policy and must differ from the current one.

### 484. Reset links made by an operator

- `POST /admin/users/{id}/password-reset` (admin, owner) makes a token `scr_<prefix>_<secret>` with `app/core/secret_tokens.py`, like invitations: only a SHA-256 hash is stored, in the new table `password_resets` (organization column, RLS policy `organization_boundary`, grants for `sentinelcore_app`). A partial unique index allows one open link per account; a new link revokes the open one. It requires a reason and records `PASSWORD_RESET_CREATED` (warn).
- Who may make one follows the other account actions (`may_reset_password`): nobody for themselves or the owner, only the owner for an admin, an analyst never. At use, `find_open_password_reset` checks again that the author still may, and that the account is active and its organization not suspended; any failure answers the same `404`.
- `POST /auth/password-resets/preview` and `/accept` are public. Accepting sets the password, marks the link used, revokes every session of the account and records `PASSWORD_RESET`.
- `python -m app.cli reset-password --email` sets any account's password from the server, the owner's included, for when no operator can sign in. The password comes from a prompt or `SENTINELCORE_NEW_PASSWORD`, is checked by the same policy and is never printed.
- Migration `7c2e5b9d41a8` adds the three event types to both enums and the table. Its downgrade refuses to run while audit rows of the new types exist, since deleting them would break the sealed audit chain; otherwise it drops the table and recreates both enum types.

### 485. What was found

- The audit chain's migration test kept a read transaction open while it downgraded: dropping `password_resets` locks the tables its foreign keys point to (`organizations`, `users`), so the downgrade waited for the test and the test for the downgrade. The test now ends its transaction first. Earlier downgrades on that path had no foreign keys to those tables.
- Gitleaks took a fake reset token in a frontend test for a real key; the test builds it from a repeated word, as the other tests do.

### 486. Local validation

- `make verify`: 15 of 15 (pytest 849, vitest 271).
- Migration up, `alembic check`, down and up on a temporary database.
- Mutations, each caught by `tests/test_passwords.py`: wrong current passwords never locking the email; the other sessions kept after a change; a used link accepted again; the author's right not checked again at use.

## Stage: second factor (TOTP)

### 487. The codes and the secrets

- `app/core/totp.py` computes the codes of RFC 6238 with the standard library (HMAC-SHA1, six digits, 30 seconds) and is tested on the RFC's own vectors. `matching_step` accepts one step early or late, refuses a step already used or older, and compares every code in constant time.
- `app/core/encryption.py` encrypts each secret with AES-256-GCM under `MFA_ENCRYPTION_KEY`, a new required setting that must differ from `SECRET_KEY` and `AUDIT_CHAIN_KEY`. The account's id is authenticated with it, so a secret copied to another row does not decrypt. This is what the new dependency `cryptography` is for: the standard library has no authenticated encryption. The key cannot be rotated.
- Migration `b3f1c08e7d25` adds `users.mfa_secret` and `users.mfa_last_step`, the tables `mfa_challenges` and `mfa_recovery_codes` (organization column, `organization_boundary` policy, grants for `sentinelcore_app`) and the event types. As with password resets, its downgrade refuses to run while sealed audit rows of the new types exist.

### 488. Signing in in two steps

- After the right password, `POST /auth/login` and `POST /auth/session` answer `200` with a challenge when the account has a second factor or its role must have one (`mfa_service.MFA_ROLES`: owner, admin, security analyst). The challenge token `smc_<prefix>_<secret>` is stored as a hash, lasts five minutes, allows five wrong codes and works once. No session exists and no `LOGIN_SUCCESS` is recorded yet.
- `POST /auth/mfa` takes the token and a code, or a recovery code, and opens the session the first step asked for: a cookie for the browser, a token for an API client. A privileged account with no second factor gets the new secret with its challenge and sets it up in this step; the answer then holds its ten recovery codes.
- `POST /auth/token`, the OAuth2 form Swagger uses, has no second step and answers `403` for these accounts.
- A wrong code records `MFA_CODE_FAILED`, counts toward the email's lockout together with wrong passwords, and spends the address's limit. A right password alone does not reset that count. Every check locks the account's row, so two requests cannot use one code.
- An account promoted from `user` to a privileged role is signed out, so its next sign-in sets the second factor up. Closing an account's sessions also drops its half-finished sign-ins.

### 489. Managing it

- `GET /users/me/mfa`, and `POST` on `enroll`, `confirm`, `recovery-codes` and `disable`: turning it on needs the password; new recovery codes and turning it off need the password and a code; a privileged role cannot turn it off.
- `POST /admin/users/{id}/mfa-reset` removes a lost second factor, with a reason and the hierarchy of the other account actions, and signs the account out. `python -m app.cli reset-mfa --email` does it from the server, the owner's included.

### 490. Two detection rules

- `mfa_code_failures_detected` (incident, T1110.001): three wrong codes for one account in 15 minutes. T1111 was considered and left out: it is about intercepting codes, not guessing them.
- `mfa_reset_detected` (warn, T1556.006): an account's second factor removed by someone else.
- The simulator plays five attacks for each; `docs/evaluation/report.md` was generated again: 40 of 40 attacks detected, the same 3 false positives.

### 491. The tools that sign in

- The simulator, `make demo` and `make screenshots` compute their own codes. The demo writes each account's `otpauth://` address next to its password, and `make demo-code [ACCOUNT=acme-admin]` prints the current code. `python -m simulator` sets the owner's second factor up only with `--enroll-owner`; `make incident` asks for a code.
- `make up`, `make gitops-up` and the previews generate `MFA_ENCRYPTION_KEY` as they do `AUDIT_CHAIN_KEY`; a cluster from before gets it added to its Secret. `make cluster-check` reads the sender's address from the sign-in limit's table, since its sign-in now stops at the second step.
- In the tests no role must have a second factor unless a test is marked `enforces_mfa`: a code works once in 30 seconds, and most tests sign in as an operator to check something else.

### 492. Image pins of 2026-12-18

Images CI failed on `main` again: Alpine 3.24 replaced busybox 1.37.0-r32 with r35, so `apk add` stopped, and Debian published login.defs and passwd 1:4.17.5-0+deb13u1 for CVE-2026-150246. Both Dockerfiles pin the new versions. `npm audit fix` also moved semver 6.3.1 to 6.3.2 (GHSA-rfgr-cjwv-66j6, development only).

### 493. What was found

- The migration test in `test_audit_chain.py` recreates the enum types under pooled connections whose prepared statements still expect the old ones, so a later test could fail with "cached plan must not change result type", depending on the order. The test now drops the pool.

### 494. Local validation

- pytest 917, vitest 282; Ruff, Bandit, Pyright, the lockfile, the migration up, `alembic check`, down and up, `deploy-lint`, `make scan` and Gitleaks pass; `make scan-images`: 0 open.
- Mutations, each caught by `tests/test_mfa.py`: a wider window; a replayed code; a session before the code; wrong codes not counted; a privileged role without a second factor; a recovery code used twice; turning it off without a code; no limit per challenge; a reset that keeps the sessions.
- The cluster scripts' changes were linted, not run on a cluster.
