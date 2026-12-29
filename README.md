# AI-Powered Customer Support & Resolution Platform

An AI-powered customer support platform designed to process customer tickets, understand customer issues, apply business policies, and support resolution workflows.

## Project Overview

This project aims to build a customer support and resolution system using Python, FastAPI, PySpark, and Generative AI.

The platform will support:

- Customer ticket processing
- Order and refund validation
- Policy-based resolution
- Ticket priority and SLA management
- AI-assisted customer support
- Human escalation for complex cases
- Data processing and analytics

## Tech Stack

- Python
- FastAPI
- PySpark
- PostgreSQL
- Redis
- Generative AI / LLM
- Pytest
- GitHub Actions

## Project Structure

```text
support-platform/
│
├── app/
├── core/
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

Install the following before starting:

- Python 3.11
- Git
- pip

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/grathod-deqode/support-platform.git
cd support-platform
```

### 2. Create virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate virtual environment

Linux / macOS:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run Tests

```bash
python -m pytest -v
```

## Code Quality Checks

Format code:

```bash
ruff format .
```

Check formatting:

```bash
ruff format --check .
```

Check code quality:

```bash
ruff check .
```

## Sample Data

Sample customer tickets are available in:

```text
data/tickets/sample_tickets.json
```

Business policy files are available in:

```text
data/policies/
```

## CI/CD

GitHub Actions automatically runs the following checks on pushes and pull requests targeting the `main` branch:

- Python dependency installation
- Ruff formatting check
- Ruff lint check
- Pytest test execution

## Development Workflow

1. Create an issue.
2. Create a feature branch.
3. Implement the changes.
4. Run tests and quality checks.
5. Create a Pull Request.
6. Review and merge into `main`.

## Project Status

Current phase: Stage 0 — Project Setup and Foundation.

The initial stage focuses on project structure, validation, sample data, automated tests, and CI configuration.

Future stages will introduce business logic, APIs, data pipelines, AI agents, and customer support workflows.