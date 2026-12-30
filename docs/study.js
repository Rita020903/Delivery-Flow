"use strict";

// Read only recorded predictions. The second pass gets counts, never a verdict.
const el = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const zh = params.get("lang") === "zh";
const lang = zh ? "zh" : "en";
const t = (en, cn) => zh ? cn : en;
const esc = value => String(value ?? "").replace(/[&<>"']/g, ch =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[ch]);
const groups = {
  all: t("All primary cases", "全部主测"),
  progress: t("Progress", "交付进度"),
  risk: t("Risk alerts", "延期预警"),
  attribution: t("Attribution", "异常归因"),
  control: t("Risk retest · Counts supplied", "预警复测 · 补入数值")
};
const outcomes = {
  all: t("All", "全部"),
  failed: t("Failed", "未通过"),
  passed: t("Passed", "通过"),
  invalid: t("Invalid", "格式无效"),
  missed: t("Missed", "漏报"),
  false_alarm: t("False alarms", "误报")
};
const labels = {
  correct: t("Correct", "正确"), wrong: t("Wrong", "答错"), invalid: t("Invalid", "格式无效"),
  missed: t("Missed", "漏报"), false_alarm: t("False alarm", "误报")
};
const fields = {
  queue: t("Queued", "已流入待交"), upstream: t("Upstream", "上游未流入"),
  earlier: t("Earlier", "更早截止未交"), due: t("Due in days", "截止相对天数"),
  offset: t("Extra days", "顺延天数"), weekly: t("First submissions", "近七日首交"),
  pool: t("Pace", "速率范围")
};
const valid = (obj, value) => Object.hasOwn(obj, value) ? value : "all";
const riskOnly = value => value === "missed" || value === "false_alarm";
let group = params.get("mode") === "control" ? "control" : valid(groups, params.get("group"));
let result = valid(outcomes, params.get("result"));
let cases = [], byId, current;
const hasRisk = () => ["all", "risk", "control"].includes(group);
if (riskOnly(result) && !hasRisk()) group = "risk";
const inGroup = (r, key) => key === "all" || (key === "control" ? Boolean(r.control) : r.group === key);
const answer = row => group === "control" ? row.control : row;

function outcome(row, reply) {
  if (reply.passed) return "correct";
  if (reply.status === "invalid") return "invalid";
  if (row.group !== "risk") return "wrong";
  return row.expected === "ALERT" ? "missed" : "false_alarm";
}
function matches(row, value = result) {
  if (!inGroup(row, group)) return false;
  const reply = answer(row);
  if (value === "failed") return !reply.passed;
  if (value === "passed") return reply.passed;
  return value === "all" || outcome(row, reply) === value;
}
function link(row, language = lang) {
  const query = new URLSearchParams({lang: language});
  if (group === "control") {
    query.set("group", "risk");
    query.set("mode", "control");
  } else if (group !== "all") query.set("group", group);
  if (result !== "all" && (!row || matches(row))) query.set("result", result);
  return "?" + query + (row ? "#" + encodeURIComponent(row.id) : "");
}
function intro(model) {
  document.documentElement.lang = zh ? "zh-CN" : "en";
  document.title = "Delivery Flow · " + t("Qwen replay", "Qwen 评测回放");
  el("demo").href = document.querySelector(".brand").href = "../?lang=" + lang;
  el("demo").textContent = t("Demo", "工作台");
  el("report").textContent = t("Report ↗", "报告 ↗");
  el("language").textContent = t("中文", "EN");
  el("language").lang = zh ? "en" : "zh";
  el("picker").setAttribute("aria-label", t("Select case", "选择案例"));
  el("groups").setAttribute("aria-label", t("Passed by group", "各组通过题数"));
  el("filters").setAttribute("aria-label", t("Filter by result", "按结果筛选"));
  el("intro").innerHTML = `
    <h1>${t("Can Qwen spot a delivery shortfall?", "Qwen 能发现交付缺口吗？")}</h1>
    <p>${esc(model)} · ${t("Recorded local run on synthetic delivery records in Chinese. English translations are for reference.",
      "模拟交付记录，中文提问，本机实测回放。页面不在线调用模型。")}
      <a href="./qwen-local.json">${t("Raw JSON", "原始记录")}</a></p>
    <p>${t("Scores show strict passes. The separate risk retest adds computed demand and capacity to the same inputs.",
      "下方为严格通过数。预警复测在相同题目中补入程序计算的累计待办与预计容量，单独计分。")}</p>`;
}

function renderFilters() {
  el("groups").innerHTML = Object.entries(groups).map(([key, title]) => {
    const rows = cases.filter(r => inGroup(r, key));
    const count = rows.filter(r => (key === "control" ? r.control : r).passed).length;
    return `<button data-group="${key}" aria-pressed="${key === group}">
      ${title}<b>${count}<small> / ${rows.length}</small></b></button>`;
  }).join("");
  const rows = cases.filter(r => inGroup(r, group));
  el("filters").innerHTML = Object.entries(outcomes).map(([key, title]) => {
    if (riskOnly(key) && !hasRisk()) return "";
    const count = rows.filter(r => matches(r, key)).length;
    const expected = key === "missed" ? "ALERT" : "CLEAR";
    const base = rows.filter(r => r.group === "risk" && r.expected === expected).length;
    return `<button data-result="${key}" aria-pressed="${key === result}">${title} <b>${count}${riskOnly(key) ? "/" + base : ""}</b></button>`;
  }).join("");
  if (hasRisk()) {
    const tests = rows.filter(r => r.control);
    const pairs = tests.filter(r => r.id < r.pair);
    const both = pairs.filter(r => answer(r).passed && answer(byId.get(r.pair)).passed).length;
    const alerts = tests.filter(r => answer(r).prediction === "ALERT").length;
    const title = group === "control" ? t("Retest", "复测") : t("Primary", "主测");
    el("guide").textContent = title + " · " + t(
      `${alerts}/${tests.length} replies were ALERT. Both cases passed in ${both}/${pairs.length} pairs. Misses and false alarms use required alerts and clear cases respectively. These are capacity checks.`,
      `${tests.length} 题中 ${alerts} 次预警，${pairs.length} 对中 ${both} 对两题都对。漏报按应预警题统计，误报按无缺口题统计。预警仅反映容量缺口。`);
  } else {
    el("guide").textContent = t("Failed cases include invalid response formats.", "未通过包含格式无效的回答。");
  }
}

const question = row => zh ? row.question : row.en;
const ledger = row => zh ? row.input : row.input_en;
const explanation = row => zh ? row.rule : row.rule_en;
const output = reply => reply.output === "" ? t("(empty)", "（空输出）") : reply.output;
const topic = row => explanation(row).split(zh ? "。" : ". ")[0];
function change(row) {
  const other = byId.get(row.pair);
  if (!row.facts || !other?.facts) return null;
  const field = Object.keys(fields).find(k => row.facts[k] !== other.facts[k]);
  if (!field) return null;
  const show = r => field === "pool" ? (r.facts.pool ? t("full team", "全团队") : t("group", "本组")) : r.facts[field];
  return {label: fields[field], from: show(row), to: show(other), other};
}
function short(row) {
  const diff = change(row);
  if (row.group === "attribution" && /^A0[1-8]$/.test(row.id)) return ledger(row).split("\n")[0];
  return diff ? `${topic(row)} · ${diff.label} ${diff.from}` : question(row);
}
function prediction(row, reply, title) {
  const state = outcome(row, reply);
  const chosen = row.control && reply === answer(row) ? " selected" : "";
  const raw = output(reply);
  return `<div class="answer ${state}${chosen}">
    ${title}<code class="${raw.length > 10 ? "long" : ""}">${esc(raw)}</code>
    <b class="verdict">${labels[state]}</b></div>`;
}
function comparison(row) {
  const diff = change(row);
  if (!diff) return "";
  const {label, from, to, other} = diff;
  const same = answer(other).output.trim() === answer(row).output.trim();
  const notes = same ? t("Same reply", "回答相同") : t("Different reply", "回答变化");
  const capacity = row.calculation && other.calculation
    ? t("Capacity", "容量") + " " + esc(row.calculation.capacity) + " → " + esc(other.calculation.capacity)
    : "";
  return `<div class="compare">
    <a href="${esc(link(other))}" data-case="${esc(other.id)}">${t("Compare", "对照")} ${esc(other.id)} ↗</a>
    <span>${esc(label)} ${esc(from)} → ${esc(to)} · ${capacity} · ${t("Expected", "应答")} ${esc(other.expected)}</span>
    <span>${group === "control" ? t("Retest", "复测") : t("Primary", "主测")} · ${notes}</span>
  </div>`;
}

function detail(row, rows) {
  const index = rows.indexOf(row);
  const primary = prediction(row, row, row.control ? t("Qwen · Primary", "Qwen 主测") : "Qwen");
  const control = row.control ? prediction(row, row.control, t("Qwen · Retest", "Qwen 复测")) : "";
  const added = row.control ? ledger(row.control).slice(ledger(row).length).trim() : "";
  const reference = row.expected === "ALERT" ? t("Alert required", "应预警") : t("No alert", "无需预警");
  const prompt = row.control ? t("Retest addition", "仅复测补充") : "";
  const hasAnswer = row.id === "P01" && row.expected === "65" && row.output === "采集积压=计划−采集通过 = 288−223 = 65条视频";
  const warning = hasAnswer
    ? t("The answer 65 is correct. The extra text failed the number-only format check.",
        "模型算出 65 条，数值正确。题目仅接受单个数字，额外文字导致严格计分未通过。")
    : outcome(row, answer(row)) === "invalid"
    ? t("This response falls outside the allowed format. It counts as a failed case.", "这条回复超出了规定格式，计为未通过。") : "";
  el("detail").innerHTML = `
    <div class="meta">
      <b>${esc(row.id)}</b> · ${row.control ? esc(topic(row)) : groups[row.group]}
      <div class="pager">
        <button data-step="-1" aria-label="${t("Previous case", "上一题")}" ${index === 0 ? "disabled" : ""}>←</button>
        <span>${index + 1}/${rows.length}</span>
        <button data-step="1" aria-label="${t("Next case", "下一题")}" ${index === rows.length-1 ? "disabled" : ""}>→</button>
      </div>
    </div>
    <h2 aria-live="polite" aria-atomic="true">${esc(question(row))}</h2>
    <pre>${esc(ledger(row))}</pre>
    ${added ? `<p class="note"><b>${prompt}</b> · ${esc(added)}</p>` : ""}
    <div class="answers${row.control ? " risk" : ""}">
      <div class="answer reference">${t("Expected", "期望结果")}
        <code>${esc(row.expected)}</code>
        ${row.control ? `<b class="verdict">${reference}</b>` : ""}
      </div>${primary}${control}
    </div>
    <section class="check">
      <h3>${t("Evidence check", "核对依据")}</h3>
      <p>${esc(explanation(row))}</p>
      ${warning ? `<p class="note">${warning}</p>` : ""}
    </section>
    ${comparison(row)}
    <details>
      <summary>${t("Original Chinese prompts", "模型收到的中文原文")}</summary>
      <p>${t("Instructions", "系统指令")}</p><pre lang="zh-CN">${esc(instructions[row.group])}</pre>
      <p>${t("Primary", "主测")}</p><pre lang="zh-CN">${esc(row.input)}\n${esc(row.question)}</pre>
      ${row.control ? `<p>${t("Retest", "复测")}</p><pre lang="zh-CN">${esc(row.control.input)}\n${esc(row.question)}</pre>` : ""}
    </details>`;
}

function render(id) {
  const rows = cases.filter(r => matches(r));
  current = rows.find(r => r.id === id) || rows.find(r => r.id === "R16")
    || rows.find(r => outcome(r, answer(r)) === "missed")
    || rows.find(r => !answer(r).passed) || rows[0];
  history.replaceState(null, "", link(current));
  el("language").href = link(current, zh ? "en" : "zh");
  const rail = el("rail"), picker = el("picker");
  rail.hidden = picker.hidden = !current;
  el("detail").classList.toggle("empty", !current);
  if (!current) {
    el("detail").innerHTML = `<p>${t("No matching cases in this group.", "本组没有符合条件的案例。")}</p>
      <button data-result="all">${t("Show whole group", "查看本组全部案例")}</button>`;
    return;
  }
  rail.innerHTML = rows.map(r => {
    const key = outcome(r, answer(r));
    return `<a class="row" data-case="${esc(r.id)}" href="${esc(link(r))}" aria-current="${r === current}">
      <b>${esc(r.id)}</b><span>${esc(short(r))}</span><strong class="${key}">${labels[key]}</strong>
    </a>`;
  }).join("");
  picker.innerHTML = rows.map(r =>
    `<option value="${esc(r.id)}">${esc(r.id)} · ${labels[outcome(r, answer(r))]} · ${esc(short(r))}</option>`
  ).join("");
  picker.value = current.id;
  const active = rail.querySelector('[aria-current="true"]');
  const offset = active.getBoundingClientRect().top - rail.getBoundingClientRect().top;
  if (offset < 0 || offset + active.offsetHeight > rail.clientHeight) {
    rail.scrollTop += offset - (rail.clientHeight - active.offsetHeight) / 2;
  }
  detail(current, rows);
}

function visit(id) {
  const row = byId.get(id);
  if (row && !inGroup(row, group)) group = row.group;
  if (row && !matches(row)) result = "all";
  renderFilters();
  render(id);
}
function focusCurrent(root) {
  el(root).querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
}
function bindEvents() {
  window.addEventListener("hashchange", () => visit(location.hash.slice(1)));
  el("picker").addEventListener("change", event => render(event.target.value));
  el("review").addEventListener("click", event => {
    const button = event.target.closest("button, [data-case]");
    if (!button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const data = button.dataset;
    if (data.case) {
      event.preventDefault();
      const fromPair = button.closest(".compare");
      visit(data.case);
      if (fromPair) {
        el("detail").querySelector("[data-case]")?.focus({preventScroll:true});
        if (el("detail").getBoundingClientRect().top < 0) el("detail").scrollIntoView({block:"start"});
      } else {
        el("rail").querySelector('[aria-current="true"]').focus({preventScroll:true});
      }
    } else if (data.step) {
      const rows = cases.filter(r => matches(r));
      const next = rows[rows.indexOf(current) + Number(data.step)];
      if (next) render(next.id);
      const pager = el("detail");
      (pager.querySelector(`[data-step="${data.step}"]:enabled`) || pager.querySelector("[data-step]:enabled"))?.focus({preventScroll:true});
    } else if (data.group) {
      group = data.group;
      result = "all";
      renderFilters();
      render(current?.id);
      focusCurrent("groups");
    } else if (data.result) {
      result = data.result;
      renderFilters();
      render(current?.id);
      focusCurrent("filters");
    }
  });
}

let instructions = {};
async function loadReplay() {
  try {
    const response = await fetch("./qwen-local.json");
    if (!response.ok) throw Error(response.status);
    const data = await response.json();
    cases = data.cases;
    byId = new Map(cases.map(row => [row.id, row]));
    instructions = data.protocol.system;
    if (!cases.length || !cases.every(r => Object.hasOwn(instructions, r.group))) throw Error("Invalid replay");
    intro(data.model);
    el("review").hidden = false;
    visit(location.hash.slice(1));
    bindEvents();
  } catch (error) {
    console.error(error);
    el("review").hidden = true;
    el("intro").textContent = t("Could not read the replay. Use HTTP or open the report above.",
      "无法读取评测，请通过 HTTP 打开，或查看上方报告。");
  }
}
loadReplay();
