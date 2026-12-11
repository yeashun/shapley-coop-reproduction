"""Offline environment inventory, not an API connectivity/authentication test."""
import importlib.metadata
import json
import os
import platform
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    packages = {}
    for name in ("openai", "anthropic", "tqdm", "numpy", "python-dotenv"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    result = dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),
        python=platform.python_version(),
        python_310=platform.python_version_tuple()[:2] == ("3", "10"),
        conda_on_path=shutil.which("conda") is not None, packages=packages,
        api_key_present_in_process=bool(os.getenv("DEEPSEEK_API_KEY")),
        network_call_made=False, authentication_verified=False,
        requested_model_in_upstream="deepseek-chat", actual_model_version=None,
        status="offline_inventory_only")
    out_dir = ROOT / "results" / "preflight"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
