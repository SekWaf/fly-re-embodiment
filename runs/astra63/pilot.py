import json
import time

from runtime import HERE, build, restore, torch
from transfer import GROUPS, Fit

m, p = build("cuda", 15.0)
restore(m, "v4", 30)
f = Fit(m, p, "BF")
t0 = time.monotonic()
for i in range(16):
    loss, r = f.update()
    print(
        i,
        round(time.monotonic() - t0, 2),
        {k: round(v, 4) for k, v in loss.items()},
        torch.cuda.max_memory_allocated() / 1e9,
        flush=True,
    )
    if i in (0, 5, 10, 15):
        (HERE / f"pilot{i}.json").write_text(
            json.dumps({str(k): dict(zip(GROUPS, x)) for k, x in zip(f.trials, r)})
        )
        torch.save(m.state_dict(), HERE / f"pilot{i}.pt")
    f.optimizer.step()
    if (HERE / "STOP").exists():
        break
