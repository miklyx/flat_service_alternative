# Flat Service FastAPI

A FastAPI-based service for collecting Berlin flats information.

## Features

- Runs own telegram client to read data from channels
- Database integration with redis and postgres
- Periodicaly asks for new data in sources
- Put "hot" data to redis, all data to Postgres
- Had endpoints to see statistics

## Installation

Create virtual environment, then:

```bash
pip install -r requirements.txt
```

## Deployment

GitHub Actions tests the application and publishes an ARM64 image to GHCR on
pushes to `main`. Kubernetes configuration and image rollout automation are
maintained in [raspberry-pi-k3s-infra](https://github.com/miklyx/raspberry-pi-k3s-infra).
The API documentation is available at `http://192.168.178.29/flat_service/docs`.

The service needs PostgreSQL, Redis and an authorized Telegram session. Set
`FLATS_ACCU_PG`, `REDIS_HOST`, `REDIS_PORT`, `PY_API_ID`, `PY_API_HASH`,
`PY_SESSION`, and `PY_CHANNEL_USERNAME` in the environment. For local setup,
`telegram_login.py` authorizes Telegram and stores the session in `.env`; do
not commit or share the session.

On a new empty database, the first refresh saves the current Telegram message
as a checkpoint without importing historical messages. Subsequent refreshes
run every 15 minutes. Redis is a temporary cache rebuilt from PostgreSQL.


## Usage

```bash
uvicorn main:app --reload
```

## API Documentation

Access the API documentation at:
- Swagger UI: `/docs`
- ReDoc: `/redoc`

## License

MIT