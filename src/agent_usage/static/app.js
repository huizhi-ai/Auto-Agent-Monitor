const I18N = {
  zh: {
    doc_title: 'AI Agent 用量看板',
    tab_overview: '概览', tab_billing: '用量与账单',
    range_today: '今天', range_week: '本周', range_month: '本月',
    range_7d: '近 7 天', range_30d: '近 30 天', range_all: '全部历史', range_custom: '自定义区间',
    date_to: '至', btn_refresh: '刷新',
    theme_system: '自动', theme_light: '浅色', theme_dark: '深色',
    lang_label: '中文', cache_tag: '0ms 缓存',
    overview_default_title: '用量概览', welcome_user: '欢迎回来，',
    banner_t1: '个人全端 AI Agent 统一用量看板',
    banner_t2: '纯本地读取日志与状态库，自动探测已安装端并区分新输入、缓存命中与输出，数据不离开本机。',
    btn_view_billing: '查看用量明细', btn_close: '关闭',
    btn_ai_audit: 'AI 诊断', ai_title: 'AI 用量诊断与省钱顾问', btn_copy_audit: '复制 AI 诊断 Prompt',
    btn_copied: '已复制 ✓', ai_ph: '提问：这周哪类会话最烧钱？怎么切模型省钱？', btn_ask_send: '分析', ai_loading: '正在分析本地数据…',
    pool_title: '本地广义消耗池', pool_est_cost: '参考标价估算',
    unc_lbl: '未缓存新输入', cache_lbl: '缓存命中读取', out_lbl: '模型精确输出',
    btn_set_budget: '月预算', btn_edit_budget: '改预算',
    r5h_title: '5 小时滚动窗口', pace_title: '月度节奏与订阅 ROI',
    budget_label: '月度参考预算 ($)：', budget_ph: '例如 500（0 关闭）',
    btn_set_subs: '订阅 ROI', sub_ph: '月费 $（0 移除）',
    btn_share: '分享卡片', share_title: '导出可分享 SVG 战报卡片', btn_download_svg: '下载 SVG',
    btn_save: '保存', btn_cancel: '取消',
    metric_all: '全部', metric_in: '输入', metric_out: '输出',
    st_best_month: '最活跃月份', st_best_day: '最活跃单日', st_long_streak: '最长连续活跃', st_cur_streak: '当前连续活跃',
    leg_less: '少', leg_more: '多', hm_hint: '点击任意日期方块可查看当天全部明细',
    billing_title: '用量与账单',
    kpi_total: '广义总消耗', kpi_unc: '未缓存新输入', kpi_cache: '缓存命中读取', kpi_out: '模型输出',
    sec_trend: '每日消耗趋势', ctype_line: '折线图', ctype_bar: '堆叠柱状',
    cm_tokens: '总 Token', cm_costs: '估算费用 ($)', cm_turns: '推理轮次',
    gb_model: '按模型', gb_agent: '按 Agent',
    sec_hourly: '24 小时活跃分布', hm_tok: 'Token', hm_turns: '轮次', hm_cost: '费用',
    sec_proj: '工作区消耗排行', btn_merge_wt: '合并 Worktree', hint_click_proj: '点击筛选项目',
    sec_model: '模型消耗分布', hint_rate_split: '按计费单价拆分估算',
    sec_sess: '热门会话排行', sec_events: '调用明细', search_ph: '搜索日期、模型、工作区',
    btn_csv: '导出 CSV', th_time: '时间', th_agent: 'Agent', th_model: '模型', th_ws: '工作区',
    th_in: '输入(含缓存)', th_out: '输出', th_tot: '总计', btn_more: '加载更多记录',
    foot_hints: '快捷键：1–6 切时间区间 · / 搜明细 · r 刷新同步 · Esc 清除筛选',
    all_agents: '全部', all_summary: '全部 Agent 汇总',
    no_agents_title: '暂未在本机检测到 AI Agent 记录',
    no_agents_desc: '当前支持自动发现 Claude Code、Codex CLI、Cursor / Grok Build、Antigravity、Devin CLI 与 CC-Switch API 本地记录。运行任意工具后点击“刷新”即可显示。',
    tag_exact: '实测', tag_est: '估算', tag_mix: '实测+估算',
    days_unit: '天', turns_unit: '轮', sess_unit: '会话',
  },
  en: {
    doc_title: 'Agent Usage Dashboard',
    tab_overview: 'Overview', tab_billing: 'Usage & Billing',
    range_today: 'Today', range_week: 'This Week', range_month: 'This Month',
    range_7d: 'Last 7 Days', range_30d: 'Last 30 Days', range_all: 'All Time', range_custom: 'Custom',
    date_to: 'to', btn_refresh: 'Refresh',
    theme_system: 'Auto', theme_light: 'Light', theme_dark: 'Dark',
    lang_label: 'EN', cache_tag: '0ms cached',
    overview_default_title: 'Usage Overview', welcome_user: 'Welcome back, ',
    banner_t1: 'Local-First Unified AI Agent Usage Dashboard',
    banner_t2: 'Auto-detects local agents and proxies on your machine. Distinguishes uncached input, cache reads, and outputs — 100% offline.',
    btn_view_billing: 'View Breakdown', btn_close: 'Dismiss',
    btn_ai_audit: 'AI Audit', ai_title: 'AI Cost Audit & Q&A', btn_copy_audit: 'Copy AI Audit Prompt',
    btn_copied: 'Copied ✓', ai_ph: 'Ask anything, e.g. Where can I cut token spend this month?', btn_ask_send: 'Ask', ai_loading: 'Analyzing local telemetry…',
    pool_title: 'Token Consumption Pool', pool_est_cost: 'Ref. Est. Cost',
    unc_lbl: 'Uncached Input', cache_lbl: 'Cache Reads', out_lbl: 'Output Tokens',
    btn_set_budget: 'Budget', btn_edit_budget: 'Budget',
    r5h_title: '5-Hour Window', pace_title: 'Monthly Pace & Plan ROI',
    budget_label: 'Monthly Budget ($):', budget_ph: 'e.g. 500 (0 = off)',
    btn_set_subs: 'Plan ROI', sub_ph: 'Monthly $ (0 removes)',
    btn_share: 'Share SVG', share_title: 'Shareable SVG Summary Card', btn_download_svg: 'Download SVG',
    btn_save: 'Save', btn_cancel: 'Cancel',
    metric_all: 'All', metric_in: 'Input', metric_out: 'Output',
    st_best_month: 'Best Month', st_best_day: 'Peak Day', st_long_streak: 'Longest Streak', st_cur_streak: 'Current Streak',
    leg_less: 'Less', leg_more: 'More', hm_hint: 'Click any square to inspect that day',
    billing_title: 'Usage & Billing',
    kpi_total: 'Total Tokens', kpi_unc: 'Uncached Input', kpi_cache: 'Cache Reads', kpi_out: 'Output Tokens',
    sec_trend: 'Daily Trend', ctype_line: 'Line', ctype_bar: 'Stacked Bar',
    cm_tokens: 'Total Tokens', cm_costs: 'Est. Cost ($)', cm_turns: 'Turns',
    gb_model: 'By Model', gb_agent: 'By Agent',
    sec_hourly: '24-Hour Activity', hm_tok: 'Tokens', hm_turns: 'Turns', hm_cost: 'Cost',
    sec_proj: 'Workspace Ranking', btn_merge_wt: 'Merge Worktrees', hint_click_proj: 'Click to filter',
    sec_model: 'Model Breakdown', hint_rate_split: 'Estimated by token tier',
    sec_sess: 'Top Sessions', sec_events: 'Call Events', search_ph: 'Filter date, model, workspace',
    btn_csv: 'Export CSV', th_time: 'Time', th_agent: 'Agent', th_model: 'Model', th_ws: 'Workspace',
    th_in: 'Input (+Cache)', th_out: 'Output', th_tot: 'Total', btn_more: 'Load More',
    foot_hints: 'Shortcuts: 1–6 Time range · / Search · r Refresh · Esc Clear filters',
    all_agents: 'All', all_summary: 'All Agents Combined',
    no_agents_title: 'No local AI agent usage detected yet',
    no_agents_desc: 'Auto-discovers logs from Claude Code, Codex CLI, Cursor / Grok Build, Antigravity, Devin CLI, and CC-Switch API proxy locally. Run any tool and hit Refresh.',
    tag_exact: 'Measured', tag_est: 'Est.', tag_mix: 'Mixed',
    days_unit: 'd', turns_unit: 'turns', sess_unit: 'sessions',
  },
};

const AGENT_CARD_INFO = {
  cursor: {
    zh: { short: 'Cursor / Grok', title: 'Cursor / Grok Build', desc: 'IDE Composer 与 Grok CLI 代理' },
    en: { short: 'Cursor / Grok', title: 'Cursor / Grok Build', desc: 'IDE Composer & Grok CLI agents' },
  },
  devin: {
    zh: { short: 'Devin', title: 'Devin CLI 与桌面端', desc: '自主研发会话与本地终端代理' },
    en: { short: 'Devin', title: 'Devin CLI & Desktop', desc: 'Autonomous sessions & local terminal agent' },
  },
  antigravity: {
    zh: { short: 'Antigravity', title: 'Antigravity', desc: 'Gemini 代理工作流与多分支任务' },
    en: { short: 'Antigravity', title: 'Antigravity', desc: 'Gemini workflows & multi-branch tasks' },
  },
  claude: {
    zh: { short: 'Claude Code', title: 'Claude Code', desc: '本机 Claude Code CLI 会话' },
    en: { short: 'Claude Code', title: 'Claude Code', desc: 'Local Claude Code CLI sessions' },
  },
  codex: {
    zh: { short: 'Codex', title: 'Codex CLI', desc: 'Codex 本地会话与历史归档' },
    en: { short: 'Codex', title: 'Codex CLI', desc: 'Codex local sessions & archives' },
  },
  gemini_cli: {
    zh: { short: 'Gemini CLI', title: 'Gemini CLI', desc: 'Google Gemini 本地命令行会话' },
    en: { short: 'Gemini CLI', title: 'Gemini CLI', desc: 'Google Gemini CLI chat sessions' },
  },
  openclaw: {
    zh: { short: 'OpenClaw', title: 'OpenClaw', desc: 'OpenClaw Agent 本地网关与会话' },
    en: { short: 'OpenClaw', title: 'OpenClaw', desc: 'OpenClaw local agent sessions' },
  },
  hermes: {
    zh: { short: 'Hermes', title: 'Hermes Agent', desc: 'Hermes 本地状态库会话消耗' },
    en: { short: 'Hermes', title: 'Hermes Agent', desc: 'Hermes Agent local state sessions' },
  },
  cline: {
    zh: { short: 'Cline / Roo', title: 'Cline / Roo Code', desc: 'VS Code / Cursor 插件本地任务日志' },
    en: { short: 'Cline / Roo', title: 'Cline / Roo Code', desc: 'VS Code / Cursor extension task logs' },
  },
  aider: {
    zh: { short: 'Aider', title: 'Aider', desc: '工作区 .aider.chat.history.md 记录' },
    en: { short: 'Aider', title: 'Aider', desc: 'Local .aider.chat.history.md logs' },
  },
  ccswitch: {
    zh: { short: 'CC-Switch API', title: 'CC-Switch API 代理', desc: '本地网关与代理直连 API 请求' },
    en: { short: 'CC-Switch API', title: 'CC-Switch API Proxy', desc: 'Local gateway & proxied API requests' },
  },
};

let curLang = localStorage.getItem('au_lang');
if (!['zh', 'en'].includes(curLang)) {
  curLang = (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en';
}
const L = key => (I18N[curLang] && I18N[curLang][key]) || I18N.en[key] || key;

const fmt = n => n >= 1e9 ? (n/1e9).toFixed(2)+'B' : n >= 1e6 ? (n/1e6).toFixed(2)+'M' : n >= 1e3 ? (n/1e3).toFixed(1)+'K' : String(n);
const escHtml = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const PALETTE = ['#2563eb', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4', '#94a3b8'];

const clientCache = new Map();
let curPage = 'overview', curAgent = '', curRange = 'month', curMetric = 'total', curProject = '', curSession = '', curSessionTitle = '', curDate = '';
let curChartType = 'line', curChartMetric = 'values', curGroupBy = 'model', curHourlyMetric = 'tokens', curMergeWt = null, showAllSessions = false, hiddenSeries = new Set();
let lastData = null, evRows = [], evTotal = 0, evOffset = 0, evReqSeq = 0, loadReqSeq = 0, loadAbort = null, lastLoadAt = 0;
let cellMetaMap = new Map(), chartState = null, hourlyState = null, lastCtrlSig = '';

function applyLangDOM() {
  document.documentElement.lang = curLang === 'zh' ? 'zh-CN' : 'en';
  document.title = L('doc_title');
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (key) el.textContent = L(key);
  });
  document.querySelectorAll('[data-i18n-ph]').forEach(el => {
    const key = el.getAttribute('data-i18n-ph');
    if (key) el.placeholder = L(key);
  });
  document.getElementById('langLbl').textContent = L('lang_label');
  document.getElementById('themeLbl').textContent = L('theme_' + themePref);
  syncSelectLabels();
}

function restoreHashState() {
  const h = location.hash.startsWith('#') ? location.hash.slice(1) : '';
  if (!h) return;
  const sp = new URLSearchParams(h);
  if (sp.get('tab') === 'billing') curPage = 'billing';
  if (sp.has('agent')) curAgent = sp.get('agent') || '';
  if (sp.get('range')) curRange = sp.get('range');
  if (sp.get('from')) document.getElementById('dateFrom').value = sp.get('from');
  if (sp.get('to')) document.getElementById('dateTo').value = sp.get('to');
  if (sp.get('project')) curProject = sp.get('project');
  if (sp.get('session')) { curSession = sp.get('session'); curSessionTitle = sp.get('stitle') || curSession; }
  if (sp.get('date')) curDate = sp.get('date');
  if (sp.get('ctype') === 'bar') curChartType = 'bar';
  if (['values', 'costs', 'turns'].includes(sp.get('cmetric'))) curChartMetric = sp.get('cmetric');
  if (['model', 'agent'].includes(sp.get('groupby'))) curGroupBy = sp.get('groupby');
  if (['tokens', 'turns', 'costs'].includes(sp.get('hmetric'))) curHourlyMetric = sp.get('hmetric');

  document.getElementById('rangeSelect').value = curRange;
  document.getElementById('customDates').classList.toggle('hidden', curRange !== 'custom');
  document.querySelectorAll('#chartTypePills .pill').forEach(x => x.classList.toggle('active', x.dataset.ctype === curChartType));
  document.querySelectorAll('#hourlyMetricPills .pill').forEach(x => x.classList.toggle('active', x.dataset.hmetric === curHourlyMetric));
  document.getElementById('chartMetricSelect').value = curChartMetric;
  document.getElementById('groupBySelect').value = curGroupBy;
  syncSelectLabels();
}

function syncSelectLabels() {
  const pairs = [
    ['rangeSelect', 'rangeLbl'],
    ['chartMetricSelect', 'chartMetricLbl'],
    ['groupBySelect', 'groupByLbl'],
    ['agentSelect', 'agentSelectLbl'],
  ];
  pairs.forEach(([selId, lblId]) => {
    const sel = document.getElementById(selId);
    const lbl = document.getElementById(lblId);
    if (sel && lbl && sel.selectedOptions && sel.selectedOptions[0]) {
      lbl.textContent = sel.selectedOptions[0].textContent;
    }
  });
}

function syncHashState() {
  const sp = new URLSearchParams();
  if (curPage !== 'overview') sp.set('tab', curPage);
  if (curAgent) sp.set('agent', curAgent);
  if (curRange !== 'month') sp.set('range', curRange);
  if (curRange === 'custom') {
    const df = document.getElementById('dateFrom').value;
    const dt = document.getElementById('dateTo').value;
    if (df) sp.set('from', df);
    if (dt) sp.set('to', dt);
  }
  if (curProject) sp.set('project', curProject);
  if (curSession) { sp.set('session', curSession); if (curSessionTitle) sp.set('stitle', curSessionTitle); }
  if (curDate) sp.set('date', curDate);
  if (curChartType !== 'line') sp.set('ctype', curChartType);
  if (curChartMetric !== 'values') sp.set('cmetric', curChartMetric);
  if (curGroupBy !== 'model') sp.set('groupby', curGroupBy);
  if (curHourlyMetric !== 'tokens') sp.set('hmetric', curHourlyMetric);
  const str = sp.toString();
  history.replaceState(null, '', str ? `#${str}` : location.pathname + location.search);
}

const tipEl = document.getElementById('tip');
let tipRaf = 0, lastTipKey = '';
function showTip(x, y, key, htmlFn) {
  if (key !== lastTipKey) {
    lastTipKey = key;
    tipEl.innerHTML = htmlFn();
  }
  tipEl.classList.add('show');
  if (tipRaf) cancelAnimationFrame(tipRaf);
  tipRaf = requestAnimationFrame(() => {
    const tx = Math.min(window.innerWidth - 260, x + 14);
    const ty = Math.min(window.innerHeight - 130, y + 14);
    tipEl.style.transform = `translate3d(${tx}px, ${ty}px, 0)`;
  });
}
function hideTip() {
  if (tipRaf) cancelAnimationFrame(tipRaf);
  lastTipKey = '';
  tipEl.classList.remove('show');
}

const THEME_MODES = ['system', 'light', 'dark'];
const darkMql = window.matchMedia('(prefers-color-scheme: dark)');
let themePref = localStorage.getItem('au_theme_pref') || 'system';
if (!THEME_MODES.includes(themePref)) themePref = 'system';

function resolveTheme(pref) {
  return pref === 'system' ? (darkMql.matches ? 'dark' : 'light') : pref;
}
let activeVT = null, lastThemeAt = 0;
function applyThemeDOM(pref, evt) {
  const nextResolved = resolveTheme(pref);
  const curResolved = document.documentElement.dataset.theme;
  document.getElementById('themeLbl').textContent = L('theme_' + pref);
  const now = performance.now();
  const isRapid = now - lastThemeAt < 450;
  lastThemeAt = now;
  if (curResolved === nextResolved) return;
  const commit = () => { document.documentElement.dataset.theme = nextResolved; };
  if (activeVT) { try { activeVT.skipTransition(); } catch (_) {} activeVT = null; }
  if (!isRapid && evt && document.startViewTransition && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const x = evt.clientX || window.innerWidth - 80;
    const y = evt.clientY || 36;
    const endR = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    const vt = document.startViewTransition(commit);
    activeVT = vt;
    vt.finished.finally(() => { if (activeVT === vt) activeVT = null; });
    vt.ready.then(() => {
      document.documentElement.animate(
        { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${endR}px at ${x}px ${y}px)`] },
        { duration: 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', pseudoElement: '::view-transition-new(root)' }
      );
    }).catch(() => {});
  } else {
    commit();
  }
}
document.documentElement.dataset.theme = resolveTheme(themePref);
darkMql.addEventListener('change', () => { if (themePref === 'system') applyThemeDOM('system', null); });
document.getElementById('themeBtn').onclick = e => {
  themePref = THEME_MODES[(THEME_MODES.indexOf(themePref) + 1) % THEME_MODES.length];
  localStorage.setItem('au_theme_pref', themePref);
  applyThemeDOM(themePref, e);
};
document.getElementById('langBtn').onclick = () => {
  curLang = curLang === 'zh' ? 'en' : 'zh';
  localStorage.setItem('au_lang', curLang);
  lastCtrlSig = '';
  window._lastCalSig = '';
  applyLangDOM();
  if (lastData) {
    renderAgentControls(lastData);
    renderActiveFilters();
    dirtyOverview = true;
    dirtyBilling = true;
    renderActiveTab();
  }
};

function scrollCalToRecent() {
  const calScroll = document.querySelector('.cal-scroll');
  if (calScroll && !document.getElementById('pageOverview').classList.contains('hidden')) {
    requestAnimationFrame(() => { calScroll.scrollLeft = calScroll.scrollWidth; });
  }
}

function renderActiveFilters() {
  const bar = document.getElementById('activeFilters');
  const chips = [];
  const pLbl = curLang === 'zh' ? '项目' : 'Workspace';
  const sLbl = curLang === 'zh' ? '会话' : 'Session';
  const dLbl = curLang === 'zh' ? '日期明细' : 'Date';
  if (curProject) chips.push(`<span class="chip">${pLbl}: ${escHtml(curProject)} <button data-clear="project">×</button></span>`);
  if (curSession) chips.push(`<span class="chip">${sLbl}: ${escHtml(curSessionTitle || curSession)} <button data-clear="session">×</button></span>`);
  if (curDate) chips.push(`<span class="chip">${dLbl}: ${escHtml(curDate)} <button data-clear="date">×</button></span>`);
  bar.innerHTML = chips.join('');
  bar.classList.toggle('hidden', !chips.length);
}
document.getElementById('activeFilters').onclick = e => {
  const btn = e.target.closest('button[data-clear]');
  if (!btn) return;
  if (btn.dataset.clear === 'project') { curProject = ''; load(); }
  else if (btn.dataset.clear === 'session') { curSession = ''; curSessionTitle = ''; load(); }
  else if (btn.dataset.clear === 'date') { curDate = ''; renderActiveFilters(); syncHashState(); fetchEvents(false); }
};

function switchPage(page) {
  curPage = page;
  document.querySelectorAll('.nav-tab').forEach(t => t.classList.toggle('active', t.dataset.page === page));
  document.getElementById('pageOverview').classList.toggle('hidden', page !== 'overview');
  document.getElementById('pageBilling').classList.toggle('hidden', page !== 'billing');
  syncHashState();
  renderActiveTab();
  if (page === 'overview') scrollCalToRecent();
}
document.querySelectorAll('.nav-tab').forEach(t => t.onclick = () => switchPage(t.dataset.page));
document.getElementById('goBillingBtn').onclick = () => switchPage('billing');

function syncAgentControlsUI() {
  document.querySelectorAll('#agentPills .pill').forEach(x => x.classList.toggle('active', x.dataset.agent === curAgent));
  const sel = document.getElementById('agentSelect');
  if (sel && sel.options.length) {
    sel.value = curAgent;
    syncSelectLabels();
  }
}

function renderAgentControls(d) {
  const det = d.detected_agents || [];
  const sig = `${curLang}|${det.map(a => a.key).join(',')}`;
  const pillsEl = document.getElementById('agentPills');
  const selWrap = document.getElementById('agentSelectWrap');
  const selEl = document.getElementById('agentSelect');

  if (det.length <= 1) {
    pillsEl.classList.add('hidden');
    selWrap.classList.add('hidden');
    lastCtrlSig = sig;
    return;
  }

  if (sig !== lastCtrlSig) {
    lastCtrlSig = sig;
    if (det.length <= 4) {
      selWrap.classList.add('hidden');
      pillsEl.classList.remove('hidden');
      const btns = [`<button class="pill" data-agent="">${L('all_agents')}</button>`];
      det.forEach(a => {
        const meta = (AGENT_CARD_INFO[a.key] && AGENT_CARD_INFO[a.key][curLang]) || { short: a.label };
        btns.push(`<button class="pill" data-agent="${escHtml(a.key)}">${escHtml(meta.short)}</button>`);
      });
      pillsEl.innerHTML = btns.join('');
    } else {
      pillsEl.classList.add('hidden');
      selWrap.classList.remove('hidden');
      const allOptLabel = curLang === 'zh' ? `来源：全部 (${det.length})` : `Agent: All (${det.length})`;
      const opts = [`<option value="">${allOptLabel}</option>`];
      det.forEach(a => {
        const meta = (AGENT_CARD_INFO[a.key] && AGENT_CARD_INFO[a.key][curLang]) || { title: a.label };
        opts.push(`<option value="${escHtml(a.key)}">${escHtml(meta.title)}</option>`);
      });
      selEl.innerHTML = opts.join('');
    }
  }
  syncAgentControlsUI();
}

document.getElementById('agentPills').onclick = e => {
  const b = e.target.closest('.pill[data-agent]');
  if (b) selectAgent(b.dataset.agent);
};
document.getElementById('agentSelect').onchange = e => {
  selectAgent(e.target.value);
};

function selectAgent(ag) {
  if (curAgent === ag) return;
  curAgent = ag;
  hiddenSeries.clear();
  syncAgentControlsUI();
  load();
}

function getRangeDisplayLabel(d) {
  if (curRange === 'custom') return d.label;
  return L('range_' + curRange) || d.label;
}

function renderOverview(d) {
  renderAgentControls(d);
  document.getElementById('pageTitle').textContent = d.user_label
    ? `${L('welcome_user')}${d.user_label}`
    : L('overview_default_title');

  const tot = d.total_tokens || 0;
  const uncPct = tot ? (d.in_uncached_tokens / tot * 100) : 0;
  const cachePct = tot ? (d.cache_read_tokens / tot * 100) : 0;
  const outPct = tot ? (d.out_tokens / tot * 100) : 0;
  const rangeLbl = getRangeDisplayLabel(d);

  document.getElementById('windowLabel').textContent = rangeLbl;
  const dCostEl = document.getElementById('deltaCostBadge');
  if (d.delta_cost_pct !== null && d.delta_cost_pct !== undefined) {
    const sign = d.delta_cost_pct > 0 ? '+' : '';
    const cls = d.delta_cost_pct > 0 ? 'delta-up' : 'delta-down';
    const cmpLbl = curLang === 'zh' ? '较上期' : 'vs prev';
    dCostEl.innerHTML = `<span class="delta-tag ${cls}">${cmpLbl} ${sign}${d.delta_cost_pct}%</span>`;
  } else {
    dCostEl.innerHTML = '';
  }
  document.getElementById('estCostLabel').textContent = `$${d.est_cost.toFixed(2)}`;
  document.getElementById('costSplitLabel').textContent = curLang === 'zh'
    ? `(实测 $${(d.cost_exact ?? 0).toFixed(2)} · 估算 $${(d.cost_est ?? 0).toFixed(2)})`
    : `(measured $${(d.cost_exact ?? 0).toFixed(2)} · est $${(d.cost_est ?? 0).toFixed(2)})`;

  document.getElementById('uncPctBig').textContent = `${uncPct.toFixed(1)}%`;
  document.getElementById('uncSubLbl').textContent = fmt(d.in_uncached_tokens);
  const uncW = d.in_uncached_tokens > 0 ? Math.max(0.8, uncPct) : 0;
  document.getElementById('uncProgFill').style.width = `${uncW}%`;
  document.getElementById('uncProgFill').style.display = uncW > 0 ? 'block' : 'none';

  document.getElementById('cachePctBig').textContent = `${cachePct.toFixed(1)}%`;
  document.getElementById('cacheSubLbl').textContent = fmt(d.cache_read_tokens);
  const cacheW = d.cache_read_tokens > 0 ? Math.max(0.8, cachePct) : 0;
  document.getElementById('cacheProgFill').style.width = `${cacheW}%`;
  document.getElementById('cacheProgFill').style.display = cacheW > 0 ? 'block' : 'none';

  document.getElementById('outPctBig').textContent = `${outPct.toFixed(1)}%`;
  document.getElementById('outSubLbl').textContent = fmt(d.out_tokens);
  const outW = d.out_tokens > 0 ? Math.max(1.2, outPct) : 0;
  document.getElementById('outProgFill').style.width = `${outW}%`;
  document.getElementById('outProgFill').style.display = outW > 0 ? 'block' : 'none';

  const exactPct = tot ? (d.exact_tokens / tot * 100).toFixed(1) : '0.0';
  const hitPct = d.in_tokens ? (d.cache_read_tokens / d.in_tokens * 100).toFixed(1) : '0.0';
  const tokDeltaTxt = (d.delta_tokens_pct !== null && d.delta_tokens_pct !== undefined)
    ? (curLang === 'zh'
      ? ` · 消耗环比 ${d.delta_tokens_pct > 0 ? '+' : ''}${d.delta_tokens_pct}%`
      : ` · Vol ${d.delta_tokens_pct > 0 ? '+' : ''}${d.delta_tokens_pct}%`)
    : '';
  document.getElementById('poolCredibility').textContent = curLang === 'zh'
    ? `缓存命中率 ${hitPct}%（省 ~$${(d.cache_saved_cost ?? 0).toFixed(2)}） · 实测占比 ${exactPct}%${tokDeltaTxt}`
    : `Cache hit ${hitPct}% (saved ~$${(d.cache_saved_cost ?? 0).toFixed(2)}) · Measured ${exactPct}%${tokDeltaTxt}`;

  const r5hEl = document.getElementById('rolling5hRow');
  const r5StatusWrap = document.getElementById('r5hStatusWrap');
  const r5 = d.rolling_5h;
  if (r5 && r5.turns_5h > 0) {
    const mins = r5.reset_in_min;
    const rstTxt = mins === null || mins === undefined ? '' : (mins >= 60 ? `${Math.floor(mins / 60)}h ${mins % 60}m` : `${mins}m`);
    const p90Col = r5.status === 'high' ? 'var(--budget-over)' : (r5.status === 'elevated' ? 'var(--budget-warn)' : 'var(--accent-out)');
    const p90Tag = r5.p90_pct !== null && r5.p90_pct !== undefined
      ? `<span class="src-tag" style="background:var(--badge-bg);color:${p90Col};">${curLang === 'zh' ? `占 P90 ${r5.p90_pct}%` : `${r5.p90_pct}% of P90`}</span>`
      : '';
    const rstTag = rstTxt ? `<span class="r5h-sub">${curLang === 'zh' ? `释放在 ${rstTxt}` : `Resets ${rstTxt}`}</span>` : '';
    r5StatusWrap.innerHTML = `${p90Tag}${rstTag}`;
    const barW = r5.p90_pct !== null && r5.p90_pct !== undefined ? Math.min(100, Math.max(2, r5.p90_pct)) : 0;
    const p90Bar = r5.p90_pct !== null && r5.p90_pct !== undefined
      ? `<div class="prog-track" style="margin-top:8px;"><div class="prog-fill" style="width:${barW}%;background:${p90Col};"></div></div>`
      : '';
    r5hEl.innerHTML = `
      <div class="r5h-main">
        <span class="r5h-big">${fmt(r5.tokens_5h)} <span style="font-size:12px;font-weight:500;color:var(--muted);">tokens</span></span>
        <span class="r5h-sub">${r5.turns_5h} ${L('turns_unit')} · ~$${r5.cost_5h.toFixed(2)}${r5.tok_per_min > 0 ? ` · ${fmt(r5.tok_per_min)}/min` : ''}</span>
      </div>${p90Bar}`;
  } else {
    r5StatusWrap.innerHTML = '';
    const baseTxt = r5 && r5.p90_5h_tokens
      ? (curLang === 'zh' ? `14 天 P90 基线 ${fmt(r5.p90_5h_tokens)} / 5h` : `14d P90 baseline ${fmt(r5.p90_5h_tokens)} / 5h`)
      : '';
    r5hEl.innerHTML = `<div class="r5h-sub" style="padding:4px 0;">${curLang === 'zh' ? '近 5 小时暂无活跃调用' : 'No active turns in past 5h'}${baseTxt ? ` · ${baseTxt}` : ''}</div>`;
  }

  const burnRow = document.getElementById('burnRow');
  const editBudBtn = document.getElementById('editBudgetBtn');
  const br = d.burn_rate;
  if (br) {
    burnRow.classList.remove('hidden');
    editBudBtn.classList.remove('hidden');
    document.getElementById('burnStatsText').innerHTML = curLang === 'zh'
      ? `日均 <b style="color:var(--text);">$${br.daily_avg_cost.toFixed(2)}</b>/天（${fmt(br.daily_avg_tokens)}） · 预计月底 <b style="color:var(--text);">$${br.projected_cost.toFixed(2)}</b>（${fmt(br.projected_tokens)}）`
      : `Avg <b style="color:var(--text);">$${br.daily_avg_cost.toFixed(2)}</b>/d (${fmt(br.daily_avg_tokens)}) · EOM <b style="color:var(--text);">$${br.projected_cost.toFixed(2)}</b> (${fmt(br.projected_tokens)})`;
    const bud = Number(br.budget_usd || 0);
    const sumEl = document.getElementById('budgetSummaryText');
    const trackEl = document.getElementById('budgetTrack');
    const fillEl = document.getElementById('budgetProgFill');
    if (bud > 0) {
      const usedPct = br.budget_used_pct || 0;
      const projPct = br.budget_proj_pct || 0;
      const colVar = usedPct >= 100 ? 'var(--budget-over)' : (usedPct >= 80 || projPct >= 100 ? 'var(--budget-warn)' : 'var(--accent-out)');
      sumEl.innerHTML = curLang === 'zh'
        ? `月预算 $${bud.toFixed(0)} · 已用 <b style="color:${colVar};">${usedPct.toFixed(1)}%</b>${projPct > 0 ? `（预测 ${projPct.toFixed(0)}%）` : ''}`
        : `Budget $${bud.toFixed(0)} · <b style="color:${colVar};">${usedPct.toFixed(1)}%</b> used${projPct > 0 ? ` (proj ${projPct.toFixed(0)}%)` : ''}`;
      editBudBtn.textContent = L('btn_edit_budget');
      trackEl.classList.remove('hidden');
      fillEl.style.width = `${Math.min(100, Math.max(2, usedPct))}%`;
      fillEl.style.background = colVar;
    } else {
      sumEl.textContent = '';
      editBudBtn.textContent = L('btn_set_budget');
      trackEl.classList.add('hidden');
    }
  } else {
    burnRow.classList.add('hidden');
    editBudBtn.classList.add('hidden');
    document.getElementById('budgetEditor').classList.add('hidden');
  }

  const roiRow = document.getElementById('roiRow');
  const roiList = d.subscription_roi || [];
  const detForSubs = d.detected_agents || [];
  if (detForSubs.length > 0 || roiList.length > 0) {
    roiRow.classList.remove('hidden');
    const chipsEl = document.getElementById('roiChips');
    if (roiList.length) {
      chipsEl.innerHTML = `<span style="font-weight:500;">${curLang === 'zh' ? '本月订阅回本：' : 'Monthly Plan ROI:'}</span>` + roiList.map(r => {
        const cls = r.roi_x >= 1.0 ? 'good' : 'low';
        return `<span class="roi-chip ${cls}">${escHtml(r.label)} $${r.api_equiv_usd.toFixed(0)}/$${r.sub_usd.toFixed(0)} (${r.roi_x}×) <button data-rm-sub="${escHtml(r.agent)}" title="Remove">×</button></span>`;
      }).join('');
    } else {
      chipsEl.innerHTML = `<span>${curLang === 'zh' ? '配置包月订阅费（如 Claude/Cursor $20~$200），自动对比 API 等价回本率' : 'Track monthly subscription ROI vs. equivalent API spend'}</span>`;
    }
    const selSub = document.getElementById('subAgentSelect');
    const prevSel = selSub.value;
    selSub.innerHTML = detForSubs.map(a => `<option value="${escHtml(a.key)}">${escHtml(a.label)}</option>`).join('');
    if (prevSel && detForSubs.some(a => a.key === prevSel)) selSub.value = prevSel;
  } else {
    roiRow.classList.add('hidden');
  }

  const agMap = {};
  (d.agents_overview || d.agents).forEach(a => agMap[a[0]] = a);
  const allSum = d.all_summary || d;
  const lastActMap = d.agent_last_active || {};
  const det = d.detected_agents || [];
  const grid2 = document.getElementById('agentCardsGrid');
  grid2.innerHTML = '';

  if (!det.length) {
    grid2.dataset.cols = '1';
    const empty = document.createElement('div');
    empty.className = 'nav-card empty-card';
    empty.innerHTML = `<div class="nav-card-title" style="justify-content:center;">${L('no_agents_title')}</div><div class="nav-card-sub" style="max-width:600px;margin:8px auto 0;">${L('no_agents_desc')}</div>`;
    grid2.appendChild(empty);
  } else {
    const orderedDet = [...det].sort((a, b) => {
      const ta = (agMap[a.key] && agMap[a.key][5]) || 0;
      const tb = (agMap[b.key] && agMap[b.key][5]) || 0;
      if ((ta > 0) !== (tb > 0)) return tb > 0 ? 1 : -1;
      if (ta !== tb) return tb - ta;
      return String(b.last_active || '').localeCompare(String(a.last_active || ''));
    });

    const cardsMeta = orderedDet.map(a => {
      const m = (AGENT_CARD_INFO[a.key] && AGENT_CARD_INFO[a.key][curLang]) || { title: a.label, desc: a.key };
      return { key: a.key, title: m.title, desc: m.desc };
    });
    if (det.length >= 2) {
      const sessTxt = curLang === 'zh' ? `共 ${allSum.sessions} 个会话，${allSum.turns} 轮推理` : `${allSum.sessions} sessions, ${allSum.turns} turns`;
      cardsMeta.push({ key: '', title: L('all_summary'), desc: sessTxt });
    }

    const n = det.length;
    grid2.dataset.cols = n === 1 ? '1' : (n === 2 || n === 4) ? '2' : n === 5 ? '5' : '3';

    const frag = document.createDocumentFragment();
    cardsMeta.forEach(c => {
      const info = c.key
        ? agMap[c.key]
        : [null, allSum.turns, allSum.in_uncached_tokens, allSum.cache_read_tokens, allSum.out_tokens, allSum.total_tokens, allSum.exact_turns, allSum.est_turns, allSum.est_cost];
      const hasUsage = Boolean(info && info[5] > 0);
      const isIdle = Boolean(c.key && !hasUsage);
      const lastAct = c.key ? lastActMap[c.key] : '';
      const tokStr = hasUsage ? `${fmt(info[5])} tokens` : '0 tokens';
      let subStr = c.desc;
      if (hasUsage) {
        const statsLine = curLang === 'zh'
          ? `新入 ${fmt(info[2])} · 缓存 ${fmt(info[3])} · 出 ${fmt(info[4])} · ~$${info[8].toFixed(2)}`
          : `Uncached ${fmt(info[2])} · Cache ${fmt(info[3])} · Out ${fmt(info[4])} · ~$${info[8].toFixed(2)}`;
        subStr = !c.key ? `${c.desc} · ${statsLine}` : `${c.desc}<br/>${statsLine}`;
      } else if (c.key) {
        subStr = curLang === 'zh'
          ? `${c.desc}<br/><span style="opacity:0.9;">当期无消耗 · ${lastAct ? `最近活跃：${escHtml(lastAct)}` : '暂无历史记录'}</span>`
          : `${c.desc}<br/><span style="opacity:0.9;">Idle in window · ${lastAct ? `Last active: ${escHtml(lastAct)}` : 'No logs'}</span>`;
      }
      let badgeHtml = '';
      if (info && info[1] > 0) {
        if (info[6] > 0 && info[7] === 0) badgeHtml = `<span class="src-tag src-exact">${L('tag_exact')}</span>`;
        else if (info[6] === 0 && info[7] > 0) badgeHtml = `<span class="src-tag src-est">${L('tag_est')}</span>`;
        else badgeHtml = `<span class="src-tag src-est">${L('tag_mix')}</span>`;
      }
      const div = document.createElement('div');
      div.className = 'nav-card' + (!c.key ? ' all-card' : '') + (curAgent === c.key ? ' selected' : '') + (isIdle ? ' idle' : '');
      div.dataset.agent = c.key;
      div.innerHTML = `
        <div class="nav-card-top">
          <div class="nav-card-title">${escHtml(c.title)} ${badgeHtml}</div>
          <span class="num" style="font-size:12.5px;font-weight:600;white-space:nowrap;">${tokStr}</span>
        </div>
        <div class="nav-card-sub num">${subStr}</div>
      `;
      frag.appendChild(div);
    });
    grid2.appendChild(frag);
  }

  const cal = d.calendar;
  const yrTot = cal.year_total_tokens ?? d.total_tokens;
  const yrIn = cal.year_in_tokens ?? d.in_tokens;
  const yrOut = cal.year_out_tokens ?? d.out_tokens;
  const bigVal = curMetric === 'in' ? yrIn : curMetric === 'out' ? yrOut : yrTot;
  const rangeVal = curMetric === 'in' ? d.in_tokens : curMetric === 'out' ? d.out_tokens : d.total_tokens;
  document.getElementById('hmKicker').textContent = curLang === 'zh'
    ? (curMetric === 'in' ? '近 53 周热力图 · 输入上下文' : curMetric === 'out' ? '近 53 周热力图 · 模型输出' : '近 53 周热力图 · 广义总消耗')
    : (curMetric === 'in' ? '53-Week Heatmap · Input Context' : curMetric === 'out' ? '53-Week Heatmap · Output Tokens' : '53-Week Heatmap · Total Tokens');
  document.getElementById('hmBigTotal').textContent = `${fmt(bigVal)} tokens`;
  document.getElementById('hmRangeNote').textContent = curLang === 'zh'
    ? `当前筛选区间（${rangeLbl}）：${fmt(rangeVal)} tokens`
    : `Selected range (${rangeLbl}): ${fmt(rangeVal)} tokens`;

  document.getElementById('bestMonth').textContent = `${cal.best_month} (${fmt(cal.best_month_tokens)})`;
  document.getElementById('bestDay').textContent = `${cal.best_day} (${fmt(cal.best_day_tokens)})`;
  document.getElementById('longStreak').textContent = `${cal.longest_streak} ${L('days_unit')}`;
  document.getElementById('curStreak').textContent = `${cal.current_streak} ${L('days_unit')}`;

  const calSig = `${curLang}|${curAgent}|${curProject}|${curSession}|${curMetric}|${yrTot}|${cal.best_day_tokens}|${cal.longest_streak}`;
  if (window._lastCalSig === calSig) return;
  window._lastCalSig = calSig;
  const getVal = cell => curMetric === 'in' ? cell.in_tokens : curMetric === 'out' ? cell.out_tokens : cell.total_tokens;
  let maxV = 1;
  cal.weeks.forEach(c => c.forEach(x => { const v = getVal(x); if (v > maxV) maxV = v; }));

  cellMetaMap.clear();
  let mHtml = '', gHtml = '', lastM = '';
  cal.weeks.forEach(col => {
    const ml = col[0].month_label;
    mHtml += `<div>${ml && ml !== lastM ? (lastM = ml, ml) : ''}</div>`;
    gHtml += '<div class="cal-col">';
    col.forEach(cell => {
      cellMetaMap.set(cell.date, cell);
      const v = getVal(cell);
      let lvl = '';
      if (v > 0) {
        const r = v / maxV;
        lvl = r >= .65 ? '4' : r >= .35 ? '3' : r >= .12 ? '2' : '1';
      }
      gHtml += `<div class="cell${cell.future ? ' future' : ''}" data-date="${cell.date}"${lvl ? ` data-lvl="${lvl}"` : ''}></div>`;
    });
    gHtml += '</div>';
  });
  document.getElementById('months').innerHTML = mHtml;
  document.getElementById('grid').innerHTML = gHtml;
  scrollCalToRecent();
}

document.getElementById('agentCardsGrid').onclick = e => {
  const card = e.target.closest('.nav-card[data-agent]');
  if (!card) return;
  const ag = card.dataset.agent;
  selectAgent(ag && curAgent === ag ? '' : ag);
};
const gridEl = document.getElementById('grid');
gridEl.onmousemove = e => {
  const cellEl = e.target.closest('.cell');
  if (!cellEl || cellEl.classList.contains('future')) return hideTip();
  const c = cellMetaMap.get(cellEl.dataset.date);
  if (!c) return;
  showTip(e.clientX, e.clientY, `cal:${curLang}:${c.date}`, () =>
    curLang === 'zh'
      ? `<b>${c.date}</b><br/>总计：${fmt(c.total_tokens)}<br/>新入：${fmt(c.in_uncached_tokens || 0)} · 缓存：${fmt(c.cache_read_tokens || 0)}<br/>输出：${fmt(c.out_tokens)} · 会话 ${c.sessions} · 轮次 ${c.turns}`
      : `<b>${c.date}</b><br/>Total: ${fmt(c.total_tokens)}<br/>Uncached: ${fmt(c.in_uncached_tokens || 0)} · Cache: ${fmt(c.cache_read_tokens || 0)}<br/>Out: ${fmt(c.out_tokens)} · ${c.sessions} sess · ${c.turns} turns`
  );
};
gridEl.onmouseleave = hideTip;
gridEl.onclick = e => {
  const cellEl = e.target.closest('.cell');
  if (!cellEl) return;
  const c = cellMetaMap.get(cellEl.dataset.date);
  if (c && c.total_tokens > 0) {
    hideTip();
    curDate = c.date;
    renderActiveFilters();
    switchPage('billing');
    fetchEvents(false);
  }
};

function fmtChartVal(v, metric) {
  if (metric === 'costs') return v === 0 ? '$0' : `$${v < 10 ? v.toFixed(2) : Math.round(v)}`;
  if (metric === 'turns') return v === 0 ? '0' : `${Math.round(v)}`;
  return v === 0 ? '0' : fmt(v);
}

function fmtTipVal(v, metric) {
  if (metric === 'costs') return `$${Number(v).toFixed(2)}`;
  if (metric === 'turns') return `${Math.round(v)} ${L('turns_unit')}`;
  return fmt(v);
}

function renderChart(d) {
  const mode = curGroupBy;
  const chartData = mode === 'agent' ? d.chart_agent : d.chart_model;
  const days = chartData.days || [];
  const rawSeries = chartData.series || [];
  const host = document.getElementById('svgChartHost');
  const leg = document.getElementById('chartLegend');

  if (!days.length || !rawSeries.length) {
    chartState = null;
    leg.innerHTML = '';
    host.innerHTML = `<div style="padding:48px;text-align:center;color:var(--muted);font-size:13px;">${curLang === 'zh' ? '所选时间段内暂无消耗记录' : 'No usage records in selected range'}</div>`;
    return;
  }

  const metricKey = curChartMetric;
  const visibleSeries = rawSeries
    .map((s, si) => ({
      name: s.name,
      vals: s[metricKey] || s.values || [],
      color: PALETTE[si % PALETTE.length],
      hidden: hiddenSeries.has(s.name),
    }))
    .filter(s => !s.hidden);

  const W = 940, H = 240, padL = 58, padR = 20, padT = 18, padB = 30;
  const plotW = W - padL - padR, plotH = H - padT - padB;

  let maxVal = 0;
  if (curChartType === 'bar') {
    days.forEach((_, idx) => {
      let daySum = 0;
      visibleSeries.forEach(s => { daySum += s.vals[idx] || 0; });
      if (daySum > maxVal) maxVal = daySum;
    });
  } else {
    visibleSeries.forEach(s => s.vals.forEach(v => { if (v > maxVal) maxVal = v; }));
  }
  if (maxVal <= 0) maxVal = 1;
  const mag = Math.pow(10, Math.floor(Math.log10(maxVal)));
  const niceMax = Math.ceil(maxVal / mag) * mag;

  const stepW = days.length > 0 ? plotW / days.length : plotW;
  const xOf = idx => curChartType === 'bar'
    ? padL + stepW * idx + stepW / 2
    : (days.length === 1 ? padL + plotW / 2 : padL + (plotW * idx / (days.length - 1)));
  const yOf = val => padT + plotH - (val / niceMax) * plotH;

  let svg = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;">`;
  for (let i = 0; i <= 4; i++) {
    const val = (niceMax / 4) * i;
    const y = padT + plotH - (plotH * i / 4);
    svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${i === 0 ? '' : '3,3'}" />`;
    svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${i === 0 ? '0' : fmtChartVal(val, metricKey)}</text>`;
  }

  const labelStep = Math.max(1, Math.ceil(days.length / 11));
  days.forEach((ds, idx) => {
    if (idx % labelStep === 0 || idx === days.length - 1) {
      svg += `<text x="${xOf(idx)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--muted)">${ds.slice(5)}</text>`;
    }
  });

  if (curChartType === 'bar') {
    const bw = Math.max(4, Math.min(34, stepW * 0.62));
    days.forEach((_, idx) => {
      let acc = 0;
      const bx = xOf(idx) - bw / 2;
      visibleSeries.forEach(s => {
        const v = s.vals[idx] || 0;
        if (v <= 0) return;
        const yTop = yOf(acc + v);
        const yBot = yOf(acc);
        const bh = Math.max(1, yBot - yTop);
        svg += `<rect x="${bx.toFixed(1)}" y="${yTop.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${s.color}" fill-opacity="0.88" />`;
        acc += v;
      });
    });
  } else {
    visibleSeries.forEach(s => {
      const pts = s.vals.map((v, idx) => [xOf(idx), yOf(v), v]);
      if (pts.length > 1) {
        const linePath = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
        const areaPath = `${linePath} L${pts[pts.length-1][0].toFixed(1)},${padT + plotH} L${pts[0][0].toFixed(1)},${padT + plotH} Z`;
        svg += `<path d="${areaPath}" fill="${s.color}" fill-opacity="0.09" />`;
        svg += `<path d="${linePath}" fill="none" stroke="${s.color}" stroke-width="2" />`;
      }
      pts.forEach(p => { if (p[2] > 0) svg += `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="3" fill="${s.color}" />`; });
    });
  }

  svg += `<line id="crosshair" x1="0" y1="${padT}" x2="0" y2="${padT + plotH}" stroke="var(--muted)" stroke-dasharray="3,3" visibility="hidden" />`;
  const colW = curChartType === 'bar' ? stepW : (days.length > 1 ? plotW / (days.length - 1) : plotW);
  days.forEach((_, idx) => {
    svg += `<rect class="hit-col" data-idx="${idx}" x="${(xOf(idx) - colW/2).toFixed(1)}" y="${padT}" width="${colW.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:crosshair;" />`;
  });
  svg += `</svg>`;
  host.innerHTML = svg;

  leg.innerHTML = rawSeries.map((s, si) => {
    const col = PALETTE[si % PALETTE.length];
    const dim = hiddenSeries.has(s.name) ? ' dim' : '';
    return `<span class="leg-item${dim}" data-series="${escHtml(s.name)}"><span class="leg-dot" style="background:${col}"></span>${escHtml(s.name)}</span>`;
  }).join('');

  chartState = { days, series: visibleSeries, xOf, metricKey };
}

document.getElementById('chartLegend').onclick = e => {
  const item = e.target.closest('.leg-item');
  if (!item || !lastData) return;
  const name = item.dataset.series;
  if (hiddenSeries.has(name)) hiddenSeries.delete(name);
  else hiddenSeries.add(name);
  renderChart(lastData);
};

const chartHost = document.getElementById('svgChartHost');
chartHost.onmousemove = e => {
  if (!chartState) return;
  const rect = e.target.closest('.hit-col');
  if (!rect) return;
  const idx = Number(rect.dataset.idx);
  const { days, series, xOf, metricKey } = chartState;
  const ch = document.getElementById('crosshair');
  if (ch) { ch.setAttribute('x1', xOf(idx)); ch.setAttribute('x2', xOf(idx)); ch.setAttribute('visibility', 'visible'); }
  showTip(e.clientX, e.clientY, `ch:${curLang}:${days[idx]}:${metricKey}`, () => {
    let rowsHtml = `<b>${days[idx]}</b>`, daySum = 0;
    series.forEach(s => {
      const v = s.vals[idx] || 0;
      daySum += v;
      if (v > 0) rowsHtml += `<br/><span style="color:${s.color}">●</span> ${escHtml(s.name)}: <b>${fmtTipVal(v, metricKey)}</b>`;
    });
    const totLbl = curLang === 'zh' ? '当日合计' : 'Day Total';
    return rowsHtml + `<br/><span style="color:#a1a1aa">${totLbl}: ${fmtTipVal(daySum, metricKey)}</span>`;
  });
};
chartHost.onmouseleave = () => {
  const ch = document.getElementById('crosshair');
  if (ch) ch.setAttribute('visibility', 'hidden');
  hideTip();
};

function renderHourly(d) {
  const h = d.hourly_24 || { tokens: [], turns: [], costs: [], peak_hour: null };
  const tokens = h.tokens || [], turns = h.turns || [], costs = h.costs || [];
  const metricKey = curHourlyMetric === 'costs' ? 'costs' : curHourlyMetric === 'turns' ? 'turns' : 'tokens';
  const arr = metricKey === 'costs' ? costs : metricKey === 'turns' ? turns : tokens;
  const host = document.getElementById('hourlyChartHost');
  const peakBadge = document.getElementById('peakHourBadge');

  const maxV = Math.max(0, ...arr);
  if (h.peak_hour !== null && h.peak_hour !== undefined && Math.max(0, ...tokens) > 0) {
    const ph = String(h.peak_hour).padStart(2, '0');
    peakBadge.textContent = curLang === 'zh' ? `高峰 ${ph}:00–${ph}:59` : `Peak ${ph}:00–${ph}:59`;
    peakBadge.style.display = 'inline-block';
  } else {
    peakBadge.style.display = 'none';
  }

  if (maxV <= 0) {
    hourlyState = null;
    host.innerHTML = `<div style="padding:32px;text-align:center;color:var(--muted);font-size:12.5px;">${curLang === 'zh' ? '所选条件下暂无分时段记录' : 'No hourly activity in selected range'}</div>`;
    return;
  }

  const fmtArg = metricKey === 'tokens' ? 'values' : metricKey;
  const mag = Math.pow(10, Math.floor(Math.log10(maxV)));
  const niceMax = Math.ceil(maxV / mag) * mag;
  const W = 460, H = 212, padL = 48, padR = 10, padT = 12, padB = 24;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const stepW = plotW / 24, bw = Math.max(7, stepW * 0.62);

  let svg = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;">`;
  [0, 0.5, 1].forEach(r => {
    const val = niceMax * r;
    const y = padT + plotH - plotH * r;
    svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="${r === 0 ? '' : '3,3'}" />`;
    svg += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" font-size="10" fill="var(--muted)">${r === 0 ? '0' : fmtChartVal(val, fmtArg)}</text>`;
  });

  for (let hr = 0; hr < 24; hr++) {
    const v = arr[hr] || 0;
    const cx = padL + stepW * hr + stepW / 2;
    const bh = v > 0 ? Math.max(2, (v / niceMax) * plotH) : 0;
    const by = padT + plotH - bh;
    const isPeak = hr === h.peak_hour;
    const fillCol = isPeak ? 'var(--accent-peak)' : 'var(--accent-hour)';
    const fillOp = isPeak ? '0.95' : '0.55';
    svg += `<g class="hour-col">`;
    if (bh > 0) {
      svg += `<rect class="hour-bar" x="${(cx - bw / 2).toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${bh.toFixed(1)}" rx="2.5" fill="${fillCol}" fill-opacity="${fillOp}" />`;
    }
    svg += `<rect class="hour-hit" data-hour="${hr}" x="${(padL + stepW * hr).toFixed(1)}" y="${padT}" width="${stepW.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:pointer;" />`;
    svg += `</g>`;
    if (hr % 4 === 0 || hr === 23) {
      svg += `<text x="${cx.toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="10" fill="var(--muted)">${String(hr).padStart(2, '0')}</text>`;
    }
  }
  svg += `</svg>`;
  host.innerHTML = svg;
  hourlyState = { tokens, turns, costs };
}

const hourlyHost = document.getElementById('hourlyChartHost');
hourlyHost.onmousemove = e => {
  if (!hourlyState) return;
  const hit = e.target.closest('.hour-hit');
  if (!hit) return;
  const hr = Number(hit.dataset.hour);
  const { tokens, turns, costs } = hourlyState;
  const hh = String(hr).padStart(2, '0');
  showTip(e.clientX, e.clientY, `hr:${curLang}:${hr}:${tokens[hr] || 0}`, () =>
    curLang === 'zh'
      ? `<b>${hh}:00 – ${hh}:59</b><br/>总消耗：<b>${fmt(tokens[hr] || 0)} tokens</b><br/>推理轮次：<b>${turns[hr] || 0} 轮</b><br/>参考估算：<b>$${(costs[hr] || 0).toFixed(2)}</b>`
      : `<b>${hh}:00 – ${hh}:59</b><br/>Tokens: <b>${fmt(tokens[hr] || 0)}</b><br/>Turns: <b>${turns[hr] || 0}</b><br/>Est. Cost: <b>$${(costs[hr] || 0).toFixed(2)}</b>`
  );
};
hourlyHost.onmouseleave = hideTip;

function renderRankings(d) {
  const wtActive = Boolean(curMergeWt ?? (d.config ? d.config.merge_worktrees : true));
  document.getElementById('mergeWtBtn').classList.toggle('active', wtActive);
  const projHost = document.getElementById('projRankHost');
  const projs = (d.projects || []).slice(0, 8);
  if (!projs.length) {
    projHost.innerHTML = `<div style="padding:18px;text-align:center;color:var(--muted);font-size:12.5px;">${curLang === 'zh' ? '暂无工作区记录' : 'No workspaces'}</div>`;
  } else {
    const maxP = Math.max(1, projs[0][6]);
    const wtTag = curLang === 'zh' ? 'WT 合并' : 'Worktree';
    projHost.innerHTML = projs.map(p => {
      const pct = Math.max(3, Math.round(p[6] / maxP * 100));
      const active = curProject === p[0] ? ' active' : '';
      const isWt = String(p[0]).startsWith('worktree:');
      const dispName = isWt
        ? `<span class="badge" style="margin-right:6px;padding:1px 6px;font-size:10.5px;">${wtTag}</span>${escHtml(String(p[0]).slice(9))}`
        : escHtml(p[0]);
      return `<div class="rank-row${active}" data-project="${escHtml(p[0])}" title="${escHtml(p[0])}">
        <div class="rank-top">
          <span class="rank-name">${dispName}</span>
          <span class="rank-val num">${fmt(p[6])}</span>
        </div>
        <div class="rank-meta num">
          <span>${p[1]} ${L('sess_unit')} · ${p[2]} ${L('turns_unit')}</span>
          <span>~$${p[7].toFixed(2)}</span>
        </div>
        <div class="rank-bar-bg"><div class="rank-bar-fill" style="width:${pct}%"></div></div>
      </div>`;
    }).join('');
  }

  const modHost = document.getElementById('modelRankHost');
  const mods = (d.models || []).slice(0, 8);
  if (!mods.length) {
    modHost.innerHTML = `<div style="padding:18px;text-align:center;color:var(--muted);font-size:12.5px;">${curLang === 'zh' ? '暂无模型记录' : 'No model data'}</div>`;
  } else {
    const maxM = Math.max(1, mods[0][5]);
    modHost.innerHTML = mods.map(m => {
      const pct = Math.max(3, Math.round(m[5] / maxM * 100));
      const metaLine = curLang === 'zh'
        ? `${m[1]} 轮 · 新入 ${fmt(m[2])} · 缓存 ${fmt(m[3])} · 出 ${fmt(m[4])}`
        : `${m[1]} turns · In ${fmt(m[2])} · Cache ${fmt(m[3])} · Out ${fmt(m[4])}`;
      return `<div class="rank-row readonly">
        <div class="rank-top">
          <span class="rank-name">${escHtml(m[0])}</span>
          <span class="rank-val num">${fmt(m[5])}</span>
        </div>
        <div class="rank-meta num">
          <span>${metaLine}</span>
          <span>~$${m[6].toFixed(2)}</span>
        </div>
        <div class="rank-bar-bg"><div class="rank-bar-fill" style="width:${pct}%;background:var(--accent-out);"></div></div>
      </div>`;
    }).join('');
  }
  const sessHost = document.getElementById('sessionRankHost');
  const allSess = d.sessions_top || [];
  document.getElementById('sessCountLabel').textContent = `(Top ${allSess.length})`;
  document.getElementById('toggleSessionsBtn').classList.toggle('hidden', allSess.length <= 8);
  document.getElementById('toggleSessionsBtn').textContent = curLang === 'zh'
    ? (showAllSessions ? '收起' : `展开全部 ${allSess.length} 条`)
    : (showAllSessions ? 'Collapse' : `Show all ${allSess.length}`);
  const sessList = showAllSessions ? allSess : allSess.slice(0, 8);
  if (!sessList.length) {
    sessHost.innerHTML = `<div style="padding:18px;text-align:center;color:var(--muted);font-size:12.5px;">${curLang === 'zh' ? '暂无会话记录' : 'No sessions'}</div>`;
  } else {
    const maxS = Math.max(1, sessList[0][8]);
    sessHost.innerHTML = sessList.map(s => {
      const pct = Math.max(3, Math.round(s[8] / maxS * 100));
      const active = curSession === s[0] ? ' active' : '';
      const metaLine = curLang === 'zh'
        ? `${escHtml(s[3])} · ${s[4]} 轮 · 新入 ${fmt(s[5])} · 缓存 ${fmt(s[6])} · ${s[10]}`
        : `${escHtml(s[3])} · ${s[4]} turns · In ${fmt(s[5])} · Cache ${fmt(s[6])} · ${s[10]}`;
      const bloatBadge = s[13]
        ? `<span class="src-tag src-est" style="margin-left:6px;" title="${curLang === 'zh' ? '长上下文高耗 · 建议适时精简或新开会话' : 'High avg context per turn · consider /compact or fresh session'}">${curLang === 'zh' ? `均轮 ${fmt(s[12])}` : `Avg ${fmt(s[12])}/turn`}</span>`
        : '';
      return `<div class="rank-row${active}" data-sid="${escHtml(s[0])}" data-title="${escHtml(s[2])}">
        <div class="rank-top">
          <span class="rank-name"><span class="badge" style="margin-right:6px;">${escHtml(s[1])}</span>${escHtml(s[2])}${bloatBadge}</span>
          <span class="rank-val num">${fmt(s[8])}${s[11] ? '~' : ''}</span>
        </div>
        <div class="rank-meta num">
          <span>${metaLine}</span>
          <span>~$${s[9].toFixed(2)}</span>
        </div>
        <div class="rank-bar-bg"><div class="rank-bar-fill" style="width:${pct}%;background:var(--accent-sess);"></div></div>
      </div>`;
    }).join('');
  }
}

document.getElementById('sessionRankHost').onclick = e => {
  const row = e.target.closest('.rank-row[data-sid]');
  if (!row) return;
  const sid = row.dataset.sid;
  if (curSession === sid) { curSession = ''; curSessionTitle = ''; }
  else { curSession = sid; curSessionTitle = row.dataset.title || sid; }
  load();
};
document.getElementById('toggleSessionsBtn').onclick = () => {
  showAllSessions = !showAllSessions;
  if (lastData) renderRankings(lastData);
};

document.getElementById('projRankHost').onclick = e => {
  const row = e.target.closest('.rank-row[data-project]');
  if (!row) return;
  const proj = row.dataset.project;
  curProject = curProject === proj ? '' : proj;
  load();
};

function buildFilterParams(extra = {}) {
  const params = new URLSearchParams({ agent: curAgent, range: curRange });
  if (curRange === 'custom') {
    const df = document.getElementById('dateFrom').value;
    const dt = document.getElementById('dateTo').value;
    if (df) params.set('from', df);
    if (dt) params.set('to', dt);
  }
  if (curProject) params.set('project', curProject);
  if (curSession) params.set('session', curSession);
  if (curMergeWt !== null) params.set('merge_wt', curMergeWt ? '1' : '0');
  Object.entries(extra).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') params.set(k, String(v));
  });
  return params;
}

async function fetchEvents(append = false) {
  const seq = ++evReqSeq;
  if (!append) evOffset = 0;
  const kw = document.getElementById('evSearch').value.trim();
  const params = buildFilterParams({
    date: curDate,
    q: kw,
    offset: evOffset,
    limit: 80,
  });
  const res = await fetch(`/api/events?${params.toString()}`, { cache: 'no-store' });
  const data = await res.json();
  if (seq !== evReqSeq) return;
  evTotal = data.total || 0;
  evRows = append ? evRows.concat(data.events || []) : (data.events || []);
  renderEventsTable();
}

function renderEventsTable() {
  document.getElementById('evCountLabel').textContent = curLang === 'zh'
    ? `（已加载 ${evRows.length} / 共 ${evTotal} 条）`
    : `(${evRows.length} / ${evTotal})`;
  document.getElementById('evTbody').innerHTML = evRows.map(ev => {
    const inTot = (ev[4] || 0) + (ev[5] || 0);
    const titleIn = curLang === 'zh'
      ? `新入 ${fmt(ev[4])} · 缓存 ${fmt(ev[5])} · 口径：${ev[8] ? '本地估算' : '实测精确'}`
      : `Uncached ${fmt(ev[4])} · Cache ${fmt(ev[5])} · ${ev[8] ? 'Estimated' : 'Measured'}`;
    const estMark = ev[8] ? '<span style="color:var(--muted);font-size:11px;margin-left:3px;">~</span>' : '';
    return `<tr>
      <td class="num" style="color:var(--muted);white-space:nowrap;">${escHtml(ev[0])}</td>
      <td><span class="badge">${escHtml(ev[1])}</span></td>
      <td class="ev-model" title="${escHtml(ev[2])}">${escHtml(ev[2])}</td>
      <td class="ev-ws" title="${escHtml(ev[3])}">${escHtml(ev[3])}</td>
      <td class="num ev-num" style="color:var(--muted);" title="${escHtml(titleIn)}">${fmt(inTot)}</td>
      <td class="num ev-num" style="color:var(--muted);">${fmt(ev[6])}</td>
      <td class="num ev-num" style="font-weight:600;" title="${escHtml(titleIn)}">${fmt(ev[7])}${estMark}</td>
    </tr>`;
  }).join('');
  document.getElementById('loadMoreBtn').classList.toggle('hidden', evRows.length >= evTotal);
}

let dirtyOverview = true, dirtyBilling = true;
function renderActiveTab() {
  if (!lastData) return;
  const onBilling = !document.getElementById('pageBilling').classList.contains('hidden');
  if (!onBilling && dirtyOverview) {
    renderOverview(lastData);
    dirtyOverview = false;
  } else if (onBilling && dirtyBilling) {
    renderAgentControls(lastData);
    const rangeLbl = getRangeDisplayLabel(lastData);
    document.getElementById('billingSubMeta').textContent = curLang === 'zh'
      ? `${rangeLbl} · ${lastData.sessions} 个会话 · ${lastData.turns} 轮推理 · 预估总费用 $${lastData.est_cost.toFixed(2)}`
      : `${rangeLbl} · ${lastData.sessions} sessions · ${lastData.turns} turns · Est. total $${lastData.est_cost.toFixed(2)}`;
    const tot = lastData.total_tokens || 0;
    const exactPct = tot ? (lastData.exact_tokens / tot * 100).toFixed(1) : '0.0';
    const hitPct = lastData.in_tokens ? (lastData.cache_read_tokens / lastData.in_tokens * 100).toFixed(1) : '0.0';
    const deltaTxt = (lastData.delta_tokens_pct !== null && lastData.delta_tokens_pct !== undefined)
      ? (curLang === 'zh'
        ? ` · 环比 ${lastData.delta_tokens_pct > 0 ? '+' : ''}${lastData.delta_tokens_pct}%`
        : ` · Prev ${lastData.delta_tokens_pct > 0 ? '+' : ''}${lastData.delta_tokens_pct}%`)
      : '';
    document.getElementById('bTotalTokens').textContent = `${fmt(lastData.total_tokens)} tokens`;
    document.getElementById('bExactSub').textContent = curLang === 'zh'
      ? `实测 ${exactPct}%${deltaTxt} · 均轮 ${fmt(lastData.avg_ctx_per_turn || 0)} 上下文`
      : `Measured ${exactPct}%${deltaTxt} · Avg ${fmt(lastData.avg_ctx_per_turn || 0)} ctx/turn`;
    document.getElementById('bUncTokens').textContent = `${fmt(lastData.in_uncached_tokens)} tokens`;
    document.getElementById('bUncCost').textContent = curLang === 'zh' ? `参考估算 $${lastData.cost_in.toFixed(2)}` : `Est. $${lastData.cost_in.toFixed(2)}`;
    document.getElementById('bCacheTokens').textContent = `${fmt(lastData.cache_read_tokens)} tokens`;
    document.getElementById('bCacheCost').textContent = curLang === 'zh'
      ? `命中 ${hitPct}% · 省 ~$${(lastData.cache_saved_cost ?? 0).toFixed(2)}`
      : `Hit ${hitPct}% · Saved ~$${(lastData.cache_saved_cost ?? 0).toFixed(2)}`;
    document.getElementById('bOutTokens').textContent = `${fmt(lastData.out_tokens)} tokens`;
    document.getElementById('bOutCost').textContent = curLang === 'zh'
      ? `参考估算 $${lastData.cost_out.toFixed(2)} · 均出 ${fmt(lastData.avg_out_per_turn || 0)} · 共 $${lastData.est_cost.toFixed(2)}`
      : `Est. $${lastData.cost_out.toFixed(2)} · Avg ${fmt(lastData.avg_out_per_turn || 0)}/turn · Total $${lastData.est_cost.toFixed(2)}`;
    renderChart(lastData);
    renderHourly(lastData);
    renderRankings(lastData);
    fetchEvents(false);
    dirtyBilling = false;
  }
}

function applyData(d, fromCache) {
  lastData = d;
  lastLoadAt = Date.now();
  if (d.config && typeof d.config.merge_worktrees === 'boolean') {
    curMergeWt = d.config.merge_worktrees;
  }
  document.getElementById('speedText').textContent = fromCache ? L('cache_tag') : `${d.compute_ms}ms`;
  dirtyOverview = true;
  dirtyBilling = true;
  syncHashState();
  renderActiveFilters();
  renderActiveTab();
}

async function load(refresh = false) {
  const seq = ++loadReqSeq;
  if (loadAbort) { try { loadAbort.abort(); } catch (_) {} loadAbort = null; }
  const params = buildFilterParams();
  const key = params.toString();
  if (!refresh && clientCache.has(key)) {
    document.getElementById('refIcon').classList.remove('spin');
    applyData(clientCache.get(key), true);
    return;
  }
  const ctrl = new AbortController();
  loadAbort = ctrl;
  if (refresh) {
    clientCache.clear();
    window._lastCalSig = '';
    params.set('refresh', '1');
    document.getElementById('refIcon').classList.add('spin');
  }
  try {
    const res = await fetch(`/api/data?${params.toString()}`, { cache: 'no-store', signal: ctrl.signal });
    const d = await res.json();
    clientCache.set(key, d);
    if (seq !== loadReqSeq) return;
    applyData(d, false);
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    throw err;
  } finally {
    if (seq === loadReqSeq) {
      loadAbort = null;
      document.getElementById('refIcon').classList.remove('spin');
    }
  }
}

document.querySelectorAll('#metricPills .pill').forEach(b => b.onclick = () => {
  document.querySelectorAll('#metricPills .pill').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  curMetric = b.dataset.metric;
  if (lastData) renderOverview(lastData);
});
document.querySelectorAll('#chartTypePills .pill').forEach(b => b.onclick = () => {
  document.querySelectorAll('#chartTypePills .pill').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  curChartType = b.dataset.ctype;
  syncHashState();
  if (lastData) renderChart(lastData);
});
document.getElementById('rangeSelect').onchange = e => {
  curRange = e.target.value;
  syncSelectLabels();
  document.getElementById('customDates').classList.toggle('hidden', curRange !== 'custom');
  if (curRange !== 'custom') load();
};
document.getElementById('dateFrom').onchange = () => { if (curRange === 'custom') load(); };
document.getElementById('dateTo').onchange = () => { if (curRange === 'custom') load(); };
document.getElementById('groupBySelect').onchange = e => {
  curGroupBy = e.target.value;
  syncSelectLabels();
  hiddenSeries.clear();
  syncHashState();
  if (lastData) renderChart(lastData);
};
document.getElementById('chartMetricSelect').onchange = e => {
  curChartMetric = e.target.value;
  syncSelectLabels();
  syncHashState();
  if (lastData) renderChart(lastData);
};
document.querySelectorAll('#hourlyMetricPills .pill').forEach(b => b.onclick = () => {
  document.querySelectorAll('#hourlyMetricPills .pill').forEach(x => x.classList.remove('active'));
  b.classList.add('active');
  curHourlyMetric = b.dataset.hmetric;
  syncHashState();
  if (lastData) renderHourly(lastData);
});

document.getElementById('mergeWtBtn').onclick = async () => {
  const nextVal = !(curMergeWt ?? true);
  curMergeWt = nextVal;
  document.getElementById('mergeWtBtn').classList.toggle('active', curMergeWt);
  if (!nextVal && curProject.startsWith('worktree:')) curProject = '';
  if (nextVal && (curProject.includes('/worktrees/') || curProject.includes('/.gemini/') || curProject.includes('/.cursor/'))) curProject = '';
  try {
    await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ merge_worktrees: curMergeWt }),
    });
  } catch (_) {}
  clientCache.clear();
  load(false);
};

document.getElementById('editBudgetBtn').onclick = () => {
  const ed = document.getElementById('budgetEditor');
  const inp = document.getElementById('budgetInput');
  const curBud = lastData && lastData.config ? Number(lastData.config.monthly_budget_usd || 0) : 0;
  inp.value = curBud > 0 ? String(curBud) : '';
  ed.classList.toggle('hidden');
  if (!ed.classList.contains('hidden')) inp.focus();
};
document.getElementById('cancelBudgetBtn').onclick = () => {
  document.getElementById('budgetEditor').classList.add('hidden');
};
async function saveBudget() {
  const raw = document.getElementById('budgetInput').value.trim();
  const val = raw === '' ? 0 : Math.max(0, Number(raw));
  if (!Number.isFinite(val)) return;
  const res = await fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ monthly_budget_usd: val }),
  });
  if (res.ok) {
    document.getElementById('budgetEditor').classList.add('hidden');
    clientCache.clear();
    load(false);
  }
}
document.getElementById('saveBudgetBtn').onclick = saveBudget;
document.getElementById('budgetInput').onkeydown = e => {
  if (e.key === 'Enter') { e.preventDefault(); saveBudget(); }
  else if (e.key === 'Escape') { e.preventDefault(); document.getElementById('budgetEditor').classList.add('hidden'); }
};

document.getElementById('editSubsBtn').onclick = () => {
  const ed = document.getElementById('subsEditor');
  const sel = document.getElementById('subAgentSelect');
  const inp = document.getElementById('subInput');
  const subs = (lastData && lastData.config && lastData.config.subscriptions) || {};
  inp.value = subs[sel.value] ? String(subs[sel.value]) : '';
  ed.classList.toggle('hidden');
  if (!ed.classList.contains('hidden')) inp.focus();
};
document.getElementById('subAgentSelect').onchange = () => {
  const subs = (lastData && lastData.config && lastData.config.subscriptions) || {};
  const v = subs[document.getElementById('subAgentSelect').value];
  document.getElementById('subInput').value = v ? String(v) : '';
};
document.getElementById('cancelSubBtn').onclick = () => {
  document.getElementById('subsEditor').classList.add('hidden');
};
async function saveSub() {
  const ag = document.getElementById('subAgentSelect').value;
  if (!ag) return;
  const raw = document.getElementById('subInput').value.trim();
  const val = raw === '' ? 0 : Math.max(0, Number(raw));
  if (!Number.isFinite(val)) return;
  const res = await fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ subscriptions: { [ag]: val } }),
  });
  if (res.ok) {
    document.getElementById('subsEditor').classList.add('hidden');
    clientCache.clear();
    load(false);
  }
}
document.getElementById('saveSubBtn').onclick = saveSub;
document.getElementById('subInput').onkeydown = e => {
  if (e.key === 'Enter') { e.preventDefault(); saveSub(); }
  else if (e.key === 'Escape') { e.preventDefault(); document.getElementById('subsEditor').classList.add('hidden'); }
};
document.getElementById('roiChips').onclick = async e => {
  const btn = e.target.closest('button[data-rm-sub]');
  if (!btn) return;
  const ag = btn.dataset.rmSub;
  const res = await fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ subscriptions: { [ag]: 0 } }),
  });
  if (res.ok) {
    clientCache.clear();
    load(false);
  }
};

document.getElementById('shareCardBtn').onclick = () => {
  const params = buildFilterParams({
    theme: document.documentElement.dataset.theme || 'light',
    lang: curLang,
    t: String(Date.now()),
  });
  const url = `/api/share.svg?${params.toString()}`;
  document.getElementById('sharePreviewImg').src = url;
  document.getElementById('shareDownloadLink').href = `${url}&dl=1`;
  document.getElementById('shareModal').classList.remove('hidden');
};
document.getElementById('closeShareBtn').onclick = () => {
  document.getElementById('shareModal').classList.add('hidden');
};
document.getElementById('shareModal').onclick = e => {
  if (e.target.id === 'shareModal') document.getElementById('shareModal').classList.add('hidden');
};

let lastAuditMarkdown = '';
async function openAiAuditModal() {
  const modal = document.getElementById('aiModal');
  const ansBox = document.getElementById('aiAnswerBox');
  const badge = document.getElementById('aiProviderBadge');
  const chipsEl = document.getElementById('aiPresetChips');
  const presets = curLang === 'zh'
    ? ['这周我最值得优化的省钱点是什么？', '哪些长会话发生了上下文膨胀？', '订阅套餐 ROI 划不划算？']
    : ['Where can I save the most spend?', 'Which sessions show context bloat?', 'Is my monthly plan ROI worth it?'];
  chipsEl.innerHTML = presets.map(q => `<button type="button" class="ctrl-btn" data-ai-q="${escHtml(q)}">${escHtml(q)}</button>`).join('');
  modal.classList.remove('hidden');
  ansBox.textContent = L('ai_loading');
  try {
    const res = await fetch(`/api/audit?${buildFilterParams().toString()}`);
    if (res.ok) {
      const data = await res.json();
      lastAuditMarkdown = data.audit_markdown || '';
      badge.textContent = data.llm_backend ? `${data.llm_backend.provider} · ${data.llm_backend.model}` : 'Offline Advisor';
      const sav = data.savings || {};
      const lines = [
        `${curLang === 'zh' ? '统计窗口' : 'Window'}: ${data.window_label} · ~$${Number(data.est_cost_usd || 0).toFixed(2)}`,
        sav.recommendations && sav.recommendations.length
          ? `${curLang === 'zh' ? '轻量化轮次切模型可省' : 'Lightweight-turn routing savings'}: ~$${Number(sav.est_savings_usd || 0).toFixed(2)} (${sav.total_candidate_turns}/${sav.window_turns} ${curLang === 'zh' ? '轮' : 'turns'})`
          : (curLang === 'zh' ? '轻量化切模型空间较小（缓存命中与模型选择已较合理）。' : 'Minimal flagship-to-mini routing upside detected in this window.'),
        '',
        lastAuditMarkdown,
      ];
      ansBox.textContent = lines.join('\n');
    }
  } catch (err) {
    ansBox.textContent = String(err);
  }
}
async function sendAiQuestion(questionText) {
  const q = String(questionText || document.getElementById('aiQuestionInput').value || '').trim();
  if (!q) return;
  const ansBox = document.getElementById('aiAnswerBox');
  const badge = document.getElementById('aiProviderBadge');
  ansBox.textContent = L('ai_loading');
  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q, range: curRange, agent: curAgent || null }),
    });
    if (res.ok) {
      const data = await res.json();
      lastAuditMarkdown = data.audit_markdown || lastAuditMarkdown;
      badge.textContent = data.offline_fallback ? 'Offline Advisor' : `${data.provider} · ${data.model}`;
      ansBox.textContent = data.answer || '';
    }
  } catch (err) {
    ansBox.textContent = String(err);
  }
}
document.getElementById('aiAuditBtn').onclick = openAiAuditModal;
document.getElementById('closeAiBtn').onclick = () => document.getElementById('aiModal').classList.add('hidden');
document.getElementById('aiModal').onclick = e => {
  if (e.target.id === 'aiModal') document.getElementById('aiModal').classList.add('hidden');
};
document.getElementById('aiAskSendBtn').onclick = () => sendAiQuestion();
document.getElementById('aiQuestionInput').onkeydown = e => {
  if (e.key === 'Enter') { e.preventDefault(); sendAiQuestion(); }
  else if (e.key === 'Escape') { e.preventDefault(); document.getElementById('aiModal').classList.add('hidden'); }
};
document.getElementById('aiPresetChips').onclick = e => {
  const btn = e.target.closest('button[data-ai-q]');
  if (!btn) return;
  const q = btn.dataset.aiQ;
  document.getElementById('aiQuestionInput').value = q;
  sendAiQuestion(q);
};
document.getElementById('copyAuditBtn').onclick = async () => {
  const txt = lastAuditMarkdown || document.getElementById('aiAnswerBox').textContent || '';
  if (!txt) return;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(txt);
    } else {
      const ta = document.createElement('textarea');
      ta.value = txt;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    const btn = document.getElementById('copyAuditBtn');
    const prev = L('btn_copy_audit');
    btn.textContent = L('btn_copied');
    setTimeout(() => { btn.textContent = prev; }, 1600);
  } catch (_) {}
};

let searchTimer = 0;
document.getElementById('evSearch').oninput = () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => fetchEvents(false), 160);
};
document.getElementById('loadMoreBtn').onclick = () => {
  evOffset += 80;
  fetchEvents(true);
};
document.getElementById('refreshBtn').onclick = () => load(true);
document.getElementById('csvBtn').onclick = () => {
  const kw = document.getElementById('evSearch').value.trim();
  const params = buildFilterParams({ date: curDate, q: kw });
  window.location.href = `/api/export.csv?${params.toString()}`;
};

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible' && Date.now() - lastLoadAt > 15000) {
    load(true);
  }
});

window.addEventListener('keydown', e => {
  if (document.activeElement.tagName === 'INPUT') {
    if (e.key === 'Escape') document.activeElement.blur();
    return;
  }
  const map = { '1': 'today', '2': 'week', '3': 'month', '4': '7d', '5': '30d', '6': 'all' };
  if (map[e.key]) {
    curRange = map[e.key];
    document.getElementById('rangeSelect').value = curRange;
    syncSelectLabels();
    document.getElementById('customDates').classList.add('hidden');
    load();
  } else if (e.key === 'r') {
    load(true);
  } else if (e.key === '/') {
    e.preventDefault();
    switchPage('billing');
    document.getElementById('evSearch').focus();
  } else if (e.key === 'Escape') {
    const aiModal = document.getElementById('aiModal');
    if (aiModal && !aiModal.classList.contains('hidden')) { aiModal.classList.add('hidden'); return; }
    const modal = document.getElementById('shareModal');
    if (modal && !modal.classList.contains('hidden')) { modal.classList.add('hidden'); return; }
    let dirty = false;
    if (curDate) { curDate = ''; dirty = true; }
    if (curSession || curProject) { curSession = ''; curSessionTitle = ''; curProject = ''; load(); return; }
    if (dirty) { renderActiveFilters(); syncHashState(); fetchEvents(false); }
  }
});

let sseSource = null, lastSseRev = null;
function initSSE() {
  if (!window.EventSource) return;
  try {
    sseSource = new EventSource('/api/stream');
    sseSource.onopen = () => {
      const dot = document.querySelector('#speedTag .speed-dot');
      if (dot) dot.classList.add('live');
    };
    sseSource.onmessage = evt => {
      try {
        const msg = JSON.parse(evt.data);
        if (lastSseRev === null) {
          lastSseRev = msg.rev;
          return;
        }
        if (msg.rev && msg.rev !== lastSseRev) {
          lastSseRev = msg.rev;
          clientCache.clear();
          window._lastCalSig = '';
          load(false);
        }
      } catch (_) {}
    };
    sseSource.onerror = () => {
      const dot = document.querySelector('#speedTag .speed-dot');
      if (dot) dot.classList.remove('live');
    };
  } catch (_) {}
}
window.addEventListener('pagehide', () => {
  if (sseSource) { try { sseSource.close(); } catch (_) {} sseSource = null; }
});

applyLangDOM();
restoreHashState();
if (curPage !== 'overview') {
  document.querySelectorAll('.nav-tab').forEach(t => t.classList.toggle('active', t.dataset.page === curPage));
  document.getElementById('pageOverview').classList.toggle('hidden', curPage !== 'overview');
  document.getElementById('pageBilling').classList.toggle('hidden', curPage !== 'billing');
}
load();
initSSE();
