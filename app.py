"""Senior-grade Web App for Solopreneur OS (Meera's Home Bakery)."""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from bakery_os import process_messages

SAMPLE_PATH = Path(__file__).parent / "data" / "sample_messages.txt"
DEFAULT_MESSAGES = SAMPLE_PATH.read_text(encoding="utf-8") if SAMPLE_PATH.exists() else ""

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Solopreneur OS — Meera's Home Bakery</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #f6f2eb;
      --surface: #ffffff;
      --surface-alt: #faf7f2;
      --ink: #1e1510;
      --muted: #6e5d53;
      --border: #e5dbd0;
      --accent: #c25520;
      --accent-hover: #a34315;
      --accent-soft: #fae7dc;
      --ok: #15803d;
      --ok-bg: #dcfce7;
      --warn: #b91c1c;
      --warn-bg: #fee2e2;
      --amber: #b45309;
      --amber-bg: #fef3c7;
      --shadow-sm: 0 1px 3px rgba(30, 21, 16, 0.06);
      --shadow-md: 0 12px 32px rgba(30, 21, 16, 0.08);
      --radius: 16px;
    }
    [data-theme="dark"] {
      --bg: #110e0c;
      --surface: #1b1613;
      --surface-alt: #241d19;
      --ink: #f5efe9;
      --muted: #a8998f;
      --border: #2f2621;
      --accent: #e06d38;
      --accent-hover: #f07d48;
      --accent-soft: rgba(224, 109, 56, 0.16);
      --ok: #4ade80;
      --ok-bg: rgba(74, 222, 128, 0.14);
      --warn: #f87171;
      --warn-bg: rgba(248, 113, 113, 0.14);
      --amber: #fbbf24;
      --amber-bg: rgba(251, 191, 36, 0.14);
      --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.45);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
      transition: background 0.25s ease, color 0.25s ease;
      -webkit-font-smoothing: antialiased;
    }
    .topbar {
      position: sticky;
      top: 0;
      z-index: 50;
      background: rgba(24, 17, 13, 0.92);
      backdrop-filter: blur(12px);
      color: #fff;
      padding: 0.9rem 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 1rem;
      border-bottom: 2px solid var(--accent);
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }
    .brand-icon {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      background: var(--accent);
      display: grid;
      place-items: center;
      font-size: 1.2rem;
      font-weight: 700;
    }
    .brand h1 {
      margin: 0;
      font-family: "Fraunces", serif;
      font-size: 1.35rem;
      letter-spacing: -0.02em;
    }
    .brand p {
      margin: 0;
      font-size: 0.8rem;
      color: #d6c5b8;
    }
    .topbar-meta {
      display: flex;
      gap: 0.6rem;
      align-items: center;
      font-size: 0.8rem;
      color: #e6d7cb;
    }
    .theme-btn {
      background: rgba(255,255,255,0.12);
      color: #fff;
      border: 1px solid rgba(255,255,255,0.2);
      padding: 0.4rem 0.8rem;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
    }
    .theme-btn:hover { background: rgba(255,255,255,0.22); }
    .filter-row {
      display: flex;
      gap: 0.4rem;
      flex-wrap: wrap;
    }
    .filter-pill {
      background: var(--bg);
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 0.3rem 0.75rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      cursor: pointer;
    }
    .filter-pill.active {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }
    .kpi {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1rem 1.15rem;
      box-shadow: var(--shadow-sm);
      transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-md);
    }
    .pill-dark {
      background: rgba(255,255,255,0.1);
      padding: 0.35rem 0.75rem;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.14);
    }
    .layout {
      max-width: 1360px;
      margin: 1.75rem auto;
      padding: 0 1.5rem 3rem;
      display: grid;
      grid-template-columns: 400px 1fr;
      gap: 1.5rem;
      align-items: start;
    }
    @media (max-width: 1024px) {
      .layout { grid-template-columns: 1fr; }
    }
    .sidebar {
      position: sticky;
      top: 1.25rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.25rem;
      box-shadow: var(--shadow-md);
    }
    @media (max-width: 1024px) {
      .sidebar { position: static; }
    }
    .section-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.75rem;
      gap: 0.5rem;
    }
    .section-head h2 {
      margin: 0;
      font-family: "Fraunces", serif;
      font-size: 1.15rem;
      font-weight: 700;
    }
    .count-tag {
      font-size: 0.75rem;
      font-weight: 600;
      color: var(--muted);
      background: var(--bg);
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      border: 1px solid var(--border);
    }
    textarea {
      width: 100%;
      min-height: 360px;
      padding: 0.85rem;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-alt);
      color: var(--ink);
      font-family: "JetBrains Mono", monospace;
      font-size: 0.8rem;
      line-height: 1.55;
      resize: vertical;
      transition: border-color 0.15s;
    }
    textarea:focus {
      outline: none;
      border-color: var(--accent);
      background: #fff;
    }
    .btn-row {
      margin-top: 0.85rem;
      display: flex;
      gap: 0.6rem;
    }
    button {
      font-family: inherit;
      font-size: 0.875rem;
      font-weight: 600;
      border: none;
      border-radius: 10px;
      padding: 0.65rem 1.1rem;
      cursor: pointer;
      transition: transform 0.1s, background 0.15s;
    }
    button:active { transform: scale(0.98); }
    .btn-primary {
      flex: 1;
      background: var(--accent);
      color: #fff;
    }
    .btn-primary:hover { background: var(--accent-hover); }
    .btn-ghost {
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--border);
    }
    .btn-ghost:hover { background: var(--accent-soft); }
    .main-col {
      display: grid;
      gap: 1.25rem;
    }
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 1rem;
    }
    @media (max-width: 768px) {
      .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    }
    .kpi {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1rem 1.15rem;
      box-shadow: var(--shadow-sm);
    }
    .kpi-label {
      font-size: 0.78rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
    }
    .kpi-val {
      margin-top: 0.25rem;
      font-family: "Fraunces", serif;
      font-size: 1.65rem;
      font-weight: 700;
      color: var(--ink);
    }
    .kpi-sub {
      margin-top: 0.15rem;
      font-size: 0.78rem;
      color: var(--muted);
    }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.25rem;
      box-shadow: var(--shadow-sm);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.875rem;
    }
    th {
      text-align: left;
      padding: 0.65rem 0.6rem;
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      border-bottom: 2px solid var(--border);
    }
    td {
      padding: 0.75rem 0.6rem;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }
    tr:last-child td { border-bottom: none; }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 0.3rem;
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 600;
      white-space: nowrap;
    }
    .badge-ok { background: var(--ok-bg); color: var(--ok); }
    .badge-warn { background: var(--warn-bg); color: var(--warn); }
    .badge-amber { background: var(--amber-bg); color: var(--amber); }
    .badge-neutral { background: var(--bg); color: var(--muted); border: 1px solid var(--border); }
    .baking-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 1rem;
    }
    .baking-day {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem;
    }
    .progress-track {
      height: 8px;
      background: var(--border);
      border-radius: 999px;
      overflow: hidden;
      margin: 0.5rem 0 0.75rem;
    }
    .progress-fill {
      height: 100%;
      border-radius: 999px;
      transition: width 0.3s ease;
    }
    .baking-list {
      margin: 0;
      padding-left: 1.1rem;
      font-size: 0.85rem;
    }
    .baking-list li { margin-bottom: 0.3rem; }
    .reply-card {
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem;
      margin-bottom: 0.75rem;
      background: var(--surface-alt);
    }
    .reply-card:last-child { margin-bottom: 0; }
    .reply-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
    }
    .reply-orig {
      font-size: 0.82rem;
      color: var(--muted);
      margin: 0.4rem 0;
      font-style: italic;
    }
    .reply-draft-box {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--accent);
      border-radius: 8px;
      padding: 0.65rem 0.85rem;
      font-size: 0.875rem;
      color: var(--ink);
    }
    .copy-btn {
      padding: 0.35rem 0.7rem;
      font-size: 0.75rem;
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--border);
      border-radius: 6px;
      white-space: nowrap;
    }
    .copy-btn:hover { background: var(--accent-soft); }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <div class="brand-icon">M</div>
      <div>
        <h1>Solopreneur OS</h1>
        <p>Meera's Home Bakery • Bengaluru</p>
      </div>
    </div>
    <div class="topbar-meta">
      <span class="pill-dark">Max 4.0 kg cake / day</span>
      <span class="pill-dark">24h notice rule</span>
      <span class="pill-dark">Free delivery &ge; Rs 1,500</span>
      <button class="theme-btn" id="theme-toggle" onclick="toggleTheme()">🌙 Dark</button>
    </div>
  </header>

  <div class="layout">
    <aside class="sidebar">
      <div class="section-head">
        <h2>WhatsApp Inbox</h2>
        <span class="count-tag" id="msg-count">0 messages</span>
      </div>
      <textarea id="messages" spellcheck="false">__DEFAULT_MESSAGES__</textarea>
      <div class="btn-row">
        <button class="btn-primary" id="gen-btn" onclick="generatePlan()">Generate Plan</button>
        <button class="btn-ghost" onclick="resetSample()">Reset</button>
      </div>
    </aside>

    <main class="main-col">
      <section class="kpi-grid" id="stats"></section>

      <section class="card">
        <div class="section-head">
          <h2>1. Order Table</h2>
          <div class="filter-row" id="order-filters">
            <button class="filter-pill active" onclick="setFilter('All', this)">All</button>
            <button class="filter-pill" onclick="setFilter('Confirmed', this)">Confirmed</button>
            <button class="filter-pill" onclick="setFilter('Needs Clarification', this)">Action Needed</button>
            <button class="filter-pill" onclick="setFilter('Cancelled', this)">Cancelled</button>
          </div>
        </div>
        <div style="overflow-x:auto;">
          <table>
            <thead>
              <tr><th>Customer</th><th>Items</th><th>Date</th><th>Fulfillment</th><th>Status</th></tr>
            </thead>
            <tbody id="orders-body"></tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <div class="section-head">
          <h2>2. Bills &amp; Dues</h2>
          <span class="count-tag">10% off repeat customers</span>
        </div>
        <div style="overflow-x:auto;">
          <table>
            <thead>
              <tr><th>Customer</th><th>Items</th><th>Discount</th><th>Delivery</th><th>Total</th><th>Paid</th><th>Due</th></tr>
            </thead>
            <tbody id="bills-body"></tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <div class="section-head">
          <h2>3. Baking Plan</h2>
          <span class="count-tag">Daily 4.0 kg limit</span>
        </div>
        <div class="baking-grid" id="baking-body"></div>
      </section>

      <section class="card">
        <div class="section-head">
          <h2>4. Replies Needed</h2>
          <span class="count-tag" id="reply-count">0 drafts</span>
        </div>
        <div id="replies-body"></div>
      </section>
    </main>
  </div>

  <script>
    const SAMPLE = document.getElementById("messages").value;
    let lastData = null;
    let activeFilter = "All";

    function applyTheme(theme) {
      document.documentElement.setAttribute("data-theme", theme);
      localStorage.setItem("solopreneur-theme", theme);
      const btn = document.getElementById("theme-toggle");
      if (btn) btn.textContent = theme === "dark" ? "☀️ Light" : "🌙 Dark";
    }

    function toggleTheme() {
      const curr = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(curr === "dark" ? "light" : "dark");
    }

    applyTheme(localStorage.getItem("solopreneur-theme") || "light");

    function setFilter(filter, btn) {
      activeFilter = filter;
      document.querySelectorAll(".filter-pill").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      if (lastData) renderOrders(lastData.orders);
    }

    function resetSample() {
      document.getElementById("messages").value = SAMPLE;
      generatePlan();
    }

    function statusBadge(status) {
      if (status === "Confirmed") return `<span class="badge badge-ok">Confirmed</span>`;
      if (status === "Needs Clarification") return `<span class="badge badge-amber">${status}</span>`;
      return `<span class="badge badge-warn">${status}</span>`;
    }

    function copyReply(btn, text) {
      navigator.clipboard.writeText(text);
      const old = btn.textContent;
      btn.textContent = "Copied!";
      setTimeout(() => { btn.textContent = old; }, 1200);
    }

    async function generatePlan() {
      const btn = document.getElementById("gen-btn");
      btn.textContent = "Generating...";
      const text = document.getElementById("messages").value;
      const lines = text.split("\\n").filter(l => l.trim().length > 0).length;
      document.getElementById("msg-count").textContent = `${lines} messages`;

      const res = await fetch("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: text })
      });
      const data = await res.json();
      render(data);
      btn.textContent = "Generate Plan";
    }

    function renderOrders(orders) {
      const filtered = activeFilter === "All"
        ? orders
        : orders.filter(o => o.status === activeFilter);
      document.getElementById("orders-body").innerHTML = filtered.map(o => `
        <tr>
          <td><strong>${o.customer}</strong></td>
          <td>${o.items.length ? o.items.join("<br>") : "<span style='color:var(--muted)'>Pending details</span>"}</td>
          <td>${o.delivery_date}</td>
          <td><span class="badge badge-neutral">${o.fulfillment}</span></td>
          <td>${statusBadge(o.status)}</td>
        </tr>
      `).join("");
    }

    function render(data) {
      lastData = data;
      document.getElementById("reply-count").textContent = `${data.replies.length} drafts`;

      document.getElementById("stats").innerHTML = `
        <div class="kpi">
          <div class="kpi-label">Total Revenue</div>
          <div class="kpi-val">Rs ${data.total_revenue.toLocaleString()}</div>
          <div class="kpi-sub">Confirmed orders</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Advance Paid</div>
          <div class="kpi-val">Rs ${data.total_paid.toLocaleString()}</div>
          <div class="kpi-sub">Received on GPay/UPI</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Amount Due</div>
          <div class="kpi-val">Rs ${data.total_due.toLocaleString()}</div>
          <div class="kpi-sub">To collect on delivery/pickup</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Replies Needed</div>
          <div class="kpi-val">${data.replies.length}</div>
          <div class="kpi-sub">Drafts ready to send</div>
        </div>
      `;

      renderOrders(data.orders);

      document.getElementById("bills-body").innerHTML = data.bills.map(b => `
        <tr>
          <td><strong>${b.customer}</strong></td>
          <td>Rs ${b.items_subtotal.toLocaleString()}</td>
          <td>${b.discount > 0 ? `<span class="badge badge-ok">-Rs ${b.discount.toLocaleString()}</span>` : "Rs 0"}</td>
          <td>${b.delivery_fee === 0 ? `<span class="badge badge-ok">Free</span>` : `Rs ${b.delivery_fee}`}</td>
          <td><strong>Rs ${b.total.toLocaleString()}</strong></td>
          <td>Rs ${b.paid.toLocaleString()}</td>
          <td><strong>Rs ${b.due.toLocaleString()}</strong></td>
        </tr>
      `).join("");

      document.getElementById("baking-body").innerHTML = data.baking_plan.map(d => {
        const pct = Math.min(100, Math.round((d.total_cake_kg / d.limit_kg) * 100));
        const fillCol = d.within_limit ? "var(--ok)" : "var(--warn)";
        return `
          <div class="baking-day">
            <div class="section-head" style="margin-bottom:0.25rem;">
              <strong>${d.date_label}</strong>
              <span class="badge ${d.within_limit ? 'badge-ok' : 'badge-warn'}">
                ${d.total_cake_kg} / ${d.limit_kg} kg
              </span>
            </div>
            <div class="progress-track">
              <div class="progress-fill" style="width:${pct}%;background:${fillCol};"></div>
            </div>
            <ul class="baking-list">
              ${d.orders.map(o => `<li><strong>${o.customer}</strong>: ${o.items.join(", ")}</li>`).join("")}
            </ul>
          </div>
        `;
      }).join("");

      document.getElementById("replies-body").innerHTML = data.replies.map((r, idx) => `
        <div class="reply-card">
          <div class="reply-top">
            <div><strong>${r.customer}</strong> <span style="color:var(--muted);font-size:0.8rem;">at ${r.time}</span></div>
            <span class="badge badge-amber">${r.reason}</span>
          </div>
          <div class="reply-orig">"${r.original_message}"</div>
          <div class="reply-draft-box">
            <span>${r.draft_reply}</span>
            <button class="copy-btn" data-idx="${idx}" onclick="copyReply(this, this.previousElementSibling.textContent)">Copy</button>
          </div>
        </div>
      `).join("");
    }

    generatePlan();
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/" or self.path == "/index.html":
            body = HTML_PAGE.replace("__DEFAULT_MESSAGES__", DEFAULT_MESSAGES.replace("</textarea>", "&lt;/textarea&gt;")).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path == "/api/plan":
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            plan = process_messages(payload.get("messages", ""))
            resp = {
                "total_revenue": plan.total_revenue,
                "total_paid": plan.total_paid,
                "total_due": plan.total_due,
                "orders": [
                    {
                        "customer": o.customer,
                        "items": [i.label() for i in o.items],
                        "delivery_date": o.delivery_date,
                        "fulfillment": o.fulfillment,
                        "status": o.status,
                    }
                    for o in plan.orders
                ],
                "bills": [
                    {
                        "customer": b.customer,
                        "items_subtotal": b.items_subtotal,
                        "discount": b.discount,
                        "delivery_fee": b.delivery_fee,
                        "total": b.total,
                        "paid": b.paid,
                        "due": b.due,
                    }
                    for b in plan.bills
                ],
                "baking_plan": [
                    {
                        "date_label": d.date_label,
                        "total_cake_kg": d.total_cake_kg,
                        "limit_kg": d.limit_kg,
                        "within_limit": d.within_limit,
                        "orders": [
                            {"customer": o.customer, "items": [i.label() for i in o.items]}
                            for o in d.orders
                        ],
                    }
                    for d in plan.baking_plan
                ],
                "replies": [
                    {
                        "customer": r.customer,
                        "time": r.time,
                        "reason": r.reason,
                        "original_message": r.original_message,
                        "draft_reply": r.draft_reply,
                    }
                    for r in plan.replies
                ],
            }
            body = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"Solopreneur OS running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
