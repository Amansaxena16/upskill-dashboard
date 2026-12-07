# Deploy on AWS (EC2 + Docker Compose)

The simplest path: one small EC2 instance runs all three containers (Postgres, Django, nginx).
Good enough for a demo; see "Later" for the production shape.

## 1. Launch the server
- EC2 → Launch instance: **Ubuntu 24.04**, **t3.small** (2 GB RAM; t3.micro is tight for the image builds).
- Storage: 20 GB.
- Security group inbound: **SSH 22 from your IP**, **HTTP 80 from anywhere** (443 later with a domain).
- Download the key pair (`upskill.pem`).

## 2. Install Docker
```bash
ssh -i upskill.pem ubuntu@<PUBLIC_IP>
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu && exit   # log in again so the group applies
```

## 3. Get the code and configure
```bash
ssh -i upskill.pem ubuntu@<PUBLIC_IP>
git clone https://github.com/Amansaxena16/upskill-dashboard.git && cd upskill-dashboard
cp .env.example .env
nano .env
```
Set in `.env`:
```
DJANGO_SECRET_KEY=<run: python3 -c "import secrets;print(secrets.token_urlsafe(50))">
POSTGRES_PASSWORD=<a strong password>
DJANGO_ALLOWED_HOSTS=<PUBLIC_IP>,localhost,backend
APP_PORT=80
```

## 4. Start
```bash
docker compose up -d --build
docker compose ps            # db healthy, backend + frontend running
docker compose logs backend  # "Seed loaded." then gunicorn listening
```
Open `http://<PUBLIC_IP>/`.

## Day-to-day
| Task | Command |
|---|---|
| Deploy new code | `git pull && docker compose up -d --build` |
| Reset demo data | `docker compose exec backend python manage.py seed_demo --dir /seed` |
| Logs | `docker compose logs -f backend` |
| Stop | `docker compose down` (add `-v` to also delete the database) |

Data survives restarts (`pgdata` volume; `SEED_ON_START=if-empty` only seeds a fresh database).

## Optional: HTTPS with a domain
Point a domain's A record at the instance (use an Elastic IP so it doesn't change), then put
Caddy or an AWS Application Load Balancer + ACM certificate in front of port 80. Add the domain
to `DJANGO_ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS=https://your.domain`.

## Later (real production)
- Database → **RDS for PostgreSQL** (set `POSTGRES_HOST` to the RDS endpoint, drop the `db` service).
- Containers → **ECS Fargate** behind an **ALB**, images in **ECR**. Both containers in one task:
  set `BACKEND_URL=http://localhost:8000` on the frontend container.
- Secrets → **SSM Parameter Store / Secrets Manager** instead of `.env`.
