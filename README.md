# AI-Powered Customer Support & Resolution Platform

An AI-powered customer support platform built with Python and FastAPI. It provides ticket management, order lookup, refund workflows, draft response generation, human escalation, authentication, and audit logging.

## Project Overview

The platform is being developed in multiple stages. Each stage builds on the previous implementation.

Current implementation includes:

- Customer ticket creation and management
- Order lookup and validation
- PostgreSQL database integration
- SQLAlchemy ORM models
- Alembic database migrations
- Policy-based refund eligibility checks
- Refund proposal and approval workflows
- Database-backed refund idempotency
- Transactional refund audit logging
- Ticket priority and SLA calculation
- Duplicate ticket detection
- Customer data privacy masking
- Sentiment analysis
- Draft response generation workflow
- Ticket escalation
- Draft feedback collection
- Role-based authentication and authorization
- JWT access tokens
- Request ID middleware and structured logging
- Automated tests and GitHub Actions CI

## Tech Stack

- Python 3.10+
- FastAPI
- Pydantic
- PostgreSQL
- SQLAlchemy
- Alembic
- Psycopg 3
- PyJWT
- pwdlib with Argon2
- python-dotenv
- Pytest
- Ruff
- HTTPX
- GitHub Actions

## Project Structure

```text
support-platform/
│
├── app/
│   ├── routes/
│   ├── auth.py
│   ├── dependencies.py
│   ├── middleware.py
│   ├── refund_storage.py
│   ├── schemas.py
│   ├── storage.py
│   └── users.py
│
├── core/
│   ├── models.py
│   └── validators.py
│
├── database/
│   ├── base.py
│   ├── connection.py
│   ├── models.py
│   └── seed.py
│
├── alembic/
│   └── versions/
│
├── services/
├── search/
├── agents/
├── mcp_server/
├── spark_jobs/
├── ui/
│
├── data/
│   ├── policies/
│   └── tickets/
│
├── tests/
├── eval/
├── docs/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── .env.example
├── .gitignore
├── alembic.ini
├── CHANGELOG.md
├── README.md
└── requirements.txt
```

## Prerequisites

Install the following:

- Python 3.10 or newer
- Git
- pip
- PostgreSQL 14 or newer

PostgreSQL must be running locally before starting the application.

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/grathod-deqode/support-platform.git
cd support-platform
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

Linux / macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a local environment file:

```bash
cp .env.example .env
```

Configure the following variables in `.env`:

```dotenv
JWT_SECRET_KEY=replace-this-with-a-secure-secret
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

DATABASE_URL=postgresql+psycopg://postgres:your_url_encoded_password@localhost:5432/support_platform_db
TEST_DATABASE_URL=postgresql+psycopg://postgres:your_url_encoded_password@localhost:5432/support_platform_test_db
```

Use your local PostgreSQL password. URL-encode special characters in the password.

Generate a secure JWT secret instead of using the example placeholder.

Do not commit `.env` or expose database credentials and JWT secrets.

### 6. Create PostgreSQL databases

Connect to PostgreSQL:

```bash
psql -h localhost -U postgres -d postgres
```

Create the development and test databases:

```sql
CREATE DATABASE support_platform_db OWNER postgres;
CREATE DATABASE support_platform_test_db OWNER postgres;
```

Exit PostgreSQL:

```sql
\q
```

If the databases already exist, do not create them again.

### 7. Run database migrations

Apply migrations to the development database:

```bash
alembic upgrade head
```

Apply migrations to the test database:

```bash
python -c "import os; from dotenv import load_dotenv; load_dotenv(); os.environ['DATABASE_URL'] = os.environ['TEST_DATABASE_URL']; from alembic.config import Config; from alembic import command; command.upgrade(Config('alembic.ini'), 'head')"
```

Check the current migration:

```bash
alembic current
```

Check whether ORM models and database schema are synchronized:

```bash
alembic check
```

Expected result:

```text
No new upgrade operations detected.
```

### 8. Insert sample order data

Run:

```bash
python -m database.seed
```

The seed script inserts sample order `4512` if it does not already exist.

Expected output:

```text
Sample order 4512 inserted successfully
```

If the sample order already exists:

```text
Sample order 4512 already exists
```

## Run the Application

Start the FastAPI development server:

```bash
uvicorn app.main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

Health endpoint:

```text
http://127.0.0.1:8000/health
```

## Authentication

The application uses JWT-based authentication.

Supported roles:

- customer
- agent
- approver
- admin

Authentication endpoint:

```text
POST /auth/login
```

Current user endpoint:

```text
GET /auth/me
```

Protected endpoints require a bearer access token:

```text
Authorization: Bearer <access_token>
```

Passwords are hashed using Argon2.

The current user accounts are development/demo accounts. Replace the demo user setup with a secure user database before production deployment.

## API Endpoints

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | User login |
| GET | `/auth/me` | Get current user |
| GET | `/auth/agent-dashboard` | Agent dashboard |

### Tickets

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/tickets` | Create a ticket |
| GET | `/tickets` | List tickets |
| GET | `/tickets/{ticket_id}` | Get ticket details |
| PATCH | `/tickets/{ticket_id}` | Update ticket |
| POST | `/tickets/{ticket_id}/draft` | Create a draft job |
| POST | `/tickets/{ticket_id}/escalate` | Escalate a ticket |

### Orders and Refunds

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/orders/{order_id}` | Get order details |
| POST | `/refunds/check` | Check refund eligibility |
| POST | `/refunds/proposals` | Create refund proposal |
| POST | `/refunds/proposals/{proposal_id}/decision` | Approve or reject proposal |

### Draft Feedback and Audit

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/drafts/{job_id}` | Get draft job status |
| POST | `/drafts/{job_id}/feedback` | Submit draft feedback |
| GET | `/audit` | View audit logs |

## Database Integration

PostgreSQL is integrated using SQLAlchemy ORM.

Current database-backed functionality:

- Order lookup
- Refund proposal creation
- Refund proposal approval and rejection
- Refund proposal idempotency records
- Refund-related audit logs
- Database-generated refund proposal IDs

Database connection and session management are implemented in:

```text
database/connection.py
```

ORM models are defined in:

```text
database/models.py
```

### Database Migrations

Alembic manages database schema changes.

Create a new migration after changing ORM models:

```bash
alembic revision --autogenerate -m "describe database change"
```

Review the generated migration before applying it.

Apply migrations:

```bash
alembic upgrade head
```

Rollback one migration:

```bash
alembic downgrade -1
```

## Idempotency

Resource-creating endpoints use an `Idempotency-Key` request header.

Example:

```text
Idempotency-Key: unique-request-123
```

For refund proposals, idempotency records are stored in PostgreSQL.

- Repeating the same key with the same payload returns the existing proposal.
- Reusing the same key with a different payload returns a conflict response.
- A unique database constraint protects the idempotency key combination.

## Request Tracking and Logging

The application generates a unique request ID for each HTTP request.

- Request ID is returned in the `X-Request-ID` response header.
- Request completion logs include request ID, HTTP method, path, status code, and duration.
- Structured JSON logging is used.

## Testing

The test suite uses the dedicated PostgreSQL test database configured through `TEST_DATABASE_URL`.

Apply migrations to the test database before running tests.

Run the complete test suite:

```bash
python -m pytest -v
```

Run a specific test file:

```bash
python -m pytest tests/test_tickets_api.py -v
```

## Code Quality Checks

Check linting:

```bash
ruff check .
```

Check formatting:

```bash
ruff format --check .
```

Format code:

```bash
ruff format .
```

## Sample Data and Policies

Sample customer tickets:

```text
data/tickets/sample_tickets.json
```

Business policy files:

```text
data/policies/
```

Sample order data can be inserted using:

```bash
python -m database.seed
```

## CI/CD

GitHub Actions runs automated checks on pushes and pull requests targeting the `main` branch.

CI checks include:

- Python dependency installation
- PostgreSQL service startup
- Database migrations
- Ruff formatting validation
- Ruff lint validation
- Pytest test execution

## Development Workflow

1. Create an issue.
2. Create a feature branch.
3. Implement the required functionality.
4. Run automated tests.
5. Run Ruff checks.
6. Create a Pull Request.
7. Review and merge into `main`.
8. Create a Git tag for the completed stage.

## Current Project Status

### Stage 0 — Project Setup and Foundation

Completed.

### Stage 1 — Python Business Logic

Completed.

Includes data models, privacy filtering, refund rules, SLA calculation, repeat detection, and sentiment analysis.

### Stage 2 — FastAPI Backend

Completed with PostgreSQL integration.

Includes:

- REST API endpoints
- JWT authentication
- Role-based access control
- Ticket and refund workflows
- PostgreSQL integration for orders and refunds
- SQLAlchemy ORM models
- Alembic migrations
- Database-backed refund idempotency
- Transactional refund audit logging
- Draft generation workflow
- Escalation and feedback
- Request tracking
- Audit logging
- Automated tests and GitHub Actions CI

## Current Limitations

- Ticket, draft, feedback, and escalation data still use in-memory storage and are lost when the application restarts.
- Order and refund-related functionality uses PostgreSQL, but the entire application has not yet been migrated to database-backed persistence.
- BackgroundTasks are used for draft jobs; they do not provide durable job execution or automatic retries.
- Demo users are defined in application code.
- Refund approval records a decision but does not execute a real payment or refund.
- The current draft generation workflow is not yet a production LLM integration.
- The application is an MVP and requires additional production security, monitoring, and deployment work before production use.
