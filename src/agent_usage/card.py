from __future__ import annotations

import html

from .config import AGENT_LABELS, fmt_kmb


def render_share_svg(d: dict, theme: str = "light", lang: str = "en", agent_filter: str | None = None) -> str:
    """Render a clean, self-contained 840x400 SVG summary card suitable for README or social sharing."""
    dark = theme == "dark"
    zh = lang == "zh"

    bg = "#0c0c0e" if dark else "#ffffff"
    surface = "#151518" if dark else "#f7f7f6"
    border = "#27272a" if dark else "#e6e5e2"
    text = "#f4f4f5" if dark else "#18181b"
    muted = "#a1a1aa" if dark else "#71717a"
    pill_bg = "#1e293b" if dark else "#eef4ff"
    pill_fg = "#93c5fd" if dark else "#1e3a8a"
    c_scale = (
        ["#1f1f24", "#17345e", "#1d55a6", "#2a85ff", "#60a5fa"]
        if dark
        else ["#ededec", "#b5d5ff", "#6eb0ff", "#2a85ff", "#0066ff"]
    )
    accent_green = "#34d399" if dark else "#10b981"

    win_lbl = html.escape(str(d.get("label") or ""))
    ag_lbl = AGENT_LABELS.get(agent_filter, "") if agent_filter else ""
    subtitle = f"{win_lbl}" + (f" · {html.escape(ag_lbl)}" if ag_lbl else (" · 全端汇总" if zh else " · All Agents"))
    title_txt = "AI Agent 用量战报" if zh else "AI Agent Usage Summary"
    local_badge = "100% 本地离线统计" if zh else "100% Local-First"

    tot_tok = fmt_kmb(int(d.get("total_tokens") or 0))
    est_cost = f"${float(d.get('est_cost') or 0.0):.2f}"
    in_t = int(d.get("in_tokens") or 0)
    cr_t = int(d.get("cache_read_tokens") or 0)
    hit_pct = f"{(cr_t / in_t * 100):.1f}%" if in_t else "0.0%"
    saved_cost = f"${float(d.get('cache_saved_cost') or 0.0):.2f}"
    sess_cnt = int(d.get("sessions") or 0)
    turns_cnt = int(d.get("turns") or 0)

    k1_lbl = html.escape("总 Token 消耗" if zh else "Total Tokens")
    k2_lbl = html.escape("参考 API 折算" if zh else "Ref. API Value")
    k3_lbl = html.escape("缓存命中节省" if zh else "Cache Efficiency")
    k4_lbl = html.escape("活跃会话与轮次" if zh else "Sessions & Turns")
    k3_sub = html.escape(f"省 ~{saved_cost}" if zh else f"Saved ~{saved_cost}")
    k4_val = html.escape(f"{sess_cnt} · {turns_cnt}")

    # 28-week trailing mini heatmap inside SVG
    weeks = ((d.get("calendar") or {}).get("weeks") or [])[-28:]
    max_v = 1
    for col in weeks:
        for cell in col:
            if not cell.get("future") and cell.get("total_tokens", 0) > max_v:
                max_v = cell["total_tokens"]

    hm_rects = []
    hm_x0 = 32
    hm_y0 = 216
    cell_sz = 12
    cell_gap = 4
    for wi, col in enumerate(weeks):
        for di, cell in enumerate(col[:7]):
            if cell.get("future"):
                continue
            v = cell.get("total_tokens", 0)
            lvl = 0
            if v > 0:
                r = v / max_v
                lvl = 4 if r >= 0.65 else 3 if r >= 0.35 else 2 if r >= 0.12 else 1
            x = hm_x0 + wi * (cell_sz + cell_gap)
            y = hm_y0 + di * (cell_sz + cell_gap)
            hm_rects.append(f'<rect x="{x}" y="{y}" width="{cell_sz}" height="{cell_sz}" rx="2.5" fill="{c_scale[lvl]}"/>')

    # Top 3 agents / models summary on the right of heatmap
    top_agents = (d.get("agents_overview") or d.get("agents") or [])[:4]
    right_x = 502
    right_rows = []
    max_ag_tok = max([1] + [a[5] for a in top_agents])
    right_title = "分端分布 Top" if zh else "Top Agents"
    for idx, ag in enumerate(top_agents):
        ry = 228 + idx * 28
        name = html.escape(AGENT_LABELS.get(ag[0], ag[0]))
        val_txt = html.escape(f"{fmt_kmb(ag[5])} · ${ag[8]:.2f}")
        bar_w = max(8, int(298 * (ag[5] / max_ag_tok)))
        right_rows.append(
            f'<text x="{right_x}" y="{ry}" font-size="12" font-weight="600" fill="{text}">{name}</text>'
            f'<text x="800" y="{ry}" font-size="12" font-weight="600" fill="{muted}" text-anchor="end">{val_txt}</text>'
            f'<rect x="{right_x}" y="{ry + 6}" width="298" height="4" rx="2" fill="{c_scale[0]}"/>'
            f'<rect x="{right_x}" y="{ry + 6}" width="{bar_w}" height="4" rx="2" fill="{c_scale[3] if idx == 0 else accent_green}"/>'
        )

    hm_title = "近 28 周活跃热力图" if zh else "28-Week Activity Heatmap"
    footer_txt = "github.com/jinjunlee/convergentai-agent-usage · Generated locally"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="400" viewBox="0 0 840 400" role="img" aria-label="{title_txt}">
  <style>
    * {{ font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "SF Pro Text", "Segoe UI", sans-serif; }}
  </style>
  <rect x="0.5" y="0.5" width="839" height="399" rx="16" fill="{bg}" stroke="{border}"/>
  <text x="32" y="42" font-size="20" font-weight="700" fill="{text}">⚡ {title_txt}</text>
  <text x="32" y="64" font-size="13" fill="{muted}">{subtitle}</text>
  <rect x="656" y="24" width="152" height="26" rx="13" fill="{pill_bg}"/>
  <text x="732" y="41" font-size="11.5" font-weight="600" fill="{pill_fg}" text-anchor="middle">{local_badge}</text>

  <rect x="32" y="84" width="182" height="84" rx="12" fill="{surface}" stroke="{border}"/>
  <text x="48" y="108" font-size="11.5" fill="{muted}">{k1_lbl}</text>
  <text x="48" y="142" font-size="24" font-weight="700" fill="{text}">{tot_tok}</text>

  <rect x="230" y="84" width="182" height="84" rx="12" fill="{surface}" stroke="{border}"/>
  <text x="246" y="108" font-size="11.5" fill="{muted}">{k2_lbl}</text>
  <text x="246" y="142" font-size="24" font-weight="700" fill="{text}">{est_cost}</text>

  <rect x="428" y="84" width="182" height="84" rx="12" fill="{surface}" stroke="{border}"/>
  <text x="444" y="108" font-size="11.5" fill="{muted}">{k3_lbl}</text>
  <text x="444" y="140" font-size="22" font-weight="700" fill="{accent_green}">{hit_pct}</text>
  <text x="444" y="157" font-size="11" fill="{muted}">{k3_sub}</text>

  <rect x="626" y="84" width="182" height="84" rx="12" fill="{surface}" stroke="{border}"/>
  <text x="642" y="108" font-size="11.5" fill="{muted}">{k4_lbl}</text>
  <text x="642" y="142" font-size="21" font-weight="700" fill="{text}">{k4_val}</text>

  <text x="32" y="200" font-size="12" font-weight="600" fill="{muted}">{hm_title}</text>
  {"".join(hm_rects)}

  <text x="{right_x}" y="200" font-size="12" font-weight="600" fill="{muted}">{right_title}</text>
  {"".join(right_rows)}

  <line x1="32" y1="354" x2="808" y2="354" stroke="{border}"/>
  <text x="32" y="378" font-size="11.5" fill="{muted}">{footer_txt}</text>
  <text x="808" y="378" font-size="11.5" fill="{muted}" text-anchor="end">convergentai-agent-usage</text>
</svg>'''
