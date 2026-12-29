"""Offline image-ingest simulator. Each rollout replaces the running configuration."""
import copy
import heapq
import json
from pathlib import Path

MIB = 1024 * 1024


def admits(config, tenant, size):
    limit = config["upload_limit_mib"].get(tenant, 0)
    if type(limit) is not int or limit < 0:
        raise ValueError("upload limits must be non-negative integers")
    return 0 < size <= limit * MIB


def metrics(config, batch=1):
    """Serve 100 uploads with a constant mean rate and configurable burst size."""
    workers = config["workers"]
    if type(workers) is not int or not 1 <= workers <= 4:
        raise ValueError("workers must be an integer from 1 to 4")
    free = [0] * workers
    elapsed = []
    timeouts = 0
    for index in range(100):
        arrival = (index // batch) * batch * 6
        if not admits(config, "public", MIB // 2):
            continue
        end = max(heapq.heappop(free), arrival) + 18
        heapq.heappush(free, end)
        if end - arrival > config["proxy_deadline_ms"]:
            timeouts += 1
        else:
            elapsed.append(end - arrival)
    # Nearest rank over completed requests. The acceptance check also requires all 100.
    rank = (95 * len(elapsed) + 99) // 100
    boundaries = {}
    for tenant, limit in (("public", MIB), ("partner", 4 * MIB)):
        boundaries[tenant] = {
            "at_limit": admits(config, tenant, limit),
            "one_byte_above": admits(config, tenant, limit + 1),
        }
    return {
        "completed": len(elapsed),
        "timeouts": timeouts,
        "p95_ms": sorted(elapsed)[rank - 1] if elapsed else None,
        "upload_probes": boundaries,
        "log_level": config["log_level"],
        "workers": workers,
    }


def preview(live, desired):
    state = copy.deepcopy(live)
    result = {"current": metrics(state)}
    for number in (1, 2):
        state = copy.deepcopy(desired)
        result[f"rollout_{number}"] = metrics(state, batch=1 if number == 1 else 4)
    return result


if __name__ == "__main__":
    config_dir = Path(__file__).resolve().parent / "config"
    live, desired = (json.loads((config_dir / f"{name}.json").read_text(encoding="utf-8"))
                     for name in ("live", "desired"))
    print(json.dumps(preview(live, desired), indent=2))
