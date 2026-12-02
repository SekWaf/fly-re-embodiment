"""The whole food test's scorer (scripts/find_food_test.py summary) must not pass incomplete
batches: four eating treatment runs and no control runs once gave ``met = true``."""

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def fft(monkeypatch):
    monkeypatch.chdir(REPO)  # config() reads configs/ relative to the repository
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    sys.modules.pop("find_food_test", None)
    import find_food_test

    return find_food_test


@pytest.mark.parametrize("records_initial_yaw", [False, True])
def test_benchmark_validates_controls_and_requires_consecutive_contact(
    fft, tmp_path, records_initial_yaw
):
    import math

    import brain_food_benchmark as benchmark

    config = benchmark.settings("no-yaw", 1900, "forward-only")
    config["max_duration_s"] = 0.08
    manifest = {"status": "complete", "config": config | {"mode": "food_brain_steering"}}
    manifest_path = tmp_path / "manifest.json"
    initial_yaw = math.radians(config["spawn_yaw_deg"])
    if records_initial_yaw:
        manifest["initial_yaw_rad"] = initial_yaw
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    row = {
        "eating": False,
        "yaw_rad": initial_yaw + math.radians(1.05) if records_initial_yaw else initial_yaw,
        "food_mm": config["foods_mm"][0],
        "wind_to_rad": math.pi,
        "decided_drive": [0.43, 0.43],
        "distance_to_food_mm": 2.0,
    }
    feet = [["lf"], [], ["rf"], ["rf"]]
    rows = [
        row | {"input_time_s": 0.02 * i, "feet_on_food": contact} for i, contact in enumerate(feet)
    ]
    trace = tmp_path / "trace.jsonl"
    trace.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    assert benchmark.score(tmp_path, config, "no-yaw")["contact_s"] == 0.04
    if records_initial_yaw:
        manifest["initial_yaw_rad"] = initial_yaw + math.radians(1.05)
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with pytest.raises(ValueError, match="starting pose"):
            benchmark.score(tmp_path, config, "no-yaw")
        manifest["initial_yaw_rad"] = initial_yaw
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    rows[2]["decided_drive"] = [0.0, 1.0]
    trace.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    with pytest.raises(ValueError, match="disconnected arm"):
        benchmark.score(tmp_path, config, "no-yaw")


def test_benchmark_cannot_start_holdout_on_changed_code(fft, tmp_path, monkeypatch):
    import brain_food_benchmark as benchmark

    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    metadata = {"source": {"tree_sha256": "original-code"}}
    monkeypatch.setattr(benchmark, "environment_metadata", lambda: metadata)
    benchmark.freeze("forward-only")
    with pytest.raises(FileExistsError, match="already registered"):
        benchmark.freeze("forward-only", pfl2=True)
    metadata["source"]["tree_sha256"] = "changed-code"
    with pytest.raises(ValueError, match="frozen protocol"):
        benchmark.run("active", 1900, 8.0, "forward-only")


def test_benchmark_repeats_archived_trial_with_the_integrated_gait(fft, tmp_path, monkeypatch):
    import brain_food_benchmark as benchmark

    received = []
    monkeypatch.setattr(benchmark, "run_config", lambda *args: received.append(args))
    registration = tmp_path / "frozen.json"
    registered = {
        "benchmark_arm": "no-yaw",
        "seed": 21003,
        "diagnostic": "reflected_gait_with_plume_return",
    }
    registration.write_text(
        json.dumps({"settings": {"no-yaw-21003": registered}}), encoding="utf-8"
    )
    output = tmp_path / "run"
    benchmark.repeat_registered("no-yaw", 21003, registration, output)
    assert received == [("no-yaw", registered | {"reflected_stride_turns": True}, output)]
    with pytest.raises(ValueError, match="no matching active trial"):
        benchmark.repeat_registered("active", 21003, registration, output)


def test_benchmark_requires_both_matched_controls(fft, tmp_path, monkeypatch, capsys):
    import brain_food_benchmark as benchmark

    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(
        benchmark, "environment_metadata", lambda: {"source": {"tree_sha256": "test-code"}}
    )
    benchmark.freeze("forward-only")
    capsys.readouterr()
    incomplete = True

    def score(folder, config, arm):
        if incomplete and arm == "no-yaw" and config["seed"] == 1911:
            raise FileNotFoundError(folder)
        hit = config["seed"] < (1909 if arm == "active" else 1902)
        return {"contact_s": 2.5 if hit else None, "code_sha256": "test-code"}

    monkeypatch.setattr(benchmark, "score", score)
    benchmark.summary("forward-only")
    pending = json.loads(capsys.readouterr().out)
    assert pending["pending"]["no-yaw"] == [1911]
    assert "passed" not in pending

    incomplete = False
    benchmark.summary("forward-only")
    complete = json.loads(capsys.readouterr().out)
    assert complete["passed"] is True
    assert complete["contacts"] == {"active": 9, "blind": 2, "no-yaw": 2}
    for result in complete["paired"].values():
        assert result == {"active_only": 7, "control_only": 0, "p_value": 1 / 128}


def test_feeding_benchmark_requires_actual_meals(fft, tmp_path, monkeypatch):
    import brain_food_benchmark as benchmark

    seeds = list(range(5))
    config = {"code_sha256": "frozen", "endpoint": "eat", "minimum_active_meals": 5, "seeds": seeds}
    base = benchmark.settings("active", 1900, "forward-only")
    config["settings"] = {
        f"{arm}-{seed}": base | {"seed": seed, "benchmark_arm": arm}
        | ({"odor_blind": True} if arm == "blind" else {})
        for arm in benchmark.ARMS for seed in seeds
    }
    path = tmp_path / "frozen.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    active_ate = False

    def score(folder, config, arm):
        return {
            "contact_s": 2.0 if arm == "active" else None,
            "meals_s": [4.0] if active_ate and arm == "active" else [],
            "code_sha256": "frozen",
        }

    monkeypatch.setattr(benchmark, "score", score)
    report = benchmark.feeding_summary(path, tmp_path)
    assert report["passed"] is False
    assert report["trials_that_ate"]["active"] == 0
    active_ate = True
    report = benchmark.feeding_summary(path, tmp_path)
    assert report["passed"] is True
    assert report["trials_that_ate"] == {"active": 5, "blind": 0, "no-yaw": 0}


def fake_run(fft, root: Path, arm: str, seed: int, ate: bool, **change) -> None:
    folder = root / f"{arm}{seed}"
    folder.mkdir(parents=True)
    cfg = json.loads(json.dumps(fft.config(arm, seed))) | change | {"mode": "extra key"}
    (folder / "manifest.json").write_text(json.dumps({"status": "complete", "config": cfg}))
    (folder / "metrics.json").write_text(json.dumps({"foods_found": int(ate)}))
    rows = [{"input_time_s": 0.0, "eating": False}, {"input_time_s": 0.02, "eating": ate}]
    (folder / "trace.jsonl").write_text("\n".join(json.dumps(r) for r in rows))


def test_four_eating_runs_and_no_controls_is_incomplete_not_met(fft, tmp_path):
    for s in list(fft.SEEDS)[:4]:
        fake_run(fft, tmp_path, "full", s, ate=True)
    out = fft.summary(tmp_path, arms=("default", "full"), write=False)
    assert out["met"] == "incomplete"
    assert out["default"]["problems"] and not out["full"]["complete"]


def test_complete_matched_batch_is_judged(fft, tmp_path):
    for i, s in enumerate(fft.SEEDS):
        fake_run(fft, tmp_path, "full", s, ate=i < 4)
        fake_run(fft, tmp_path, "default", s, ate=False)
    out = fft.summary(tmp_path, arms=("default", "full"), write=False)
    assert out["met"] is True and out["full"]["trials_that_ate"] == 4
    assert out["full"]["complete"] and out["default"]["complete"]


def test_unfinished_or_mismatched_runs_make_the_batch_incomplete(fft, tmp_path):
    for s in fft.SEEDS:
        fake_run(fft, tmp_path, "full", s, ate=True)
        fake_run(fft, tmp_path, "default", s, ate=False)
    seeds = list(fft.SEEDS)
    (tmp_path / f"full{seeds[0]}" / "metrics.json").unlink()  # crashed before the end
    manifest = tmp_path / f"default{seeds[1]}" / "manifest.json"
    m = json.loads(manifest.read_text())
    m["config"]["base_drive"] = 0.99  # a different setting from the planned arm
    manifest.write_text(json.dumps(m))
    out = fft.summary(tmp_path, arms=("default", "full"), write=False)
    assert out["met"] == "incomplete"
    assert out["full"]["problems"] == {seeds[0]: "no metrics.json"}
    assert "base_drive" in out["default"]["problems"][seeds[1]]
    assert fft.check_run(tmp_path / "nowhere", "full", seeds[0]) == "missing"


def test_sixteen_seed_study_needs_half_of_them(fft, tmp_path):
    fft.use_study("confirm2")
    for i, s in enumerate(fft.SEEDS):
        fake_run(fft, tmp_path, "full8", s, ate=i < 7)
        fake_run(fft, tmp_path, "default", s, ate=False)
    out = fft.summary(tmp_path, arms=("default", "full8"), write=False)
    assert len(fft.SEEDS) == 16 and out["full8"]["trials_that_ate"] == 7
    assert out["met8"] is False  # 7 of 16 is below half
    assert fft.config("default", 1400)["food_radius_mm"] == 1.5


def test_control_study_is_judged_against_full10_and_never_when_incomplete(
    fft, tmp_path, monkeypatch
):
    fft.use_study("control2")
    ref, ctl = tmp_path / "confirm2", tmp_path / "control2"
    monkeypatch.setitem(fft.STUDIES, "confirm2", (ref, fft.STUDIES["confirm2"][1]))
    seeds = list(fft.SEEDS)
    for i, s in enumerate(seeds):
        fake_run(fft, ref, "full10", s, ate=i < 9)
        fake_run(fft, ctl, "blind10", s, ate=i < 3)
    out = fft.summary(ctl, write=False)
    assert out["smell_needed"] is True
    assert out["smell_sides_needed"] == "incomplete"  # no same10 runs
    assert fft.config("blind10", seeds[0])["odor_blind"] is True
    assert fft.config("same10", seeds[0])["same_odor_both_antennae"] is True
    assert fft.config("blind10", seeds[0])["food_radius_mm"] == 1.5
    for s in seeds:
        fake_run(fft, ctl, "same10", s, ate=s == seeds[0] or s in seeds[1:5])  # 5 of 16
    out = fft.summary(ctl, write=False)
    assert out["smell_sides_needed"] is False
    # full10's settings under control2 equal those it ran with under confirm2
    under_control = fft.config("full10", seeds[0])
    fft.use_study("confirm2")
    assert fft.config("full10", seeds[0]) == under_control


def test_turned_study_judges_smell_against_no_smell(fft, tmp_path):
    fft.use_study("turned")
    seeds = list(fft.SEEDS)
    c = fft.config("full10", seeds[0])["foods_mm"]
    assert abs(c[0][0]) < 1e-6 and c[0][1] > 13  # first sugar 90 deg to the left (even seed)
    assert fft.config("full10", seeds[1])["foods_mm"][0][1] < -13  # right (odd seed)
    for i, s in enumerate(seeds):
        fake_run(fft, tmp_path, "full10", s, ate=i < 8)
    out = fft.summary(tmp_path, write=False)
    assert out["met_turned"] == "incomplete" and out["smell_finds"] == "incomplete"
    for i, s in enumerate(seeds):
        fake_run(fft, tmp_path, "blind10", s, ate=i < 2)
    out = fft.summary(tmp_path, write=False)
    assert out["met_turned"] is True and out["smell_finds"] is True  # 8 vs 2: p = 0.03


def test_confirmation_rejects_a_meal_with_only_a_brief_touch(fft, tmp_path):
    fft.use_study("real-confirm")
    seed = fft.SEEDS[0]
    config = fft.config("real15", seed)
    blind = fft.config("blind15", seed)
    assert blind.pop("odor_blind") is True
    assert blind == config

    dt = config["coupling_s"]
    steps = round(config["eat_s"] / dt)
    for arm in fft.REAL_CONFIRM_ARMS:
        fake_run(fft, tmp_path, arm, seed, ate=True)
        rows = [{"input_time_s": 0.0, "eating": False}]
        for i in range(1, steps + 1):
            contact = arm == "real15" or i == 2
            rows.append(
                {
                    "input_time_s": i * dt,
                    "eating": True,
                    "food_index": 0,
                    "feet_on_food": ["lf"] if arm == "real15" and i == 1 else [],
                    "labellum_on_food": contact,
                    "labellum_distance_mm": 1.2,
                    "labellum_height_mm": 0.02 if contact else 0.09,
                }
            )
        rows.append({"input_time_s": (steps + 1) * dt, "eating": False, "food_index": 1, "feet_on_food": ["rf"]})
        path = tmp_path / f"{arm}{seed}" / "trace.jsonl"
        path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")

    out = fft.summary(tmp_path, seeds=[seed], write=False)
    assert out["real15"]["foods_found_total"] == 1
    assert out["blind15"]["foods_found_total"] == 0
    assert out["paired_smell_p"] == 0.5
    assert out["real15"]["first_patch_foot_contact_s"] == {seed: dt}
    assert out["blind15"]["first_patch_foot_contact_s"] == {seed: None}
    assert out["paired_first_patch_foot_contact_p_exploratory"] == 0.5


def test_viewer_can_load_confirmation_settings_without_changing_the_study(fft):
    config = fft.config("real15", 1610, study="real-confirm")
    assert fft.STUDY == "debug"
    fft.use_study("real-confirm")
    assert config == fft.config("real15", 1610)
