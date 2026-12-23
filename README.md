# Sub-1GB VPS Infrastructure & FinOps Kit

[![Infra FinOps CI](https://github.com/nhkhangit/sub1gb-vps-infra-kit/actions/workflows/infra-ci.yml/badge.svg)](https://github.com/nhkhangit/sub1gb-vps-infra-kit/actions/workflows/infra-ci.yml)
[![Geometal Portal](https://img.shields.io/badge/Architecture-geometal.store-0284c7?style=flat-square)](https://geometal.store)

A zero-secret **Infrastructure-as-Code, FinOps & SRE** blueprint showing how to run a **Polyglot Rust + Python + PostgreSQL + Nginx** multi-subdomain stack reliably under a **957 MB RAM** VPS — designed by **Khang Nguyen** (*Solution Architect, Geometal*).

---

## Memory Isolation & Edge Routing Blueprint

```mermaid
flowchart TB
    Internet["HTTPS Traffic"] --> Nginx["Nginx Edge (48 MB Cap)\nRate Limits · HSTS · Immutable WASM Cache"]
    Nginx -->|"Static .wasm (0 Server CPU)"| Browser["User Browser (14 WASM Tools)"]
    Nginx -->|"/api/v1/ (20 r/s)"| Rust["systemd: rust-core.service\nMemoryMax=64M · ProtectSystem=strict"]
    Nginx -->|"/api/ai/ (4 r/s)"| Py["systemd: python-ai.service\nMemoryMax=256M · 1 Worker"]
    Rust & Py --> PG[("PostgreSQL (256 MB Cap)\nshared_buffers=128MB · max_connections=40")]
```

## Explicit RAM Budget Allocation (`957 MB` Host)

| Layer | Config Source | Hard Ceiling | Purpose |
| :--- | :--- | :---: | :--- |
| Nginx Reverse Proxy | [`nginx/geometal-subdomains.conf.template`](./nginx/geometal-subdomains.conf.template) | `48 MB` | TLS termination, rate limiting, security headers |
| Rust Core API (`musl`) | [`systemd/rust-core.service`](./systemd/rust-core.service) | `64 MB` | High-throughput Docs/Arch APIs & JWT verify |
| Python FastAPI AI/MCP | [`systemd/python-ai.service`](./systemd/python-ai.service) | `256 MB` | RAG streaming & 28 MCP Tools runtime |
| PostgreSQL 16 | [`postgres/postgresql.conf.tuned`](./postgres/postgresql.conf.tuned) | `256 MB` | Tuned `shared_buffers=128MB`, GIN FTS index |
| **OS + Page Cache Headroom** | Verified by [`scripts/budget_verifier.py`](./scripts/budget_verifier.py) | **`333 MB`** | Prevents OOM-killer under traffic bursts |

**Connection budget exercise.** Suppose PostgreSQL allows 160 connections and background jobs need 40. How large can each API pool be with 12 replicas? What changes when 15 replicas overlap during a rollout? [Check your calculation in the Vietnamese PostgreSQL exercise](https://geometal.store/system-design/postgresql).

## Automated Policy Gate & Live Benchmark Evidence

- **Measured Production Benchmark (2026-12):** [`benchmarks/2026-12-live-footprint-report.md`](./benchmarks/2026-12-live-footprint-report.md) — `13.20 MB` Rust static `musl` binary, `461.7 KB` 14-tool WASM bundle, `624 MB` Compose ceiling (`333 MB` OS headroom), and `35–65 ms p50` live HTTPS latency across all 5 subdomains.

```bash
python scripts/budget_verifier.py
python -m unittest discover -s tests -v
```
