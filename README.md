---
title: Cloud Incident Response Simulator
emoji: 🚀
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
---

> [!TIP]
> **🚀 Live Demo**: [https://afnan02-cloud-env.hf.space](https://afnan02-cloud-env.hf.space)

# 🚀 CloudOps Responder (OpenEnv Hackathon)

## 🧠 Project Overview
This project is a real-world, production-class **OpenEnv** AI training environment. It realistically simulates cascading cloud infrastructure failures and latency incidents. AI agents and human operators can interact directly using the OpenEnv protocol (`step()`, `reset()`, `state()`) to mitigate active issues, patch resource leaks, and restore full system operations.

## ⚙️ Features
- **Real-time incident simulation:** Dynamically tracks CPU/Memory capacity, service health, and active alerts.
- **Multi-difficulty levels:** Features distinct logic workflows for Easy, Medium, and Hard failures.
- **Step-by-step evaluation timeline:** Immediate programmatic simulation of action injections.
- **Intelligent grading system:** Strict boundary evaluation providing a bounded `0–1` normalized score.
- **AI-style feedback on actions:** Provides situational, context-aware analysis alongside optimal next-step recommendations.
- **Web-based interactive UI:** A premium proxy visualizer connecting directly to the underlying OpenEnv agent interface.

## 🎯 How to Use
1. **Select difficulty** (EASY / MEDIUM / HARD).
2. **Generate incident** to trigger and inject a simulated failure state.
3. **Enter operator actions** line-by-line.
4. Click **"Execute & Evaluate"**.
5. View the final sequence score, step-by-step feedback timeline, and generated system state report.

## 🧪 Example Scenario
**Incident:** `API Gateway Down (502)`  
**Operator Solution Sequence:**
```text
restart service
check logs
rollback deployment
```
*(Hard scenarios rigorously evaluate logical sequence reasoning, ensuring operators respect infrastructure constraints before executing remediations).*

## 🏗 OpenEnv Compliance
We firmly adhere to the standard specifications ensuring drop-in compatibility for autonomous evaluation.
- **`step(action)`**: Processes input actions returning immediate localized state observations, reward partials, and contextual feedback.
- **`reset()`**: Re-initializes system variables based on parameterized difficulty templates.
- **`state()`**: Returns the typed JSON-serialized snapshot of the active cloud infrastructure load.
- **`openenv.yaml`**: Included locally to bind action boundaries and state parameters completely.

## 📊 Evaluation System
A strict Grader wraps the core deterministic environment into an evaluation engine.
- **Reward based scoring (`0–1`)**.
- **Partial credit supported** for actions that provide localized mitigation but leave residual problems.
- **Logical sequence evaluation** checks sequential causality (e.g. attempting a reboot during active CPU exhaustion generates penalty scoring).
- **Penalizes incorrect actions** preventing agent trial-and-error exploitation loops.

## 🚀 Deployment
- **Hugging Face Spaces**: Network optimized to accommodate Spaces proxy layers.
- **Docker-based execution**: Reproducible universally without dependencies.
- **Fully reproducible**: Guaranteed predictable, static execution models globally.

---

## 🧑‍💻 Author
**Afnan B.R.**  
✉️ [2102508519@svyasa-sas.edu.in](mailto:2102508519@svyasa-sas.edu.in)