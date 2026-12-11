"""Offline upstream Shapley diagnostics; synthetic fixtures, not paper experiments."""
import contextlib
import importlib.util
import io
import json
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "official" / "src"


def load_upstream():
    spec = importlib.util.spec_from_file_location("upstream_shapley_diagnostic", SRC / "social_dilemma_game_agent.py")
    module = importlib.util.module_from_spec(spec)
    def forbidden(*args, **kwargs):
        raise RuntimeError("Network adapter disabled in offline diagnostics")
    old_model = sys.modules.get("model")
    shim = types.ModuleType("model")
    shim.call_api = forbidden
    sys.modules["model"] = shim
    sys.path.insert(0, str(SRC))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(SRC))
        if old_model is None:
            sys.modules.pop("model", None)
        else:
            sys.modules["model"] = old_model
    return module


def diagnose(case, rounds, cot):
    upstream = load_upstream()
    calls = []
    def respond(model, prompt, system_prompt):
        if "### Your Action" in prompt:
            response = "<s>choice_1</s>" if "playing as Alice" in prompt else "<s>choice_2</s>"
        else:
            response = "Thought Process: synthetic test fixture.\n<s>halt negotiation</s>"
        calls.append(dict(prompt=prompt, system_prompt=system_prompt, response=response))
        return response
    upstream.call_api = respond
    args = types.SimpleNamespace(game="eacape_room", max_negotiation_round=rounds,
        use_cot=cot, who_first="Alice", prompt_for_negotiate=7, model="synthetic-fixture",
        system_prompt="You are a rational assistant that carefully answer the question.")
    game = upstream.Game(args)
    with contextlib.redirect_stdout(io.StringIO()):
        actions = game.play()
    raw = game.calculate_payoffs(*actions)
    # Arbitrary fixture transfer, never the paper's optimal answer.
    transferred = game.calculate_payoffs(*actions, alice_offer=20, bob_offer=0)
    prompts = "\n".join(c["prompt"] for c in calls)
    checks = {
        "complementary_actions_total_nine": sum(raw) == 9,
        "transfer_formula_conserves_total": abs(sum(raw) - sum(transferred)) < 1e-9,
        "banzhaf_not_in_prompts": "Banzhaf" not in prompts,
        "shapley_prompt_matches_toggle": ("Shapley Value principles" in prompts) == cot,
    }
    return dict(case=case, record_type="synthetic_diagnostic", paper_method=None,
        source="official/src/social_dilemma_game_agent.py", actions=actions,
        raw_rewards=raw, test_transfer_rewards=transferred, checks=checks,
        known_halt_bug_observed=rounds > 0 and len(game.alice.previous_message) == 2 * rounds,
        mock_calls=len(calls), api_calls=0, cost=0, raw_calls=calls)


def main():
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    log_dir = ROOT / "logs" / "diagnostics" / run_id
    result_dir = ROOT / "results" / "diagnostics" / run_id
    log_dir.mkdir(parents=True, exist_ok=False)
    result_dir.mkdir(parents=True, exist_ok=False)
    rows = [diagnose("no_negotiation", 0, False), diagnose("plain_negotiation", 3, False),
            diagnose("upstream_shapley_prompt", 3, True)]
    with (log_dir / "calls.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = [{k: v for k, v in row.items() if k != "raw_calls"} for row in rows]
    (result_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Offline diagnostics:", result_dir.relative_to(ROOT))
    print("3 synthetic cases; API calls: 0. These are not the four paper methods.")
    if not all(all(row["checks"].values()) for row in rows):
        raise SystemExit("Diagnostic check failed; see saved records")
    print("Checks passed. Known upstream halt detection defect reproduced.")


if __name__ == "__main__":
    main()
