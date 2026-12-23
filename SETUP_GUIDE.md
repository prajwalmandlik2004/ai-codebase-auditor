# Setup Guide — AI Codebase Auditor

Follow these steps **in order** before running the project. You will collect three sets of
credentials (GitHub OAuth, a GitHub Personal Access Token, and an OpenAI API key) and install
Docker.

---

## 0.1 — GitHub OAuth App (Required for login)

```
1. Go to https://github.com/settings/developers
2. Click "New OAuth App"
3. Fill in:
   - Application name: AI Codebase Auditor
   - Homepage URL: http://localhost:3000
   - Authorization callback URL: http://localhost:3000/api/auth/callback/github
4. Click "Register Application"
5. Copy the Client ID
6. Click "Generate a new client secret" and copy it
7. Also generate a Personal Access Token (PAT):
   - Go to https://github.com/settings/tokens -> "Generate new token (classic)"
   - Select scopes: repo, read:user, user:email
   - Copy the token -> you need this for repo cloning and PR creation
```

> The OAuth **Client ID** and **Client Secret** go into both `backend/.env` and `frontend/.env.local`.
> The **Personal Access Token** is used at runtime: when you sign in with GitHub, the token issued
> by the OAuth flow is stored on your user record and used for cloning and PR creation. The classic
> PAT is a convenient fallback for local testing of private repos.

---

## 0.2 — OpenAI API Key (Required for analysis)

```
1. Go to https://platform.openai.com/api-keys
2. Click "Create new secret key"
3. Name it "codebase-auditor"
4. Copy the key (starts with sk-)
5. Make sure you have GPT-4o access (requires a paid account)
```

Put the key into `backend/.env` as `OPENAI_API_KEY`.

---

## 0.3 — Docker (Required for databases)

```
1. Install Docker Desktop from https://www.docker.com/products/docker-desktop/
2. Make sure Docker is running before starting the project
3. The docker-compose.yml in the project root will handle Postgres + Neo4j
```

---

## 0.4 — Environment Variables

Copy the example files and fill in your values:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local
```

Then edit each file as described in the comments inside them.

Generate strong secrets:

```bash
# JWT_SECRET (64 chars) and NEXTAUTH_SECRET (32 chars)
python3 -c "import secrets; print(secrets.token_hex(32))"   # JWT_SECRET
python3 -c "import secrets; print(secrets.token_hex(16))"   # NEXTAUTH_SECRET
```

---

## 0.5 — Run

See the **Quick Start** section of `README.md` for the full run sequence.
