---
title: Cloud Incident Response Simulator
emoji: 🚀
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# CloudOps Responder

A cloud incident simulator for evaluating how an agent investigates and resolves an operational problem. The agent starts an episode, inspects the state and submits actions. The environment updates the incident and returns feedback after each step.

## Run with Docker

From the repository root, build the image and start the server locally.

```sh
docker build -t cloudops-responder .
docker run --rm -p 127.0.0.1:7860:7860 cloudops-responder
```

The server listens on [localhost:7860](http://localhost:7860). See the [API tests](test_api.py) for example requests.

## Explore the simulation

- [Environment](environment.py) defines reset, state and action handling.
- [Grader](grader.py) contains the evaluation logic.
- [Baseline](baseline.py) and [inference](inference.py) provide starting points for comparing agent behaviour.
