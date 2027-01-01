---
title: Cloud Incident Response Simulator
emoji: 🚀
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# CloudOps Responder

An interactive sandbox for learning and evaluating cloud incident recovery. Instead of operating real infrastructure, the simulator exposes a small set of virtual server signals and recovery actions. Use it to explore how an agent responds to a service outage, resource pressure or a cascading failure.

## What you can do

- Choose an easy, medium or hard incident and start a new episode.
- Inspect the service status, CPU, memory, and active incident count.
- Submit simulated recovery actions (diagnose, scale CPU, restart service, clear memory) and observe the resulting state and step reward.
- Explore HTTP endpoints with FastAPI's interactive API documentation and experiment with the baseline and inference scripts.

## Try the simulator locally

```sh
docker build -t cloudops-responder .
docker run --rm -p 127.0.0.1:7860:7860 cloudops-responder
```

Open **http://localhost:7860** for the simulator console, or **http://localhost:7860/docs** for the HTTP API.

No cloud account or API key is needed to run the simulated environment. To run without Docker, use Python 3.10 or later, install `requirements.txt` in a virtual environment with `python -m pip install -r requirements.txt`, and start `python -m uvicorn app:app --host 127.0.0.1 --port 7860`.

## API workflow

| Endpoint | Purpose |
| --- | --- |
| `POST /reset` | Initialize an episode with the requested difficulty |
| `POST /step` | Apply one recovery action |
| `GET /state` | Read the current simulated server state |
| `GET /health` | Check whether the HTTP service is available |
| `POST /evaluate` | Evaluate a list of proposed actions |
| `GET /incident` | Read the incident description |

Example against your local simulator:

```sh
curl -X POST http://localhost:7860/reset -H "Content-Type: application/json" -d '{"difficulty":"easy"}'
curl -X POST http://localhost:7860/step -H "Content-Type: application/json" -d '{"action":"restart service"}'
```

## Implementation

- [app.py](app.py): FastAPI routes and simulator used by the Docker image.
- [environment.py](environment.py): standalone environment implementation.
- [grader.py](grader.py), [openenv.yaml](openenv.yaml): grader stubs and environment configuration.
- [baseline.py](baseline.py), [inference.py](inference.py): example agent approaches.
- [test_api.py](test_api.py): offline assertion-based engine/API recovery and parity tests. Run `python -m unittest discover -v` after installing requirements.

## Current limitations

This is a deterministic demo, not a production incident-response service, and it never changes real servers. The API stores simulated episode state in process memory, so use a local instance for an isolated run. Its separate environment implementations and placeholder grading still need alignment before it can be described as a validated agent benchmark. The hosted smoke script currently targets a shared remote instance; prefer the local console/API for exploration.

See [the benchmark alignment issue](https://github.com/Afnan-0206/cloud-incident-openenv/issues/1) for the next engineering milestones.

### Simulator grading

The local and HTTP entry points share one transition engine. Easy: restart service. Medium: scale cpu, clear memory. Hard: diagnose system, scale cpu, restart service, clear memory. Grades combine resolved state (55%), completed recovery actions (30%), and action correctness (15%), bounded to 0.01–0.99; missing or incompatible episode evidence receives 0.01. Repeated and invalid actions do not change state and lower action quality. `python inference.py` runs a deterministic offline baseline; an optional configured model proxy requires both `API_BASE_URL` and `API_KEY`. No model or hosted service is used by the test suite.
