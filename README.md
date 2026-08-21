# XM/Exness Ready Linux MetaTrader 5

A clean, open-source Docker image that runs **MetaTrader 5** on Linux via Wine and exposes a full **REST API** to manage multiple accounts, read live prices, fetch chart bars, and inspect positions/orders/history.

**Author:** Essa Mamdani  
**Credits:** Based on the excellent [hudsonventura/MT5_Docker](https://github.com/hudsonventura/MT5_Docker) base image.

---

## Features

- **Multiple accounts** — Exness, XM, or any MT5 broker in one container.
- **Broker-branded terminals** — Auto-installs Exness and XM terminals so login certificates/symbols work out of the box.
- **Live price feed** — Real-time bid/ask from MT5.
- **Chart bars** — `1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d`, `1w`, `1mo` via `yfinance` fallback.
- **Account details** — balance, equity, margin, leverage, portfolio, spread.
- **Trading data** — open positions, pending orders, closed order history.
- **Bearer-token auth** — Mandatory `API_TOKEN` header authentication.
- **VNC optional** — Enable only when you need a GUI; otherwise the container runs headless.
- **OpenAPI docs** — Auto-generated at `/docs` and `/openapi.json`.

---

## Quick Start

1. **Clone the repo and copy the env file:**

```bash
git clone https://github.com/essamamdani/xm-exness-mt5-linux.git
cd xm-exness-mt5-linux
cp .env.example .env
# Edit .env and set a strong API_TOKEN
```

2. **Pull the pre-built image (optional — compose can also build it):**

```bash
docker pull ghcr.io/essamamdani/xm-exness-mt5-linux:latest
```

3. **Start the stack:**

```bash
# API only (headless)
docker compose up -d

# API + VNC/noVNC
docker compose -f docker-compose.yml -f docker-compose.vnc.yml up -d
```

4. **OpenAPI docs:**

```
http://localhost:8000/docs
http://localhost:8000/openapi.json
```

5. **VNC (if enabled):**

```
Browser: http://localhost:6901/vnc.html
VNC:     localhost:5901
Password: the VNC_PASSWORD from .env
```

---

## API Authentication

Every `/api/*` endpoint requires the header:

```
Authorization: Bearer <API_TOKEN>
```

`API_TOKEN` is read from `.env` and is mandatory.

---

## Example Usage

### Add an account

```bash
curl -X POST http://localhost:8000/api/accounts \
  -H "Authorization: Bearer $API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "XM Demo",
    "login": "168892363",
    "password": "Essa123$$$",
    "server": "XMGlobal-MT5 2",
    "symbol": "GOLD"
  }'
```

### Start the account

```bash
curl -X POST http://localhost:8000/api/accounts/1/start \
  -H "Authorization: Bearer $API_TOKEN"
```

### Get live price

```bash
curl http://localhost:8000/api/accounts/1/price \
  -H "Authorization: Bearer $API_TOKEN"
```

### Get chart bars

```bash
# 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1mo
curl "http://localhost:8000/api/accounts/1/bars/GOLD/1m?count=100" \
  -H "Authorization: Bearer $API_TOKEN"
```

### Get broker-native tick or rate history

Both timestamps must include a timezone. Tick requests are initially capped at
60 seconds and rate requests at 24 hours so history export cannot monopolize the
MT5 event loop.

```bash
curl "http://localhost:8000/api/accounts/1/ticks/GOLD?from=2026-08-21T10:00:00Z&to=2026-08-21T10:00:30Z" \
  -H "Authorization: Bearer $API_TOKEN"

curl "http://localhost:8000/api/accounts/1/rates/GOLD/1m?from=2026-08-21T10:00:00Z&to=2026-08-21T11:00:00Z" \
  -H "Authorization: Bearer $API_TOKEN"
```

### Account data, positions, orders, history

```bash
curl http://localhost:8000/api/accounts/1/data      -H "Authorization: Bearer $API_TOKEN"
curl http://localhost:8000/api/accounts/1/positions -H "Authorization: Bearer $API_TOKEN"
curl http://localhost:8000/api/accounts/1/orders    -H "Authorization: Bearer $API_TOKEN"
curl http://localhost:8000/api/accounts/1/history   -H "Authorization: Bearer $API_TOKEN"
```

---

## Supported Symbols

| Broker | Typical gold symbol | Typical forex |
|--------|---------------------|---------------|
| Exness | `XAUUSDm` / `XAUUSDr` | `EURUSDm` |
| XM     | `GOLD` / `GOLDmicro`  | `EURUSD` |

Always use the exact symbol name shown in your broker's Market Watch.

---

## VNC

VNC runs inside the container regardless, but the ports are only published when you add `docker-compose.vnc.yml`. This keeps the default setup headless and secure.

---

## Coolify Deployment

Use `docker-compose-coolify.yml` for [Coolify](https://coolify.io) deployments.

1. In Coolify, create a new **Docker Compose** resource and point it to your repo.
2. Select `docker-compose-coolify.yml` as the compose file.
3. Set the required environment variables (`API_TOKEN`, etc.) in the Coolify UI.
4. Assign a domain to the `mt5api` service. The magic variable `SERVICE_FQDN_MT5API` is exposed for convenience.

The Coolify compose uses the pre-built image from GitHub Container Registry and persists account data in a named volume.

---

## License

MIT — open source. Pull requests welcome.
