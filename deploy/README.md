# Hosting webtricker.com on the VPS

- App: systemd service `webtricker`, listening on `127.0.0.1:3100`, user `www-data`.
- Code: `/var/www/webtricker/releases/<sha>-<time>`, with `/var/www/webtricker/current` pointing at the live one.
- Secrets: `/etc/webtricker.env` (root only). Never commit it.
- `MONGODB_URI` there must name the live database (`webtricker`), not a local test one.
- Web server: `/etc/nginx/sites-available/webtricker.com`; certificates by certbot.

Deploy the committed code from a local checkout:

    bash deploy/deploy.sh origin/main

Logs: `journalctl -u webtricker -f`. Restart: `systemctl restart webtricker`.
The same server runs other sites; change only the files listed above.
