
---

# GitHub Repository Crawler

This project is a **GitHub repository crawler** that collects repository metadata (name, stars, owner, creation date, updates, etc.) using the **GitHub GraphQL API** and stores it into a **PostgreSQL database**.

It is designed with **scalability, resilience, and schema evolution** in mind.

---

## Tools & Techniques

* **Python** → Core programming language
* **GitHub GraphQL API** → Efficient metadata retrieval
* **PostgreSQL** → Relational database for structured storage
* **Psycopg2** → PostgreSQL driver for Python
* **Requests** → Handle HTTP requests to GitHub’s API
* **Retry + Backoff** → Handle rate limits & network errors gracefully
* **Pagination with cursors** → Ensure no data is skipped
* **Docker + Docker Compose** → Containerized environment for easy deployment

---

## File Structure

```
.
├── main.py              # Entry point: fetch repos + insert into DB
├── github_api.py        # GitHub API fetcher (GraphQL, pagination, retries)
├── database.py          # PostgreSQL database logic (tables, inserts, updates)
├── config.py            # DB configuration (host, user, password, etc.)
├── repos.json           # Temporary storage of repositories (before DB insert)
├── requirements.txt     # Python dependencies
├── Dockerfile           # Build the app container
├── docker-compose.yml   # App + PostgreSQL service setup
└── README.md            # Documentation
```

---

## Tackling API Rate Limits

The GitHub GraphQL API enforces strict rate limits. This crawler tackles them using:

1. **Exponential Backoff**

   * Retries failed requests after increasing wait times (`10s, 20s, 30s...`)

2. **Pagination with Cursors**

   * Uses `endCursor` from API responses to resume fetching without missing data

3. **Max Repos Cap**

   * Stops fetching when `max_repos` is reached (default: 100,000)

4. **Dimensions**

   * We split repository queries across multiple dimensions — language, stars, and created date ranges to avoid missing repositories and ensure more granular fetching.

---

## Database Schema

Currently, we only store **repositories** in a single table:

```sql
CREATE TABLE IF NOT EXISTS stars (
    name VARCHAR(800) PRIMARY KEY,
    stargazer_count INT,
    url VARCHAR(300),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    owner VARCHAR(100)
);
```

* **Upserts** ensure that if a repo already exists, its metadata (stars, updated\_at, etc.) is refreshed.
* This prevents duplication and allows **incremental updates**.

---

## Schema Evolution

To extend functionality, the schema can evolve into multiple tables:

* **Repositories** → basic repo metadata
* **Issues** → `issue_id, repo_id, title, body, created_at, updated_at`
* **Pull Requests** → `pr_id, repo_id, title, state, created_at, merged_at`
* **Commits** → `commit_id, pr_id, author, message, created_at`
* **Comments** → `comment_id, entity_type, entity_id, author, body, created_at`
* **Reviews** → `review_id, pr_id, state, author, created_at`
* **CI Checks** → `check_id, pr_id, status, conclusion, created_at`

### Efficient Updates

* Use **`ON CONFLICT DO UPDATE` (upserts)** for changing data (stars, comments, CI status).
* Maintain a `last_fetched_at` column per entity to allow **incremental crawling**.
* Use **indexes on repo\_id, pr\_id, issue\_id** for fast lookups.

---

## Scaling Beyond 100,000 Repositories

If scaling up to **500 million repositories**, key architectural changes are needed:

### 1. Infrastructure

* Use **distributed databases** (BigQuery, Snowflake, or sharded PostgreSQL).
* Introduce **orchestration frameworks** (Airflow, Prefect, Dagster) for task scheduling.

### 2. API Management

* Use **multiple API tokens** (from organization/team members).
* Implement **token rotation** to distribute load.
* Prioritize popular repositories for deep metadata collection.

### 3. Data Pipeline

* Stream new events using **Kafka / AWS Kinesis**.
* Store raw API responses in **S3/Google Cloud Storage** (data lake).
* Use **ETL pipelines** to transform raw JSON into relational tables.

### 4. Database Optimization

* Partition tables by **time (created\_at)** or **repo\_id ranges**.
* Use **columnar formats** (Parquet/ORC) for analytics queries.
* Add **materialized views** for stars over time, issue activity, PR stats.

---

## What I Would Do Differently for 500M Repositories

* Use a **hybrid approach**:

  * Store raw GitHub API dumps in a **data lake** (cheap, scalable).
  * Store structured data (stars, PRs, issues) in **PostgreSQL / distributed SQL**.
* Add **caching** to avoid fetching unchanged repositories repeatedly.
* Integrate with **monitoring (Grafana, Prometheus)** to track API usage & progress.
* Parallelize crawling with **workers + queues** (Celery, Kafka).

---

## Setup

1. Clone repo and create `.env` file:

```bash
G_TOKEN=your_personal_access_token
```

2. Start with Docker Compose:

```bash
docker-compose up --build
```

