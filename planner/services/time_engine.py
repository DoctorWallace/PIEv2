from math import ceil

def batched_cycles(n_items: int, batch_size: int) -> int:
    return (n_items + max(1, batch_size) - 1) // max(1, batch_size)

def calc_task_times(tech, n_items: int, batch_sz: int, unattended: float):
    cycles = batched_cycles(n_items, batch_sz)
    calendar = cycles * (tech.setup_hr + tech.duration_hr)
    hotcell = calendar if tech.hotcell else 0.0
    u = min(max(unattended, 0.0), 1.0)
    operator = calendar * (1.0 - u)
    return {
        "tech_id": tech.tech_id,
        "technique": tech.technique,
        "stage": tech.stage,
        "category": tech.category,
        "hotcell": tech.hotcell,
        "n_batches": cycles,
        "setup_hr": tech.setup_hr,
        "duration_hr": tech.duration_hr,
        "calendar_hr": calendar,
        "hotcell_hr": hotcell,
        "operator_hr": operator,
        "unattended_frac": u,
        "notes": tech.notes,
    }

def compute_route(route_steps, n_samples: int):
    rows = []
    for step in route_steps:
        rows.append(
            calc_task_times(step.technique, n_samples, step.batch_size, step.unattended_frac)
        )
    tot_cal = sum(r["calendar_hr"] for r in rows)
    tot_hot = sum(r["hotcell_hr"] for r in rows)
    tot_opr = sum(r["operator_hr"] for r in rows)
    return rows, {"calendar_hr": tot_cal, "hotcell_hr": tot_hot, "operator_hr": tot_opr}

def estimate_cells_needed(total_hotcell_hr: float, avail_hr_per_cell: float) -> float:
    if avail_hr_per_cell <= 0: 
        return float("inf")
    return total_hotcell_hr / avail_hr_per_cell
