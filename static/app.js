/* BillSense — dashboard frontend logic */

const $ = (id) => document.getElementById(id);

let trendChart = null;
let categoryChart = null;

function show(id) { $(id).classList.remove("hidden"); }

function setUploadStatus(text, ok) {
  const el = $("upload-status");
  el.textContent = text;
  el.className = "status " + (ok ? "ok" : "error");
}

function formatMoney(n) {
  return "\u20B9" + Number(n).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });
}

async function postJson(url, body) {
  const res = await fetch(url, body);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || "Request failed (" + res.status + ")");
  }
  return res.json();
}

/* ---- upload -------------------------------------------------- */
$("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = $("file-input").files[0];
  if (!file) return;

  const btn = $("upload-btn");
  btn.disabled = true;
  setUploadStatus("Analyzing " + file.name + " ...", true);

  try {
    const formData = new FormData();
    formData.append("file", file);
    const summary = await postJson("/api/upload", { method: "POST", body: formData });
    setUploadStatus(
      "Parsed " + summary.rows + " transactions · " +
      "total " + formatMoney(summary.total_spend), true);
    await refreshDashboard();
  } catch (err) {
    setUploadStatus(err.message, false);
  } finally {
    btn.disabled = false;
  }
});

/* ---- dashboard ------------------------------------------------ */
async function refreshDashboard() {
  const insights = await postJson("/api/analyze", { method: "GET" });

  $("kpi-total").textContent = formatMoney(insights.total_spend);
  $("kpi-count").textContent = insights.transaction_count;
  $("kpi-cats").textContent =
    insights.category_breakdown.labels.length;
  ["kpi-row", "charts-row", "bottom-row"].forEach(show);

  renderAlerts(insights.alerts);
  renderTrend(insights.monthly_trend);
  renderCategories(insights.category_breakdown);
  renderVendors(insights.top_vendors);
}

function renderAlerts(alerts) {
  const section = $("alerts-section");
  const list = $("alerts-list");
  list.innerHTML = "";
  if (!alerts || alerts.length === 0) {
    section.classList.add("hidden");
    return;
  }
  for (const a of alerts) {
    const li = document.createElement("li");
    li.textContent =
      a.category + " spend up " + a.change_pct + "% (" +
      formatMoney(a.previous) + " \u2192 " + formatMoney(a.current) + ")";
    list.appendChild(li);
  }
  show("alerts-section");
}

function renderTrend(trend) {
  if (trendChart) trendChart.destroy();
  trendChart = new Chart($("trend-chart"), {
    type: "line",
    data: {
      labels: trend.labels,
      datasets: [{
        label: "Monthly spend",
        data: trend.values,
        borderColor: "#2563eb",
        backgroundColor: "rgba(37,99,235,0.15)",
        fill: true,
        tension: 0.3,
      }],
    },
    options: { plugins: { legend: { display: false } } },
  });
}

function renderCategories(cats) {
  if (categoryChart) categoryChart.destroy();
  categoryChart = new Chart($("category-chart"), {
    type: "doughnut",
    data: {
      labels: cats.labels,
      datasets: [{
        data: cats.values,
        backgroundColor: [
          "#2563eb", "#16a34a", "#f59e0b", "#dc2626",
          "#8b5cf6", "#0891b2", "#db2777", "#65a30d",
        ],
      }],
    },
  });
}

function renderVendors(vendors) {
  const body = $("vendor-table").querySelector("tbody");
  body.innerHTML = "";
  for (const v of vendors) {
    const tr = document.createElement("tr");
    const tdName = document.createElement("td");
    const tdAmount = document.createElement("td");
    tdName.textContent = v.vendor;
    tdAmount.textContent = formatMoney(v.amount);
    tr.append(tdName, tdAmount);
    body.appendChild(tr);
  }
}

/* ---- report --------------------------------------------------- */
$("report-btn").addEventListener("click", async () => {
  try {
    const data = await postJson("/api/report", { method: "GET" });
    const out = $("report-output");
    out.textContent = data.report;
    out.classList.remove("hidden");
  } catch (err) {
    alert(err.message);
  }
});