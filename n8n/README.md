# n8n Workflows

Export and import these workflows into your n8n instance.

## publish-post.json

Auto-publishes scheduled BrandFlow posts.

### Required n8n environment variables

| Variable | Description |
|----------|-------------|
| `FLASK_API_URL` | Base URL of the Flask API (e.g. `http://host.docker.internal:5000`) |
| `N8N_SHARED_SECRET` | Must match `N8N_SHARED_SECRET` in `api/.env` |
| `DEMO_PUBLISH_WEBHOOK` | Safe demo publish target (webhook.site, Telegram bot, etc.) |

### Flows

1. **Cron poll** — every minute fetches due posts from `GET /api/n8n/due-posts`, publishes each, callbacks `PATCH /api/n8n/posts/:id/status`
2. **Webhook push** — receives `POST /webhook/publish-post` from Flask dispatch (live demo)

Import via n8n UI: **Workflows → Import from File** → select `workflows/publish-post.json` → Activate.
