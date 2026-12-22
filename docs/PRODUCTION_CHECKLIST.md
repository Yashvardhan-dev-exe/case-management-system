# Production Checklist

Use this checklist before any public deployment or portfolio publishing.
Nothing here is done automatically — verify each item on the target host.

## Secrets and configuration

- [ ] `DJANGO_SECRET_KEY` is a fresh long random value stored in the host's secret store, not in Git.
- [ ] The old development secret key is not reused anywhere.
- [ ] `DJANGO_DEBUG=false`.
- [ ] `DJANGO_ALLOWED_HOSTS` contains only the real domain(s).
- [ ] `DJANGO_CSRF_TRUSTED_ORIGINS` contains the real HTTPS origin.
- [ ] `DJANGO_SECURE_SSL=true` and the site is actually served over HTTPS.
- [ ] `python manage.py check --deploy` reviewed; remaining warnings understood and accepted or fixed.

## Data safety

- [ ] Only fictional demo records exist in the deployed database.
- [ ] No real client names, guardian details, phone numbers, emails, member IDs, diagnosis details, or clinical/admin notes anywhere in the deployed data, screenshots, or repository.
- [ ] `db.sqlite3`, `media/`, `.env`, virtual environments, `node_modules/`, and build output are git-ignored and absent from the repository.
- [ ] Demo Administrator and Viewer accounts use throwaway passwords that are not used anywhere else.
- [ ] Database backups are enabled, encrypted, and a restore has been tested.
- [ ] Uploaded files (workflow attachments, performance workbooks) are stored outside the public web root or served only to authorized users.

## Application server

- [ ] Production WSGI server installed and pinned (for example Gunicorn) — not in `requirements.txt` yet.
- [ ] Static files collected with `python manage.py collectstatic` and served by WhiteNoise or the host — not configured yet.
- [ ] Frontend built with `npm run build`; `frontend/dist` served from the same origin as the API, or CORS/CSRF origins configured for a separate origin.
- [ ] Database moved to a managed service (for example PostgreSQL) if more than one real user will use the system.
- [ ] Migrations applied on the target: `python manage.py migrate`.
- [ ] Error logging/monitoring enabled without logging sensitive record contents.

## Verification before go-live

- [ ] `python manage.py test api -v 2` passes (32 role-based tests).
- [ ] `npm run build` succeeds with no errors.
- [ ] Administrator login, client add/edit/delete, workflow update verified on the deployed URL.
- [ ] Viewer login verified: read-only, no Admin Notes, no Doctors/Employees/Reports access.
- [ ] Logout verified: protected pages/API return to login.
- [ ] HTTPS certificate valid; HTTP redirects to HTTPS; secure cookies present.
- [ ] Mobile layout checked (sidebar drawer, tables, Add Client popup).
- [ ] README screenshots added using fictional data only.

## Ongoing

- [ ] Dependencies reviewed and updated regularly (`pip list --outdated`, `npm outdated`).
- [ ] Employee accounts reviewed; inactive accounts disabled promptly.
- [ ] Backups monitored; restore tested periodically.
- [ ] Any real-data use preceded by a formal privacy/compliance review.
