---
title: Cloud Incident Response Simulator
emoji: 🚀
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
---

# 🚀 CloudOps Incident Simulator (OpenEnv Hackathon)

This project is a high-fidelity, real-world Cloud Incident Simulator built for the **Meta × HuggingFace OpenEnv Hackathon**. It challenges AI agents and human operators to execute correct sequential reasoning to resolve cascading cloud infrastructure failures.

## 🎯 Key Features

- **Stateful Environment**: Emulates live changing metrics like CPU thresholds and Memory leaks.
- **Complex Sequential Logic Evaluation**: Hard tasks penalize incorrect action ordering (e.g. attempting to restart a load-balanced service before diagnosing and scaling CPU).
- **Comprehensive API & UI Front-ends**: Supports standard OpenEnv API interactions while rendering a gorgeous Web UI with Timeline simulations.
- **AI Agent Simulation Mode**: Built-in deterministic baseline solving scenarios progressively.

## ⚙️ Environment Specification

### Observation Space
The environment emits a full state JSON on every step.
- `cpu` (int): 0-100 threshold
- `memory` (int): 0-100 threshold
- `service_status` (string): healthy | slow | down
- `active_incidents` (int): Active incident tracker
- `diagnosed` (bool): Tracking state of triage

### Action Space
Agents submit multi-string commands parsed locally:
- **Action Type**: string (diagnose, scale, restart, clear)
- **Target**: string (cpu, service, memory, system)

### Reward Mechanics
- Actions are graded immediately step-by-step.
- + Reward for correct mitigations in right order.
- - Penalty for out-of-order execution, ineffective commands, or harming healthy systems.
- 0.0 – 1.0 Final normalized scoring bound.

## 💻 Running the Baseline
Provide an `OPENENV_API_KEY` and run the simulation agent.
```bash
python baseline.py
```

## 🚀 Running the Web Simulator
Leverages Docker/Uvicorn to mount.
```bash
docker build -t cloudenv .
docker run -p 7860:7860 cloudenv
```
Access at `http://localhost:7860` to view the Timeline simulator.