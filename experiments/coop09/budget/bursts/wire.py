"""Reuse the measured scene without changing it on disk. Check every wiring anchor."""
from pathlib import Path

SCENE = Path(__file__).resolve().parents[1] / "study"


def adapt(name, changes):
    text = (SCENE / name).read_text(encoding="utf-8")
    for old, new, expected in changes:
        if text.count(old) != expected:
            raise ValueError(f"Review changed scene: {name} anchor {old!r}")
        text = text.replace(old, new)
    return text


def csharp():
    return adapt("Probe.cs", [
        ('"all", "dirty", "bounded"', '"dirty", "cap8", "adaptive"', 1),
        ('(arm != "all" && !dirty)', '!dirty', 1),
        ('arm != "bounded"', 'arm == "dirty"', 1),
        ('arm == "bounded"', 'arm != "dirty"', 5),
        ('ObservationBudget', 'BurstBudget', 2),
        ('ObservationRequest', 'BurstRequest', 2),
        ('ObservationStep', 'BurstStep', 2),
        ('new BurstBudget(1, n, 64, 8)', 'new BurstBudget(1, n, 8, mode == "adaptive" ? Math.Max(8, (n + 5) / 6) : 8, 6)', 1),
        ('private int tick, count, bad;', 'private int tick, count, bad;\n    private long stepAt, planTime;', 1),
        ('int a = job.Actor;', 'if (count == 0) planTime = Stopwatch.GetTimestamp() - stepAt;\n        int a = job.Actor;', 1),
        ('if (arm != "dirty") report = budget.Step(tick, callback);', '''planTime = 0;
            if (arm != "dirty")
            {
                stepAt = Stopwatch.GetTimestamp();
                report = budget.Step(tick, callback);
                if (count == 0) planTime = Stopwatch.GetTimestamp() - stepAt;
            }''', 1),
        ('report.Units + report.Expired > 8', 'report.Planned != count || report.Units > budget.Ceiling', 1),
        ('budget.FullCount', 'budget.RejectedCount', 1),
        ('costs.ToString()));', '''costs.ToString(), step.RequiredUnits, step.Planned,
            step.Overloaded ? 1 : 0, planTime));''', 1),
    ])


def gdscript():
    return adapt("probe.gd", [
        ('"all", "dirty", "bounded"', '"dirty", "cap8", "adaptive"', 1),
        ('(_arm != "all" and not dirty)', 'not dirty', 1),
        ('_arm != "bounded"', '_arm == "dirty"', 1),
        ('_arm == "bounded"', '_arm != "dirty"', 5),
        ('observation_budget.gd', 'burst_budget.gd', 1),
        ('Budget.new(1, n, 64, 8)', 'Budget.new(1, n, 8, maxi(8, ceili(n / 6.0)) if mode == "adaptive" else 8, 6)', 1),
        ('var _bad: int', 'var _bad: int\nvar _step_at: int\nvar _plan_time: int', 1),
        ('var a: int = job.actor', 'if _count == 0:\n\t\t_plan_time = Time.get_ticks_usec() - _step_at\n\tvar a: int = job.actor', 1),
        ('if _arm != "dirty":\n\t\t\treport = _budget.step(t, _dispatch)',
         '_plan_time = 0\n\t\tif _arm != "dirty":\n\t\t\t_step_at = Time.get_ticks_usec()\n'
         '\t\t\treport = _budget.step(t, _dispatch)\n\t\t\tif _count == 0:\n'
         '\t\t\t\t_plan_time = Time.get_ticks_usec() - _step_at', 1),
        ('report.units + report.expired > 8', 'report.planned != _count or report.units > _budget.ceiling', 1),
        ('_budget.full_count', '_budget.rejected_count', 1),
        ('",".join(costs) if _count else "-"]))',
         '",".join(costs) if _count else "-",\n\t\t\tstep.get("required_units", 0), step.get("planned", 0),'
         ' int(step.get("overloaded", false)), _plan_time]))', 1),
    ])
