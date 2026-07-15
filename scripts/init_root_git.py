#!/usr/bin/env python3
"""Initialize root git repo with incremental commits matching project structure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (glob patterns relative to ROOT, commit message)
COMMITS = [
    (
        [
            "AI-Content-Generator-Project-Structure.md",
            ".gitignore",
            "README.md",
            "scripts/",
        ],
        "docs: add project specification and root documentation",
    ),
    (
        ["n8n/"],
        "feat: add n8n publish-post workflow with poll and webhook triggers",
    ),
    (
        [
            "api/requirements.txt",
            "api/.env.example",
            "api/.gitignore",
            "api/app/extensions.py",
            "api/app/config.py",
            "api/app/middleware.py",
            "api/app/utils/",
        ],
        "feat(api): add config, middleware, and shared utilities",
    ),
    (
        ["api/app/models/"],
        "feat(api): add SQLAlchemy models including content_items junction",
    ),
    (
        ["api/app/services/"],
        "feat(api): add Claude AI and n8n dispatch services",
    ),
    (
        ["api/app/controllers/"],
        "feat(api): add entity controllers with CSV and PDF export",
    ),
    (
        ["api/app/routes/"],
        "feat(api): register REST API blueprints",
    ),
    (
        [
            "api/app/__init__.py",
            "api/run.py",
            "api/seed.py",
            "api/README.md",
        ],
        "feat(api): add application factory, seed script, and run entrypoint",
    ),
    (
        [
            "client/package.json",
            "client/package-lock.json",
            "client/tsconfig.json",
            "client/next.config.ts",
            "client/postcss.config.mjs",
            "client/tailwind.config.ts",
            "client/.env.local.example",
            "client/.gitignore",
            "client/README.md",
        ],
        "chore(client): initialize Next.js project with dependencies",
    ),
    (
        [
            "client/lib/",
            "client/types/",
            "client/services/",
            "client/providers/",
        ],
        "feat(client): add API client, types, and service layer",
    ),
    (
        [
            "client/components/",
        ],
        "feat(client): add shadcn UI, auth guards, import/export components",
    ),
    (
        [
            "client/app/globals.css",
            "client/app/layout.tsx",
            "client/app/page.tsx",
            "client/app/auth/",
        ],
        "feat(client): add public landing and auth pages",
    ),
    (
        [
            "client/app/(creator)/",
            "client/sections/",
        ],
        "feat(client): add creator portal with generate and review workspace",
    ),
    (
        [
            "client/app/admin/",
        ],
        "feat(client): add admin portal with CRUD and role gating",
    ),
    (
        [
            "package.json",
            "package-lock.json",
        ],
        "chore: add root scripts to run API and client together",
    ),
]


def run(cmd: str):
    subprocess.run(cmd, cwd=ROOT, shell=True, check=True)


def main():
    if not (ROOT / ".git").exists():
        run("git init -b main")
        run('git config user.email "dev@brandflow.local"')
        run('git config user.name "BrandFlow Dev"')

    for paths, message in COMMITS:
        added = False
        for pattern in paths:
            for path in ROOT.glob(pattern):
                if path.is_file() or any(path.rglob("*")):
                    run(f'git add "{path.relative_to(ROOT).as_posix()}"')
                    added = True
        if not added:
            print(f"SKIP empty: {paths}")
            continue
        # Check if there's anything staged
        staged = subprocess.check_output(
            "git diff --cached --name-only", cwd=ROOT, shell=True
        ).decode().strip()
        if not staged:
            print(f"SKIP nothing staged for: {message}")
            continue
        run(f'git commit -m "{message}"')
        print(f"OK: {message}")

    count = subprocess.check_output(
        "git rev-list --count HEAD", cwd=ROOT, shell=True
    ).decode().strip()
    print(f"Total commits: {count}")


if __name__ == "__main__":
    main()
