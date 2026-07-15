# BrandFlow API

Flask REST API for the AI Content & Social Media Generator. Powers content generation (Claude AI), review workflows, scheduling, and n8n auto-publishing.

## Prerequisites

- Python 3.12+
- MySQL 8+
- (Optional) Anthropic API key for live Claude generation
- (Optional) n8n instance for auto-publishing

## Setup

### 1. Create virtual environment

```bash
cd api
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your MySQL credentials and secrets:

```
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_NAME=brandflow
JWT_SECRET_KEY=your-long-random-secret
N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/publish-post
N8N_SHARED_SECRET=your-n8n-shared-secret
```

Leave `ANTHROPIC_API_KEY` empty to use offline mock generation (safe for demos).

### 4. Create database

```sql
CREATE DATABASE brandflow CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. Seed demo data

```bash
python seed.py
```

This creates:

- **Admin:** `admin@contentgen.test` / `Admin123`
- **Priya (creator):** `priya@contentgen.test` / `ChangeMe123`
- **Kevin (creator):** `kevin@contentgen.test` / `ChangeMe123`
- Platform catalog, brand profiles, a completed content request with 3 variants, and a queued scheduled post

### 6. Run the API

```bash
python run.py
```

API runs at `http://127.0.0.1:5000`.

Production:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 "run:app"
```

## n8n Integration

1. Start n8n: `docker run -p 5678:5678 n8nio/n8n`
2. Import the workflow from `n8n/workflows/publish-post.json`
3. Set workflow variables to match `N8N_WEBHOOK_URL` and `N8N_SHARED_SECRET`
4. The n8n agent polls `GET /api/n8n/due-posts` or receives push from `POST /api/scheduled-posts/:id/dispatch`
5. Callback: `PATCH /api/n8n/posts/:id/status` with header `X-N8N-TOKEN: {N8N_SHARED_SECRET}`

## Key Endpoints

| Area | Prefix |
|------|--------|
| Auth | `/api/auth` |
| Users | `/api/users` |
| Platforms | `/api/platforms` |
| Brand Profiles | `/api/brand-profiles` |
| Campaigns | `/api/campaigns` |
| Generate | `/api/generate` |
| Content Requests | `/api/content-requests` |
| Content Items | `/api/content-items` |
| Scheduled Posts | `/api/scheduled-posts` |
| Tools | `/api/tools` |
| Dashboard | `/api/me/dashboard` |
| n8n Agent | `/api/n8n` |

## Demo Flow

1. Login as Priya → `POST /api/auth/login`
2. Generate content → `POST /api/generate`
3. Review variants → `GET /api/content-requests/:id`
4. Approve item → `PATCH /api/content-items/:id/approve`
5. Schedule → `POST /api/scheduled-posts`
6. Dispatch now → `POST /api/scheduled-posts/:id/dispatch`
7. n8n callback → `PATCH /api/n8n/posts/:id/status`
8. Download PDF → `GET /api/content-items/:id/pdf`

## Project Structure

```
api/
├── run.py
├── seed.py
├── requirements.txt
├── .env.example
└── app/
    ├── __init__.py          # App factory
    ├── config.py
    ├── extensions.py
    ├── utils.py
    ├── middleware.py
    ├── models/
    ├── controllers/
    ├── routes/
    ├── services/
    └── utils/
        ├── csv_utils.py
        └── pdf_utils.py
```
