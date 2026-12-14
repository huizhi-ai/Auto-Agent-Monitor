from __future__ import annotations

import bisect
import calendar
import datetime as dt
import time

from .adapters import canonical_project, matches_project
from .config import (
    AGENT_LABELS,
    AGENT_ORDER,
    HOME,
    get_display_user,
    load_config,
    lookup_model_rates,
    resolve_range,
)


def compute_year_calendar(all_daily_map: dict[str, dict]) -> dict:
    month_totals: dict[str, int] = {}
    for ds, info in all_daily_map.items():
        ym = ds[:7]
        month_totals[ym] = month_totals.get(ym, 0) + info["total_tokens"]

    today = dt.date.today()
    days_since_sun = (today.weekday() + 1) % 7
    current_sun = today - dt.timedelta(days=days_since_sun)
    start_sun = current_sun - dt.timedelta(weeks=52)

    weeks = []
    for w in range(53):
        col = []
        for d in range(7):
            cur_d = start_sun + dt.timedelta(days=w * 7 + d)
            ds = cur_d.isoformat()
            info = dict(
                all_daily_map.get(
                    ds,
                    {
                        "date": ds, "sessions": 0, "turns": 0,
                        "in_uncached_tokens": 0, "cache_read_tokens": 0,
                        "in_tokens": 0, "out_tokens": 0, "total_tokens": 0,
                    },
                )
            )
            info["future"] = cur_d > today
            info["month_label"] = cur_d.strftime("%b") if cur_d.day <= 7 else ""
            col.append(info)
        weeks.append(col)

    flat = [c for col in weeks for c in col if not c["future"]]
    non_zero = [c for c in flat if c["total_tokens"] > 0]
    best_day_item = max(non_zero, key=lambda c: c["total_tokens"]) if non_zero else None
    best_month = max(month_totals.items(), key=lambda x: x[1]) if month_totals else ("-", 0)

    longest_streak = 0
    cur_run = 0
    for c in flat:
        if c["total_tokens"] > 0:
            cur_run += 1
            if cur_run > longest_streak:
                longest_streak = cur_run
        else:
            cur_run = 0

    current_streak = 0
    for idx in range(len(flat) - 1, -1, -1):
        c = flat[idx]
        if c["total_tokens"] > 0:
            current_streak += 1
        elif idx == len(flat) - 1:
            continue
        else:
            break

    year_in_unc = sum(c["in_uncached_tokens"] for col in weeks for c in col if not c["future"])
    year_cache = sum(c["cache_read_tokens"] for col in weeks for c in col if not c["future"])
    year_in = sum(c["in_tokens"] for col in weeks for c in col if not c["future"])
    year_out = sum(c["out_tokens"] for col in weeks for c in col if not c["future"])
    year_tot = sum(c["total_tokens"] for col in weeks for c in col if not c["future"])

    return {
        "weeks": weeks,
        "year_in_uncached_tokens": year_in_unc,
        "year_cache_read_tokens": year_cache,
        "year_in_tokens": year_in,
        "year_out_tokens": year_out,
        "year_total_tokens": year_tot,
        "best_month": best_month[0],
        "best_month_tokens": best_month[1],
        "best_day": best_day_item["date"] if best_day_item else "-",
        "best_day_tokens": best_day_item["total_tokens"] if best_day_item else 0,
        "longest_streak": longest_streak,
        "current_streak": current_streak,
    }


def _build_day_lookup():
    tz_offset = dt.datetime.now().astimezone().utcoffset().total_seconds()
    day_str_cache: dict[int, str] = {}

    def day_of(ts: float) -> str:
        day_int = int((ts + tz_offset) // 86400)
        s = day_str_cache.get(day_int)
        if s is None:
            s = dt.datetime.fromtimestamp(ts).astimezone().strftime("%Y-%m-%d")
            day_str_cache[day_int] = s
        return s

    return day_of


def _normalize_project_kw(project_filter: str | None) -> tuple[str | None, bool]:
    if not project_filter:
        return None, False
    p = project_filter.strip()
    if not p:
        return None, False
    if p.lower().startswith("worktree:"):
        return p.lower(), True
    home_str = str(HOME)
    if p.startswith("~/"):
        p = home_str + p[1:]
    elif p == "~":
        p = home_str
    exact = p.startswith("/") or p.startswith("(") or p.lower().startswith("proxy:")
    return p.lower(), exact


def _resolve_prev_window(preset: str, start_dt: dt.datetime | None, end_dt: dt.datetime | None):
    if start_dt is None or end_dt is None:
        return None, None
    elapsed = end_dt - start_dt
    if preset == "today":
        ps = start_dt - dt.timedelta(days=1)
        return ps.timestamp(), (end_dt - dt.timedelta(days=1)).timestamp()
    if preset == "week":
        ps = start_dt - dt.timedelta(days=7)
        return ps.timestamp(), (end_dt - dt.timedelta(days=7)).timestamp()
    if preset == "month":
        prev_first = (start_dt - dt.timedelta(days=1)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return prev_first.timestamp(), (prev_first + elapsed).timestamp()
    return (start_dt - elapsed).timestamp(), start_dt.timestamp()


def compute_detected_agents(all_events: list[tuple]) -> list[dict]:
    """Identify agents actually present on this machine (with >= 1 recorded event)."""
    counts: dict[str, int] = {}
    last_ts_map: dict[str, float] = {}
    day_of = _build_day_lookup()
    for ev in all_events:
        ag = ev[1]
        counts[ag] = counts.get(ag, 0) + 1
        if ev[0] > last_ts_map.get(ag, 0.0):
            last_ts_map[ag] = ev[0]
    detected = []
    for ak in AGENT_ORDER:
        if counts.get(ak, 0) > 0:
            detected.append({
                "key": ak,
                "label": AGENT_LABELS.get(ak, ak),
                "all_time_turns": counts[ak],
                "last_active": day_of(last_ts_map[ak]),
            })
    return detected


def _compute_rolling_5h(
    all_events: list[tuple],
    all_ts: list[float],
    a_kw: str | None,
    custom_rates: dict,
    rate_cache: dict,
) -> dict:
    """Compute rolling 5-hour usage window, reset countdown, 15m burn rate, and historical P90 baseline."""
    now_ts = time.time()
    w_5h = 5 * 3600.0
    w_15m = 900.0
    start_5h = now_ts - w_5h
    start_15m = now_ts - w_15m
    start_14d = now_ts - 14 * 86400.0

    lo_14d = bisect.bisect_left(all_ts, start_14d)
    lo_5h = bisect.bisect_left(all_ts, start_5h)

    block_totals: dict[int, int] = {}
    for ev in all_events[lo_14d:]:
        if a_kw and ev[1] != a_kw:
            continue
        b_id = int(ev[0] // w_5h)
        block_totals[b_id] = block_totals.get(b_id, 0) + ev[5] + ev[6] + ev[7]

    active_blocks = sorted(v for v in block_totals.values() if v > 0)
    p90_5h_tokens = active_blocks[int(0.9 * (len(active_blocks) - 1))] if len(active_blocks) >= 3 else None

    tokens_5h = 0
    turns_5h = 0
    cost_5h = 0.0
    tokens_15m = 0
    turns_15m = 0
    oldest_5h_ts: float | None = None

    for ts, agent, model, _, _, in_unc, c_read, out_t, _ in all_events[lo_5h:]:
        if ts > now_ts:
            break
        if a_kw and agent != a_kw:
            continue
        if oldest_5h_ts is None:
            oldest_5h_ts = ts
        tot = in_unc + c_read + out_t
        tokens_5h += tot
        turns_5h += 1
        rates = rate_cache.get(model)
        if rates is None:
            rates = lookup_model_rates(model, custom_rates)
            rate_cache[model] = rates
        cost_5h += (in_unc / 1_000_000) * rates[0] + (c_read / 1_000_000) * rates[1] + (out_t / 1_000_000) * rates[2]
        if ts >= start_15m:
            tokens_15m += tot
            turns_15m += 1

    reset_in_min = None
    if oldest_5h_ts is not None:
        reset_in_min = max(0, int((oldest_5h_ts + w_5h - now_ts) // 60))

    p90_pct = round(tokens_5h / p90_5h_tokens * 100, 1) if p90_5h_tokens else None
    burn_status = "normal"
    if p90_pct is not None:
        if p90_pct >= 90:
            burn_status = "high"
        elif p90_pct >= 55:
            burn_status = "elevated"

    return {
        "tokens_5h": tokens_5h,
        "turns_5h": turns_5h,
        "cost_5h": round(cost_5h, 2),
        "tokens_15m": tokens_15m,
        "turns_15m": turns_15m,
        "tok_per_min": int(tokens_15m / 15) if tokens_15m > 0 else 0,
        "reset_in_min": reset_in_min,
        "p90_5h_tokens": p90_5h_tokens,
        "p90_pct": p90_pct,
        "status": burn_status,
    }


def _compute_subscription_roi(
    all_events: list[tuple],
    all_ts: list[float],
    subs: dict,
    custom_rates: dict,
    rate_cache: dict,
) -> list[dict]:
    if not subs:
        return []
    m_start = dt.datetime.now().astimezone().replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
    mlo = bisect.bisect_left(all_ts, m_start)
    month_costs: dict[str, float] = {}
    for ev in all_events[mlo:]:
        ag_k = ev[1]
        if ag_k not in subs:
            continue
        rates = rate_cache.get(ev[2])
        if rates is None:
            rates = lookup_model_rates(ev[2], custom_rates)
            rate_cache[ev[2]] = rates
        month_costs[ag_k] = month_costs.get(ag_k, 0.0) + (
            (ev[5] / 1_000_000) * rates[0] + (ev[6] / 1_000_000) * rates[1] + (ev[7] / 1_000_000) * rates[2]
        )

    roi_items = []
    for ag_k, sub_fee in subs.items():
        if sub_fee <= 0:
            continue
        api_val = round(month_costs.get(ag_k, 0.0), 2)
        roi_items.append({
            "agent": ag_k,
            "label": AGENT_LABELS.get(ag_k, ag_k),
            "sub_usd": round(sub_fee, 2),
            "api_equiv_usd": api_val,
            "roi_x": round(api_val / sub_fee, 1),
            "net_saved_usd": round(api_val - sub_fee, 2),
        })
    roi_items.sort(key=lambda x: x["roi_x"], reverse=True)
    return roi_items


def aggregate_events(
    all_events: list[tuple],
    all_ts: list[float],
    session_titles: dict[str, str],
    preset: str,
    start_str: str | None,
    end_str: str | None,
    project_filter: str | None,
    agent_filter: str | None,
    session_filter: str | None = None,
    cfg: dict | None = None,
    merge_wt: bool | None = None,
    detected_agents: list[dict] | None = None,
) -> dict:
    """Single-pass aggregation across KPIs, WoW/MoM deltas, burn rate, 5h window, ROI, bloat hints, and charts."""
    t0 = time.perf_counter()
    cfg = cfg or load_config()
    use_merge_wt = cfg["merge_worktrees"] if merge_wt is None else bool(merge_wt)
    custom_rates = cfg.get("model_rates") or {}
    subs = cfg.get("subscriptions") or {}
    start_dt, end_dt, label = resolve_range(preset, start_str, end_str)
    s_ts = start_dt.timestamp() if start_dt else None
    e_ts = end_dt.timestamp() if end_dt else None
    p_kw, p_exact = _normalize_project_kw(project_filter)
    a_kw = agent_filter.lower() if agent_filter else None
    s_kw = session_filter.strip() if session_filter else None
    home_str = str(HOME)
    day_of = _build_day_lookup()
    tz_offset = dt.datetime.now().astimezone().utcoffset().total_seconds()

    if detected_agents is None:
        detected_agents = compute_detected_agents(all_events)
    agent_last_active = {d["key"]: d["last_active"] for d in detected_agents}

    cal_daily: dict[str, dict] = {}
    cal_sessions: dict[str, set] = {}

    sessions_set: set[str] = set()
    turns = 0
    in_uncached_total = 0
    cache_read_total = 0
    out_tokens = 0
    exact_tokens = 0
    est_tokens = 0
    exact_turns = 0
    est_turns = 0

    agent_agg: dict[str, list] = {}
    all_agent_agg: dict[str, list] = {}
    all_sessions_set: set[str] = set()
    all_turns = 0
    all_in_unc = 0
    all_c_read = 0
    all_out_t = 0
    all_exact_turns = 0
    all_est_turns = 0
    all_est_cost = 0.0
    model_agg: dict[str, list] = {}
    daily_agg: dict[str, list] = {}
    daily_sess: dict[str, set] = {}
    proj_agg: dict[str, list] = {}
    proj_sess: dict[str, set] = {}
    sess_agg: dict[str, list] = {}
    hourly_tokens = [0] * 24
    hourly_turns = [0] * 24
    hourly_cost = [0.0] * 24

    series_model: dict[str, dict[str, list]] = {}
    series_agent: dict[str, dict[str, list]] = {}
    all_days_in_window: set[str] = set()

    cost_in = 0.0
    cost_cache = 0.0
    cost_out = 0.0
    cost_exact = 0.0
    cost_est = 0.0
    cache_saved_cost = 0.0
    rate_cache: dict[str, tuple[float, float, float]] = {}

    cal_floor = (dt.datetime.now().astimezone() - dt.timedelta(weeks=54)).timestamp()
    scan_lo = 0 if (s_ts is None or s_ts < cal_floor) else bisect.bisect_left(all_ts, cal_floor)

    for ts, agent, model, sid, wdir, in_unc, c_read, out_t, is_est in all_events[scan_lo:]:
        full_sid = f"{agent}:{sid}"
        if s_kw and full_sid != s_kw and sid != s_kw:
            continue
        if not matches_project(wdir, p_kw, p_exact, use_merge_wt, home_str):
            continue

        in_t = in_unc + c_read
        tot_t = in_t + out_t
        in_window = (s_ts is None or ts >= s_ts) and (e_ts is None or ts <= e_ts)
        agent_match = (not a_kw) or (agent == a_kw)

        if a_kw and in_window:
            rates = rate_cache.get(model)
            if rates is None:
                rates = lookup_model_rates(model, custom_rates)
                rate_cache[model] = rates
            ev_cost = (
                (in_unc / 1_000_000) * rates[0]
                + (c_read / 1_000_000) * rates[1]
                + (out_t / 1_000_000) * rates[2]
            )
            ag_all = all_agent_agg.setdefault(agent, [0, 0, 0, 0, 0, 0, 0, 0.0])
            ag_all[0] += 1; ag_all[1] += in_unc; ag_all[2] += c_read; ag_all[3] += out_t; ag_all[4] += tot_t
            if is_est:
                ag_all[6] += 1
                all_est_turns += 1
            else:
                ag_all[5] += 1
                all_exact_turns += 1
            ag_all[7] += ev_cost
            all_sessions_set.add(full_sid)
            all_turns += 1
            all_in_unc += in_unc
            all_c_read += c_read
            all_out_t += out_t
            all_est_cost += ev_cost

        if not agent_match:
            continue

        day_str = day_of(ts)

        cd = cal_daily.get(day_str)
        if cd is None:
            cd = {
                "date": day_str, "sessions": 0, "turns": 0,
                "in_uncached_tokens": 0, "cache_read_tokens": 0,
                "in_tokens": 0, "out_tokens": 0, "total_tokens": 0,
            }
            cal_daily[day_str] = cd
            cal_sessions[day_str] = set()
        cd["turns"] += 1
        cd["in_uncached_tokens"] += in_unc
        cd["cache_read_tokens"] += c_read
        cd["in_tokens"] += in_t
        cd["out_tokens"] += out_t
        cd["total_tokens"] += tot_t
        cal_sessions[day_str].add(full_sid)

        if not in_window:
            continue

        rates = rate_cache.get(model)
        if rates is None:
            rates = lookup_model_rates(model, custom_rates)
            rate_cache[model] = rates
        r_in, r_cache, r_out = rates
        ev_c_in = (in_unc / 1_000_000) * r_in
        ev_c_cache = (c_read / 1_000_000) * r_cache
        ev_c_out = (out_t / 1_000_000) * r_out
        ev_cost = ev_c_in + ev_c_cache + ev_c_out
        cache_saved_cost += (c_read / 1_000_000) * max(0.0, r_in - r_cache)

        cost_in += ev_c_in
        cost_cache += ev_c_cache
        cost_out += ev_c_out
        if is_est:
            cost_est += ev_cost
        else:
            cost_exact += ev_cost

        hr = int((ts + tz_offset) // 3600) % 24
        hourly_tokens[hr] += tot_t
        hourly_turns[hr] += 1
        hourly_cost[hr] += ev_cost

        sessions_set.add(full_sid)
        turns += 1
        in_uncached_total += in_unc
        cache_read_total += c_read
        out_tokens += out_t
        if is_est:
            est_tokens += tot_t
            est_turns += 1
        else:
            exact_tokens += tot_t
            exact_turns += 1
        all_days_in_window.add(day_str)

        ag = agent_agg.setdefault(agent, [0, 0, 0, 0, 0, 0, 0, 0.0])
        ag[0] += 1; ag[1] += in_unc; ag[2] += c_read; ag[3] += out_t; ag[4] += tot_t
        if is_est:
            ag[6] += 1
        else:
            ag[5] += 1
        ag[7] += ev_cost

        m_key = f"[{agent}] {model}"
        md = model_agg.setdefault(m_key, [0, 0, 0, 0, 0, 0.0])
        md[0] += 1; md[1] += in_unc; md[2] += c_read; md[3] += out_t; md[4] += tot_t; md[5] += ev_cost

        dl = daily_agg.setdefault(day_str, [0, 0, 0, 0, 0])
        dl[0] += 1; dl[1] += in_unc; dl[2] += c_read; dl[3] += out_t; dl[4] += tot_t
        daily_sess.setdefault(day_str, set()).add(full_sid)

        p_key = canonical_project(wdir, use_merge_wt, home_str)
        pr = proj_agg.setdefault(p_key, [0, 0, 0, 0, 0, 0.0])
        pr[0] += 1; pr[1] += in_unc; pr[2] += c_read; pr[3] += out_t; pr[4] += tot_t; pr[5] += ev_cost
        proj_sess.setdefault(p_key, set()).add(full_sid)

        a_lbl = AGENT_LABELS.get(agent, agent)
        sa_row = sess_agg.get(full_sid)
        if sa_row is None:
            sa_row = [a_lbl, sid, wdir, 0, 0, 0, 0, 0, 0.0, ts, 0]
            sess_agg[full_sid] = sa_row
        sa_row[3] += 1; sa_row[4] += in_unc; sa_row[5] += c_read; sa_row[6] += out_t; sa_row[7] += tot_t
        sa_row[8] += ev_cost
        if ts > sa_row[9]:
            sa_row[9] = ts
        if is_est:
            sa_row[10] += 1

        sm = series_model.setdefault(model, {})
        sm_d = sm.get(day_str)
        if sm_d is None:
            sm[day_str] = [tot_t, ev_cost, 1]
        else:
            sm_d[0] += tot_t; sm_d[1] += ev_cost; sm_d[2] += 1

        sa = series_agent.setdefault(a_lbl, {})
        sa_d = sa.get(day_str)
        if sa_d is None:
            sa[day_str] = [tot_t, ev_cost, 1]
        else:
            sa_d[0] += tot_t; sa_d[1] += ev_cost; sa_d[2] += 1

    for ds, sset in cal_sessions.items():
        cal_daily[ds]["sessions"] = len(sset)

    in_tokens = in_uncached_total + cache_read_total
    total_tokens = in_tokens + out_tokens
    est_cost = cost_in + cost_cache + cost_out

    prev_s_ts, prev_e_ts = _resolve_prev_window(preset, start_dt, end_dt)
    prev_tokens = 0
    prev_cost = 0.0
    prev_turns = 0
    delta_tokens_pct = None
    delta_cost_pct = None
    if prev_s_ts is not None and prev_e_ts is not None:
        plo = bisect.bisect_left(all_ts, prev_s_ts)
        phi = bisect.bisect_left(all_ts, prev_e_ts)
        for ts, agent, model, sid, wdir, in_unc, c_read, out_t, _ in all_events[plo:phi]:
            if a_kw and agent != a_kw:
                continue
            full_sid = f"{agent}:{sid}"
            if s_kw and full_sid != s_kw and sid != s_kw:
                continue
            if not matches_project(wdir, p_kw, p_exact, use_merge_wt, home_str):
                continue
            rates = rate_cache.get(model)
            if rates is None:
                rates = lookup_model_rates(model, custom_rates)
                rate_cache[model] = rates
            r_in, r_cache, r_out = rates
            prev_tokens += in_unc + c_read + out_t
            prev_cost += (in_unc / 1_000_000) * r_in + (c_read / 1_000_000) * r_cache + (out_t / 1_000_000) * r_out
            prev_turns += 1
        if prev_tokens > 0:
            delta_tokens_pct = round((total_tokens - prev_tokens) / prev_tokens * 100, 1)
        if prev_cost > 0:
            delta_cost_pct = round((est_cost - prev_cost) / prev_cost * 100, 1)

    burn_rate = None
    budget_usd = float(cfg.get("monthly_budget_usd") or 0.0)
    if preset == "month":
        now_dt = dt.datetime.now().astimezone()
        m_start = now_dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        days_in_month = calendar.monthrange(now_dt.year, now_dt.month)[1]
        days_elapsed = max(0.25, (now_dt - m_start).total_seconds() / 86400.0)
        proj_tokens = int((total_tokens / days_elapsed) * days_in_month)
        proj_cost = round((est_cost / days_elapsed) * days_in_month, 2)
        burn_rate = {
            "days_elapsed": round(days_elapsed, 1),
            "days_in_month": days_in_month,
            "daily_avg_tokens": int(total_tokens / days_elapsed),
            "daily_avg_cost": round(est_cost / days_elapsed, 2),
            "projected_tokens": proj_tokens,
            "projected_cost": proj_cost,
            "budget_usd": budget_usd,
            "budget_used_pct": round(est_cost / budget_usd * 100, 1) if budget_usd > 0 else None,
            "budget_proj_pct": round(proj_cost / budget_usd * 100, 1) if budget_usd > 0 else None,
        }

    rolling_5h = _compute_rolling_5h(all_events, all_ts, a_kw, custom_rates, rate_cache)
    subscription_roi = _compute_subscription_roi(all_events, all_ts, subs, custom_rates, rate_cache)

    peak_hour = max(range(24), key=lambda h: hourly_tokens[h]) if turns else None

    agents_list = sorted([[k, *v[:7], round(v[7], 2)] for k, v in agent_agg.items()], key=lambda x: x[5], reverse=True)
    if a_kw:
        agents_overview = sorted([[k, *v[:7], round(v[7], 2)] for k, v in all_agent_agg.items()], key=lambda x: x[5], reverse=True)
        all_summary = {
            "sessions": len(all_sessions_set),
            "turns": all_turns,
            "in_uncached_tokens": all_in_unc,
            "cache_read_tokens": all_c_read,
            "out_tokens": all_out_t,
            "total_tokens": all_in_unc + all_c_read + all_out_t,
            "exact_turns": all_exact_turns,
            "est_turns": all_est_turns,
            "est_cost": round(all_est_cost, 2),
        }
    else:
        agents_overview = agents_list
        all_summary = {
            "sessions": len(sessions_set),
            "turns": turns,
            "in_uncached_tokens": in_uncached_total,
            "cache_read_tokens": cache_read_total,
            "out_tokens": out_tokens,
            "total_tokens": total_tokens,
            "exact_turns": exact_turns,
            "est_turns": est_turns,
            "est_cost": round(est_cost, 2),
        }
    models_list = sorted([[k, *v[:5], round(v[5], 2)] for k, v in model_agg.items()], key=lambda x: x[5], reverse=True)
    daily_list = sorted([[k, len(daily_sess[k]), *v] for k, v in daily_agg.items()], key=lambda x: x[0], reverse=True)
    projects_list = sorted(
        [[k, len(proj_sess[k]), *v[:5], round(v[5], 2)] for k, v in proj_agg.items()],
        key=lambda x: x[6],
        reverse=True,
    )
    sessions_ranked = sorted(sess_agg.items(), key=lambda x: x[1][7], reverse=True)[:25]
    sessions_top = []
    for full_sid, row in sessions_ranked:
        s_turns = row[3]
        avg_ctx = int((row[4] + row[5]) / s_turns) if s_turns else 0
        bloat_level = "high" if (s_turns >= 30 and avg_ctx >= 120_000) else ("med" if (s_turns >= 50 and avg_ctx >= 80_000) else "")
        sessions_top.append([
            full_sid,
            row[0],
            session_titles.get(full_sid) or row[1][:12],
            row[2].replace(home_str, "~"),
            s_turns,
            row[4],
            row[5],
            row[6],
            row[7],
            round(row[8], 2),
            dt.datetime.fromtimestamp(row[9]).astimezone().strftime("%m-%d %H:%M"),
            row[10] == s_turns,
            avg_ctx,
            bloat_level,
        ])

    sorted_days = sorted(all_days_in_window)
    if sorted_days:
        d0 = dt.date.fromisoformat(sorted_days[0])
        d1 = dt.date.fromisoformat(sorted_days[-1])
        if (d1 - d0).days <= 90:
            sorted_days = [(d0 + dt.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]

    model_tot_by_name = {mn: sum(v[0] for v in day_map.values()) for mn, day_map in series_model.items()}
    ranked_models = [k for k, _ in sorted(model_tot_by_name.items(), key=lambda x: x[1], reverse=True)]
    top_models = ranked_models[:6]
    other_models = ranked_models[6:]

    def _build_series_item(name: str, day_map: dict[str, list]):
        return {
            "name": name,
            "values": [day_map[d][0] if d in day_map else 0 for d in sorted_days],
            "costs": [round(day_map[d][1], 2) if d in day_map else 0.0 for d in sorted_days],
            "turns": [day_map[d][2] if d in day_map else 0 for d in sorted_days],
        }

    chart_series = [_build_series_item(mn, series_model.get(mn, {})) for mn in top_models]
    if other_models:
        chart_series.append(
            {
                "name": "Other",
                "values": [sum(series_model[mn][d][0] for mn in other_models if d in series_model[mn]) for d in sorted_days],
                "costs": [round(sum(series_model[mn][d][1] for mn in other_models if d in series_model[mn]), 2) for d in sorted_days],
                "turns": [sum(series_model[mn][d][2] for mn in other_models if d in series_model[mn]) for d in sorted_days],
            }
        )
    chart_model = {"days": sorted_days, "series": chart_series}

    chart_agent = {
        "days": sorted_days,
        "series": [
            _build_series_item(AGENT_LABELS[ak], series_agent[AGENT_LABELS[ak]])
            for ak in AGENT_ORDER
            if AGENT_LABELS[ak] in series_agent
        ],
    }

    return {
        "label": label,
        "user_label": get_display_user(cfg),
        "compute_ms": round((time.perf_counter() - t0) * 1000, 2),
        "sessions": len(sessions_set),
        "turns": turns,
        "in_uncached_tokens": in_uncached_total,
        "cache_read_tokens": cache_read_total,
        "in_tokens": in_tokens,
        "out_tokens": out_tokens,
        "total_tokens": total_tokens,
        "exact_tokens": exact_tokens,
        "est_tokens": est_tokens,
        "exact_turns": exact_turns,
        "est_turns": est_turns,
        "avg_ctx_per_turn": int(in_tokens / turns) if turns else 0,
        "avg_out_per_turn": int(out_tokens / turns) if turns else 0,
        "est_cost": round(est_cost, 2),
        "cost_in": round(cost_in, 2),
        "cost_cache": round(cost_cache, 2),
        "cost_out": round(cost_out, 2),
        "cost_exact": round(cost_exact, 2),
        "cost_est": round(cost_est, 2),
        "cache_saved_cost": round(cache_saved_cost, 2),
        "prev_tokens": prev_tokens,
        "prev_cost": round(prev_cost, 2),
        "prev_turns": prev_turns,
        "delta_tokens_pct": delta_tokens_pct,
        "delta_cost_pct": delta_cost_pct,
        "burn_rate": burn_rate,
        "rolling_5h": rolling_5h,
        "subscription_roi": subscription_roi,
        "agent_last_active": agent_last_active,
        "detected_agents": detected_agents,
        "hourly_24": {
            "tokens": hourly_tokens,
            "turns": hourly_turns,
            "costs": [round(c, 2) for c in hourly_cost],
            "peak_hour": peak_hour,
        },
        "config": {
            "monthly_budget_usd": budget_usd,
            "merge_worktrees": use_merge_wt,
            "display_name": cfg.get("display_name") or "",
            "subscriptions": subs,
        },
        "agents": agents_list,
        "agents_overview": agents_overview,
        "all_summary": all_summary,
        "models": models_list,
        "daily": daily_list[:90],
        "projects": projects_list[:40],
        "sessions_top": sessions_top,
        "calendar": compute_year_calendar(cal_daily),
        "chart_model": chart_model,
        "chart_agent": chart_agent,
    }


def iter_matched_events(
    all_events: list[tuple],
    all_ts: list[float],
    preset: str,
    start_str: str | None,
    end_str: str | None,
    project_filter: str | None,
    agent_filter: str | None,
    date_str: str | None = None,
    query_str: str | None = None,
    session_filter: str | None = None,
    merge_wt: bool = True,
) -> list[tuple]:
    """O(log N) range slice on pre-sorted raw event tuples, returning newest-first matches."""
    if date_str:
        start_dt, end_dt, _ = resolve_range("custom", date_str, date_str)
    else:
        start_dt, end_dt, _ = resolve_range(preset, start_str, end_str)
    s_ts = start_dt.timestamp() if start_dt else None
    e_ts = end_dt.timestamp() if end_dt else None

    lo = bisect.bisect_left(all_ts, s_ts) if s_ts is not None else 0
    hi = bisect.bisect_right(all_ts, e_ts) if e_ts is not None else len(all_events)

    p_kw, p_exact = _normalize_project_kw(project_filter)
    a_kw = agent_filter.lower() if agent_filter else None
    s_kw = session_filter.strip() if session_filter else None
    q_kw = query_str.strip().lower() if query_str else None
    home_str = str(HOME)
    day_of = _build_day_lookup()

    matched: list[tuple] = []
    for idx in range(hi - 1, lo - 1, -1):
        ev = all_events[idx]
        ts, agent, model, sid, wdir, in_unc, c_read, out_t, is_est = ev
        if a_kw and agent != a_kw:
            continue
        full_sid = f"{agent}:{sid}"
        if s_kw and full_sid != s_kw and sid != s_kw:
            continue
        if not matches_project(wdir, p_kw, p_exact, merge_wt, home_str):
            continue

        if q_kw:
            a_lbl = AGENT_LABELS.get(agent, agent)
            wdisp = wdir.replace(home_str, "~")
            day_s = day_of(ts)
            if (
                q_kw not in day_s
                and q_kw not in a_lbl.lower()
                and q_kw not in model.lower()
                and q_kw not in wdisp.lower()
                and q_kw not in sid.lower()
            ):
                continue
        matched.append(ev)

    return matched


def query_events(
    all_events: list[tuple],
    all_ts: list[float],
    preset: str,
    start_str: str | None,
    end_str: str | None,
    project_filter: str | None,
    agent_filter: str | None,
    date_str: str | None = None,
    query_str: str | None = None,
    session_filter: str | None = None,
    merge_wt: bool = True,
) -> list[tuple]:
    """O(log N) range slice on pre-sorted events, returning formatted newest-first rows."""
    home_str = str(HOME)
    raw = iter_matched_events(
        all_events, all_ts, preset, start_str, end_str,
        project_filter, agent_filter, date_str, query_str, session_filter, merge_wt,
    )
    return [
        (
            ts,
            AGENT_LABELS.get(agent, agent),
            model,
            wdir.replace(home_str, "~"),
            in_unc,
            c_read,
            out_t,
            in_unc + c_read + out_t,
            is_est,
        )
        for ts, agent, model, sid, wdir, in_unc, c_read, out_t, is_est in raw
    ]
