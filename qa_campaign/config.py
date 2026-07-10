import os

from google.genai import types


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in ("0", "false", "no", "off", "")

#----------------------models------------------
WORKER_MODEL = os.getenv("QA_WORKER_MODEL", "gemini-2.5-flash")
REPORT_MODEL = os.getenv("QA_REPORT_MODEL", "gemini-2.5-pro")


# --- HTTP / API -------------------------------------------------------------
DEFAULT_HTTP_TIMEOUT = int(os.getenv("QA_HTTP_TIMEOUT", "30"))

# --- Callbacks / webhooks ---------------------------------------------------
DEFAULT_CALLBACK_PORT = int(os.getenv("QA_CALLBACK_PORT", "8085"))

# --- Reports ----------------------------------------------------------------
REPORTS_DIR = os.getenv("QA_REPORTS_DIR", "reports")

# --- Web (Playwright MCP) ---------------------------------------------------
PLAYWRIGHT_HEADLESS = _flag("QA_PLAYWRIGHT_HEADLESS", True)


# --- Concurrency caps (how many jobs run at once inside one wave) ------------
# The planner runs each dependency wave in batches so it never launches more
# jobs than the machine can handle. Defaults are auto-sized from the detected
# CPU/RAM with a safety margin; in a container (serverless / Kubernetes) the
# cgroup limits are honoured, and you can pin exact values with the env vars
# below to scale up or down for the pod's resources.
#
#   QA_MAX_PARALLEL_WEB  - max concurrent web jobs (each = one real browser)
#   QA_MAX_PARALLEL_API  - max concurrent api jobs (light, IO-bound)
#   QA_SAFETY_MARGIN     - fraction of resources we allow ourselves (0..1)
#   QA_BROWSER_RAM_GB    - assumed memory footprint of one headless browser

# Use at most this fraction of the detected resources, leaving headroom.
SAFETY_MARGIN = float(os.getenv("QA_SAFETY_MARGIN", "0.75"))
# Rough memory a single headless Chromium needs; used to size the web cap.
_BROWSER_RAM_GB = float(os.getenv("QA_BROWSER_RAM_GB", "0.45"))


def _cgroup_cpu_limit() -> float | None:
    """CPU quota assigned by the container runtime (cgroup v2 then v1)."""
    try:
        with open("/sys/fs/cgroup/cpu.max", encoding="utf-8") as fh:
            quota, period = fh.read().split()
        if quota != "max":
            return max(1.0, float(quota) / float(period))
    except (OSError, ValueError):
        pass
    try:
        with open("/sys/fs/cgroup/cpu/cpu.cfs_quota_us", encoding="utf-8") as fh:
            quota = int(fh.read())
        with open("/sys/fs/cgroup/cpu/cpu.cfs_period_us", encoding="utf-8") as fh:
            period = int(fh.read())
        if quota > 0 and period > 0:
            return max(1.0, quota / period)
    except (OSError, ValueError):
        pass
    return None


def _detect_cpus() -> int:
    """Usable CPUs, honouring container limits and CPU affinity."""
    limit = _cgroup_cpu_limit()
    if limit is not None:
        return max(1, int(limit))
    try:
        return max(1, len(os.sched_getaffinity(0)))  # Linux: respects affinity
    except AttributeError:
        return max(1, os.cpu_count() or 1)


def _cgroup_mem_limit_gb() -> float | None:
    """Memory limit assigned by the container runtime (cgroup v2 then v1)."""
    for path in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            with open(path, encoding="utf-8") as fh:
                raw = fh.read().strip()
        except OSError:
            continue
        if raw and raw != "max":
            try:
                val = int(raw)
            except ValueError:
                continue
            if 0 < val < (1 << 62):  # v1 uses a huge sentinel when unlimited
                return val / 1024 ** 3
    return None


def _detect_ram_gb() -> float | None:
    """Memory budget: the container limit if set, else the host's free RAM."""
    cg = _cgroup_mem_limit_gb()
    if cg is not None:
        return cg
    try:
        import psutil

        return psutil.virtual_memory().available / 1024 ** 3
    except Exception:  # noqa: BLE001 - psutil optional; fall back to CPU-only
        return None


def _auto_web_parallel() -> int:
    """Default web cap: bounded by CPUs and by the RAM budget for browsers."""
    cap = _detect_cpus()
    ram = _detect_ram_gb()
    if ram:
        cap = min(cap, int((ram * SAFETY_MARGIN) / _BROWSER_RAM_GB))
    return max(1, cap)


def _auto_api_parallel() -> int:
    """Default api cap: api jobs are light/IO-bound, so allow several per core."""
    return max(2, min(_detect_cpus() * 4, 16))


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if not raw or not raw.strip():
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


MAX_PARALLEL_WEB = _int_env("QA_MAX_PARALLEL_WEB", _auto_web_parallel())
MAX_PARALLEL_API = _int_env("QA_MAX_PARALLEL_API", _auto_api_parallel())


# --- Generation tuning ------------------------------------------------------
# Executors must be deterministic/reliable (temperature 0).
RELIABLE_GEN_CONFIG = types.GenerateContentConfig(temperature=0.0)