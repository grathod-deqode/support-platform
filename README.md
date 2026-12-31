
# AI-Powered Customer Support & Resolution Platform

An AI-powered customer support platform built with Python and FastAPI. It provides ticket management, order lookup, refund workflows, draft response generation, human escalation, authentication, and audit logging.

## Project Overview

The platform is being developed in multiple stages. Each stage builds on the previous implementation.

Current implementation includes:

- Customer ticket creation and management
- Order lookup and validation
- Policy-based refund eligibility checks
- Refund proposal and approval workflows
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
- Audit logging
- Idempotency protection for resource creation
- Automated tests and CI checks

## Tech Stack

- Python 3.10+
- FastAPI
- Pydantic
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
│   ├── schemas.py
│   ├── storage.py
│   └── users.py
│
├── core/
│   ├── models.py
│   └── validators.py
│
├── services/
│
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
│
├── eval/
│   └── results/
│
├── docs/
│   └── decisions/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── README.md
└── requirements.txt
```

## Prerequisites

Install the following:

- Python 3.10 or newer
- Git
- pip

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

Set a secure JWT secret in `.env`.

Example configuration:

```dotenv
JWT_SECRET_KEY=replace-this-with-a-secure-secret
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Do not commit `.env` or expose your JWT secret.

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

## Idempotency

Resource-creating endpoints use an `Idempotency-Key` request header.

Example:

```text
Idempotency-Key: unique-request-123
```

This prevents duplicate resource creation when the same request is retried with the same key and payload.

Reusing the same key with a different request payload returns a conflict response.

## Request Tracking and Logging

The application generates a unique request ID for each HTTP request.

- Request ID is returned in the `X-Request-ID` response header.
- Request completion logs include request ID, HTTP method, path, status code, and duration.
- Structured JSON logging is used.

## Testing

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

## CI/CD

GitHub Actions runs automated checks on pushes and pull requests targeting the `main` branch.

CI checks include:

- Python dependency installation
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

Implementation and automated tests completed.

Includes:

- REST API endpoints
- JWT authentication
- Role-based access control
- Ticket and refund workflows
- Draft generation workflow
- Escalation and feedback
- Idempotency
- Request tracking
- Audit logging

### Future Development

Planned areas include:

- Persistent database integration
- Redis caching and rate limiting
- PySpark data processing
- AI/LLM-powered response generation
- AI agents and tool integrations
- Customer support UI
- Evaluation and monitoring

## Current Limitations

- Application data is stored in memory and is lost when the application restarts.
- BackgroundTasks are used for draft jobs; they do not provide durable job execution or automatic retries.
- Demo users are defined in application code.
- Refund approval records a decision but does not execute a real payment or refund.
- The current draft generation workflow is not yet a production LLM integration.
- The application is an MVP and requires persistent storage and additional production security before deployment.
