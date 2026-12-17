"""Apply the steering pilot scorer to the leg-loop arms."""

from run import ARMS, SEEDS, SPIKE_COLUMNS, trial_settings
from steer_pilot_score import main

if __name__ == "__main__":
    raise SystemExit(main(arms=ARMS, seeds=SEEDS, settings=trial_settings, leg_columns=SPIKE_COLUMNS))
