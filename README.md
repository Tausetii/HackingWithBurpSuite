# SWIFT Car Rentals — Burp Suite Training Lab

An intentionally vulnerable Flask + MySQL web application for an isolated cybersecurity club lab. It reproduces common training scenarios inspired by PortSwigger labs: SQL injection login bypass, reflected/stored XSS, SSRF, path traversal, IDOR, cookie-based access control, web-shell upload, and JWT signature bypass.

> **Safety:** Run only on a disposable VM or private lab network. This project is deliberately insecure and must not be exposed to the Internet or used against systems you do not own.

## Quick start

Requirements: Docker and Docker Compose.

```bash
git clone https://github.com/Tausetii/HackingWithBurpSuite.git
cd HackingWithBurpSuite
docker compose up --build
```

Open `http://localhost:8080`. The database is initialized automatically with demo users, bookings, and comments. No email, 2FA, or external account verification is used.

To access the lab from another machine on the same LAN, use the Ubuntu host's LAN address, not the container address. For example, from Kali browse to `http://192.168.1.103:8080`. The `172.18.x.x` address belongs to Docker's private bridge network and is not the address other LAN machines should use. Start the lab with `sudo docker compose up --build` if your user has not been added to the `docker` group.

If Ubuntu's firewall is enabled, allow only the local network:

```bash
sudo ufw allow from 192.168.1.0/24 to any port 8080 proto tcp
```

Stop and remove the lab database with `docker compose down -v`. Plain `docker compose down` preserves the named `db_data` volume, so it will preserve bookings, comments, and other database changes.

## Demo accounts

| Username | Password | Intended role |
|---|---|---|
| `alice` | `alice123` | customer |
| `bob` | `bob123` | customer |
| `admin` | Instructor-only strong password | admin |

## Lab map

Use Burp Proxy and Repeater against the local app. The vulnerable routes are:

- **SQLi login bypass:** `POST /login`; the query is string-concatenated. For MySQL, try `alice' OR '1'='1' #` as the username, or use `--` without needing to add a trailing space.
- **Reflected XSS:** `GET /search?q=...`; the query is inserted into HTML without encoding.
- **Stored XSS:** `POST /comments`; comments are stored and rendered without encoding. The comment is persisted, then rendered on the redirected reviews page.
- **Basic SSRF:** the admin portal’s fleet-status fetch feature can be manipulated so the server retrieves an internal-only resource.
- **Path traversal / absolute path bypass:** `GET /download?file=...`; `../` is blocked, but an absolute path is accepted. `/etc/hosts` is a safe starting point in the container.
- **IDOR:** `GET /booking?id=2`; booking ownership is not checked.
- **Cookie-based role control:** `/admin` trusts the client-controlled `isAdmin` cookie. A new session receives `isAdmin=false`.
- **Web-shell upload / RCE:** upload a `.py` file, then request the uploaded file using the execution link shown by the site. Uploading alone does not execute the file. This is intentionally enabled only in the lab container.
- **JWT unverified signature:** `GET /jwt-admin`; the token payload is decoded and trusted without verifying its signature. Change `role` to `admin` in a captured token and resend it.

The fleet-pulse endpoint is intentionally harmless. The SSRF exercise is completed by making the server-side fetch target loopback instead of the provided fleet service. The upload directory is disposable and is not mounted from the host.

## CTF mode

Open `/ctf` for the student mission route. The guide gives only broad objectives. Students submit each discovered flag through the form on that page; a correct submission marks the objective complete in that browser session. The recommended order is SQLi login bypass, IDOR, cookie-based access control, reflected XSS, stored XSS, SSRF, absolute-path file read, web-shell upload, and JWT signature bypass.

## Resetting data

From Ubuntu, the easiest reset is:

```bash
chmod +x reset-lab.sh
./reset-lab.sh
```

This removes only the containers, networks, and named volumes belonging to this Compose project, then recreates the database from `schema.sql`.

The database and CTF progress are separate. Database resets do not erase browser cookies. Use the **Reset my CTF progress** button on `/ctf`, or clear the site cookies in the student browser, to reset completed objectives.

```bash
docker compose down --volumes --remove-orphans
docker compose up --build
```

## Project layout

```text
app.py                 Flask application and intentionally vulnerable routes
templates/             Dark grey, orange, and white UI
static/style.css       Theme
schema.sql             MySQL seed data
Dockerfile             App image
docker-compose.yml     App + MySQL services
```

