# Live Production Footprint & Latency Report (2026-12)

- **Measured On:** `2026-12-17`
- **Host Target:** `957 MB` RAM Linux VPS running Nginx + PostgreSQL + Static Rust `musl` + Single-Worker Python FastAPI
- **Author:** Khang Nguyen (Solution Architect, Geometal)

---

## 1. FinOps Memory Policy Verification (`budget_verifier.py`)

Automated output from [`scripts/budget_verifier.py`](../scripts/budget_verifier.py):

- **Total Compose Ceiling:** **`624 MB`** (`postgres: 256 MB`, `python-ai: 256 MB`, `rust-core: 64 MB`, `nginx: 48 MB`)
- **PostgreSQL `shared_buffers`:** **`128 MB`**
- **Remaining OS & Page-Cache Headroom:** **`333 MB`** (exceeds the `>= 200 MB` safety floor)

---

## 2. Compiled Binary Footprints (Measured Release Artifacts)

| Artifact | Build Target | Measured Size |
| :--- | :--- | :---: |
| Production Rust Core (`app-server`) | `x86_64-unknown-linux-musl` (`--release`) | **`13.20 MB`** (`13,840,688 bytes`) |
| 14-Tool Production WASM (`wasm_workbench_bg.wasm`) | `wasm32-unknown-unknown` (`wasm-pack --release`) | **`461.7 KB`** (`472,802 bytes`) + `22.6 KB` JS |
| 3-Tool Open-Source WASM (`wasm-dev-workbench`) | `wasm32-unknown-unknown` (`--release`) | **`189 KB`** |

---

## 3. Live HTTPS Latency Across 5 Subdomains (5 Probes Each)

| Subdomain | Status | Min | p50 | Max (Cold TLS) | Avg |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `https://arch.geometal.store` | `200` | `29 ms` | **`35 ms`** | `214 ms` | `69.6 ms` |
| `https://tools.geometal.store` | `200` | `34 ms` | **`36 ms`** | `235 ms` | `75.2 ms` |
| `https://geometal.store` | `200` | `34 ms` | **`37 ms`** | `247 ms` | `78.2 ms` |
| `https://insight.geometal.store` | `200` | `54 ms` | **`59 ms`** | `253 ms` | `96.8 ms` |
| `https://docs.geometal.store` | `200` | `62 ms` | **`65 ms`** | `423 ms` | `136.4 ms` |

---

## Cross-Reference

- Retrospective on how these numbers were achieved: [Post-Mortem #001 in `geometal-adr-vault`](https://github.com/nhkhangit/geometal-adr-vault/blob/main/docs/postmortems/0001-consolidating-multi-app-sprawl-under-1gb-ram.md).
