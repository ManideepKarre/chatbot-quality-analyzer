const API_BASE = window.API_BASE || "http://127.0.0.1:5001";

const QUALITY_COLOR = {
  "Good": "var(--status-good)",
  "Needs Improvement": "var(--status-warning)",
  "Poor": "var(--status-critical)",
};
const SENTIMENT_COLOR = {
  "Positive": "var(--diverging-pos)",
  "Neutral": "var(--diverging-neu)",
  "Negative": "var(--diverging-neg)",
};
const CATEGORY_COLOR_ORDER = ["var(--series-1)", "var(--series-2)", "var(--series-3)", "var(--series-4)", "var(--series-5)"];

const QUALITY_ORDER = ["Good", "Needs Improvement", "Poor"];
const SENTIMENT_ORDER = ["Positive", "Neutral", "Negative"];

// ---- tabs ----
const tabDashboard = document.getElementById("tab-dashboard");
const tabAnalyze = document.getElementById("tab-analyze");
const viewDashboard = document.getElementById("view-dashboard");
const viewAnalyze = document.getElementById("view-analyze");

tabDashboard.addEventListener("click", () => switchTab("dashboard"));
tabAnalyze.addEventListener("click", () => switchTab("analyze"));

function switchTab(name) {
  const isDash = name === "dashboard";
  tabDashboard.classList.toggle("active", isDash);
  tabAnalyze.classList.toggle("active", !isDash);
  viewDashboard.classList.toggle("active", isDash);
  viewAnalyze.classList.toggle("active", !isDash);
}

// ---- dashboard ----
async function loadDashboard() {
  const res = await fetch(`${API_BASE}/api/stats`);
  if (!res.ok) throw new Error("Failed to load stats");
  const stats = await res.json();
  renderStatTiles(stats);
  renderQualityChart(stats);
  renderSentimentChart(stats);
  renderCategoryChart(stats);
  renderIssuesChart(stats);
  renderTrendChart(stats);

  const acc = stats.model_metrics;
  document.getElementById("footer-accuracy").textContent =
    `Quality model accuracy: ${(acc.quality_model_accuracy * 100).toFixed(1)}% · Sentiment model accuracy: ${(acc.sentiment_model_accuracy * 100).toFixed(1)}%`;
}

function statTile(label, value) {
  const div = document.createElement("div");
  div.className = "stat-tile";
  div.innerHTML = `<div class="label">${escapeHtml(label)}</div><div class="value">${escapeHtml(String(value))}</div>`;
  return div;
}

function renderStatTiles(stats) {
  const grid = document.getElementById("stat-grid");
  grid.innerHTML = "";
  grid.appendChild(statTile("Conversations analyzed", stats.total_conversations.toLocaleString()));
  grid.appendChild(statTile("Resolution rate", stats.resolution_rate_pct + "%"));
  grid.appendChild(statTile("Escalation rate", stats.escalation_rate_pct + "%"));
  grid.appendChild(statTile("Avg. response time", stats.avg_response_time_seconds + "s"));
  grid.appendChild(statTile("Quality model accuracy", (stats.model_metrics.quality_model_accuracy * 100).toFixed(1) + "%"));
  grid.appendChild(statTile("Sentiment model accuracy", (stats.model_metrics.sentiment_model_accuracy * 100).toFixed(1) + "%"));
}

function renderQualityChart(stats) {
  const data = QUALITY_ORDER
    .filter((k) => k in stats.quality_distribution)
    .map((k) => ({ label: k, value: stats.quality_distribution[k], color: QUALITY_COLOR[k] }));
  renderBarChart(document.getElementById("chart-quality"), data);
}

function renderSentimentChart(stats) {
  const data = SENTIMENT_ORDER
    .filter((k) => k in stats.sentiment_distribution)
    .map((k) => ({ label: k, value: stats.sentiment_distribution[k], color: SENTIMENT_COLOR[k] }));
  renderBarChart(document.getElementById("chart-sentiment"), data);
}

function renderCategoryChart(stats) {
  const entries = Object.entries(stats.category_distribution).sort((a, b) => b[1] - a[1]);
  const data = entries.map(([label, value], i) => ({
    label: label.charAt(0).toUpperCase() + label.slice(1),
    value,
    color: CATEGORY_COLOR_ORDER[i % CATEGORY_COLOR_ORDER.length],
  }));
  renderBarChart(document.getElementById("chart-category"), data);
}

const ISSUE_LABELS = {
  generic_unhelpful_response: "Generic / unhelpful response",
  no_clear_resolution: "No resolution reached",
  slow_response: "Slow response",
  escalated: "Escalated to human",
  too_short: "Response too short",
};

function renderIssuesChart(stats) {
  const entries = Object.entries(stats.issue_frequency).sort((a, b) => b[1] - a[1]);
  const data = entries.map(([label, value]) => ({
    label: ISSUE_LABELS[label] || label,
    value,
    color: "var(--series-1)",
  }));
  renderBarChart(document.getElementById("chart-issues"), data);
}

function renderTrendChart(stats) {
  const data = stats.daily_trend.map((row) => ({
    x: row.date,
    y: row.avg_quality_score,
    meta: row,
  }));
  renderLineChart(document.getElementById("chart-trend"), data, {
    yMin: 0, yMax: 2, formatY: (v) => v.toFixed(1), yTicks: [0, 1, 2],
  });
}

// ---- analyzer ----
const EXAMPLES = {
  good: {
    customer: "Why was I charged twice this month?",
    bot: "I checked your account and see the duplicate charge from Aug 12 — I've refunded $24.99 and it should appear within 3-5 business days. Anything else I can help with?",
  },
  mediocre: {
    customer: "My order arrived damaged, what do I do?",
    bot: "I understand your frustration. Let me look into your account, one moment please.",
  },
  poor: {
    customer: "This is ridiculous, I was charged twice this month and nobody fixed it!",
    bot: "I don't understand your question. Can you rephrase?",
  },
};

document.querySelectorAll(".example-row button").forEach((btn) => {
  btn.addEventListener("click", () => {
    const ex = EXAMPLES[btn.dataset.example];
    document.getElementById("input-customer").value = ex.customer;
    document.getElementById("input-bot").value = ex.bot;
  });
});

document.getElementById("btn-analyze").addEventListener("click", runAnalyze);

async function runAnalyze() {
  const customer_message = document.getElementById("input-customer").value.trim();
  const bot_response = document.getElementById("input-bot").value.trim();
  const resultEl = document.getElementById("analyze-result");
  const btn = document.getElementById("btn-analyze");

  if (!customer_message || !bot_response) {
    resultEl.innerHTML = '<p class="empty-state">Please fill in both fields.</p>';
    return;
  }

  btn.disabled = true;
  btn.textContent = "Analyzing…";
  try {
    const res = await fetch(`${API_BASE}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ customer_message, bot_response }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "Request failed");
    const data = await res.json();
    renderAnalyzeResult(data);
  } catch (err) {
    resultEl.innerHTML = `<p class="empty-state">Error: ${escapeHtml(err.message)}. Is the backend running on ${API_BASE}?</p>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Analyze";
  }
}

function pillClass(kind, label) {
  if (kind === "quality") return label === "Good" ? "good" : label === "Poor" ? "critical" : "warn";
  return label === "Positive" ? "pos" : label === "Negative" ? "neg" : "neu";
}

function renderAnalyzeResult(data) {
  const resultEl = document.getElementById("analyze-result");
  const qClass = pillClass("quality", data.quality_label);
  const sClass = pillClass("sentiment", data.sentiment_label);

  const issuesHtml = data.issues.length
    ? `<ul class="issue-list">${data.issues.map((i) => `<li><strong>${escapeHtml(labelizeCode(i.code))}</strong><br/>${escapeHtml(i.detail)}</li>`).join("")}</ul>`
    : '<p class="empty-state">No issues flagged.</p>';

  const suggestionsHtml = `<ul class="suggestion-list">${data.suggestions.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>`;

  resultEl.innerHTML = `
    <div class="result-row">
      <span class="pill ${qClass}"><span class="dot" style="background:currentColor"></span>${escapeHtml(data.quality_label)} · ${(data.quality_confidence * 100).toFixed(0)}%</span>
      <span class="pill ${sClass}"><span class="dot" style="background:currentColor"></span>${escapeHtml(data.sentiment_label)} · ${(data.sentiment_confidence * 100).toFixed(0)}%</span>
    </div>
    <h3 style="font-size:0.86rem;margin-bottom:6px;">Flagged issues</h3>
    ${issuesHtml}
    <h3 style="font-size:0.86rem;margin:14px 0 6px;">Suggestions</h3>
    ${suggestionsHtml}
  `;
}

function labelizeCode(code) {
  return ISSUE_LABELS[code] || code.replace(/_/g, " ");
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

// ---- init ----
loadDashboard().catch((err) => {
  document.getElementById("stat-grid").innerHTML =
    `<p class="empty-state">Could not reach the API at ${API_BASE}. Make sure the backend server is running (see README). (${escapeHtml(err.message)})</p>`;
});
