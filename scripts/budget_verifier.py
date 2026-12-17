"""FinOps & SRE policy verifier ensuring polyglot services stay safely under a 957MB RAM VPS."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VPS_TOTAL_MB = 957
SYSTEM_HEADROOM_MB = 200
MAX_ALLOCATED_MB = VPS_TOTAL_MB - SYSTEM_HEADROOM_MB

REQUIRED_SYSTEMD_HARDENING = (
    "NoNewPrivileges=true",
    "ProtectSystem=strict",
    "PrivateTmp=true",
)

REQUIRED_NGINX_DIRECTIVES = (
    "limit_req_zone",
    "Strict-Transport-Security",
    "X-Content-Type-Options",
    "X-Frame-Options",
)


def parse_memory_mb(raw: str) -> int:
    """Convert memory expressions like '64M', '128MB', '256m', '1G' into integer MB."""
    m = re.fullmatch(r"\s*(\d+)\s*([KkMmGg])[Bb]?\s*", raw)
    if not m:
        raise ValueError(f"Unsupported memory unit: {raw!r}")
    val = int(m.group(1))
    unit = m.group(2).upper()
    if unit == "G":
        return val * 1024
    if unit == "M":
        return val
    return max(1, val // 1024)


def verify_systemd_units() -> dict[str, int]:
    """Verify systemd units define MemoryMax and mandatory hardening flags."""
    budgets: dict[str, int] = {}
    for unit_file in sorted((ROOT / "systemd").glob("*.service")):
        text = unit_file.read_text(encoding="utf-8")
        m = re.search(r"^MemoryMax=(.+)$", text, flags=re.MULTILINE)
        if not m:
            raise AssertionError(f"{unit_file.name}: missing MemoryMax ceiling")
        for flag in REQUIRED_SYSTEMD_HARDENING:
            if flag not in text:
                raise AssertionError(f"{unit_file.name}: missing hardening flag {flag}")
        budgets[unit_file.stem] = parse_memory_mb(m.group(1))
    return budgets


def verify_compose_limits() -> dict[str, int]:
    """Verify every service in docker-compose.reference.yml declares a mem_limit."""
    compose_path = ROOT / "docker" / "docker-compose.reference.yml"
    text = compose_path.read_text(encoding="utf-8")
    limits: dict[str, int] = {}
    current_service: str | None = None

    for line in text.splitlines():
        svc_match = re.match(r"^  ([a-zA-Z0-9_-]+):\s*$", line)
        if svc_match:
            current_service = svc_match.group(1)
            continue
        lim_match = re.match(r"^\s+mem_limit:\s*(\S+)\s*$", line)
        if lim_match and current_service:
            limits[current_service] = parse_memory_mb(lim_match.group(1))

    if len(limits) < 4:
        raise AssertionError(f"Expected >= 4 services with mem_limit, got {limits}")
    return limits


def verify_postgres_tuning() -> int:
    """Verify PostgreSQL shared_buffers stays lean for <1GB host."""
    pg_text = (ROOT / "postgres" / "postgresql.conf.tuned").read_text(encoding="utf-8")
    m = re.search(r"^shared_buffers\s*=\s*(\S+)", pg_text, flags=re.MULTILINE)
    if not m:
        raise AssertionError("postgresql.conf.tuned missing shared_buffers")
    sb_mb = parse_memory_mb(m.group(1))
    if sb_mb > 192:
        raise AssertionError(f"shared_buffers too high for sub-1GB VPS: {sb_mb}MB")
    return sb_mb


def verify_nginx_hardening() -> None:
    """Verify Nginx template enforces rate limiting and security headers."""
    nginx_text = (ROOT / "nginx" / "geometal-subdomains.conf.template").read_text(encoding="utf-8")
    for directive in REQUIRED_NGINX_DIRECTIVES:
        if directive not in nginx_text:
            raise AssertionError(f"Nginx template missing directive: {directive}")


def run_all_checks() -> dict[str, object]:
    systemd_budgets = verify_systemd_units()
    compose_limits = verify_compose_limits()
    pg_shared_buffers = verify_postgres_tuning()
    verify_nginx_hardening()

    total_compose_mb = sum(compose_limits.values())
    if total_compose_mb > MAX_ALLOCATED_MB:
        raise AssertionError(
            f"Allocated Compose ceiling {total_compose_mb}MB exceeds safe limit {MAX_ALLOCATED_MB}MB"
        )

    return {
        "systemd_budgets_mb": systemd_budgets,
        "compose_limits_mb": compose_limits,
        "total_compose_mb": total_compose_mb,
        "pg_shared_buffers_mb": pg_shared_buffers,
        "remaining_headroom_mb": VPS_TOTAL_MB - total_compose_mb,
    }


def main() -> int:
    summary = run_all_checks()
    print(f"FINOPS_AND_HARDENING_OK: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
