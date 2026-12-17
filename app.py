"""Lightweight web app for Solopreneur OS (Meera's Home Bakery)."""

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
  <style>
    :root {
      --bg: #faf6f0;
      --card: #ffffff;
      --ink: #2c1e16;
      --muted: #6f5b4e;
      --accent: #b85c38;
      --accent-soft: #f5e6dc;
      --border: #e6dad0;
      --ok: #2e6f40;
      --warn: #b23b3b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
    }
    header {
      background: var(--ink);
      color: #fff;
      padding: 1.25rem 1.5rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.75rem;
    }
    header h1 { margin: 0; font-size: 1.25rem; }
    header span { font-size: 0.875rem; color: #e2cfc3; }
    main {
      max-width: 1120px;
      margin: 1.5rem auto;
      padding: 0 1rem;
      display: grid;
      gap: 1.25rem;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.25rem;
    }
    h2 { margin: 0 0 0.75rem; font-size: 1.1rem; }
    textarea {
      width: 100%;
      min-height: 210px;
      padding: 0.75rem;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 0.875rem;
      resize: vertical;
    }
    .actions {
      margin-top: 0.75rem;
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
    }
    button {
      background: var(--accent);
      color: #fff;
      border: none;
      padding: 0.6rem 1.1rem;
      border-radius: 8px;
      font-weight: 600;
      cursor: pointer;
    }
    button.secondary {
      background: var(--accent-soft);
      color: var(--ink);
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 0.75rem;
    }
    .stat {
      background: var(--bg);
      padding: 0.9rem;
      border-radius: 8px;
      border: 1px solid var(--border);
    }
    .stat .label { font-size: 0.8rem; color: var(--muted); }
    .stat .val { font-size: 1.35rem; font-weight: 700; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
    }
    th, td {
      text-align: left;
      padding: 0.6rem 0.5rem;
      border-bottom: 1px solid var(--border);
    }
    th { color: var(--muted); font-weight: 600; }
    .badge {
      display: inline-block;
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      background: var(--accent-soft);
    }
    .badge.ok { background: #dff2e4; color: var(--ok); }
    .badge.warn { background: #fbe4e4; color: var(--warn); }
    .reply-item {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.85rem;
      margin-bottom: 0.75rem;
      background: var(--bg);
    }
    .reply-draft {
      margin-top: 0.4rem;
      padding: 0.5rem 0.75rem;
      background: #fff;
      border-left: 3px solid var(--accent);
      font-size: 0.9rem;
    }
  </style>
</head>
<body>
  <header>
    <h1>Solopreneur OS — Meera's Home Bakery</h1>
    <span>Bengaluru • Evening WhatsApp Planner</span>
  </header>
  <main>
    <section class="card">
      <h2>WhatsApp Messages</h2>
      <textarea id="messages">__DEFAULT_MESSAGES__</textarea>
      <div class="actions">
        <button onclick="generatePlan()">Generate Plan</button>
        <button class="secondary" onclick="resetSample()">Reset Sample</button>
      </div>
    </section>

    <section class="stats" id="stats"></section>

    <section class="card">
      <h2>1. Order Table</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead><tr><th>Customer</th><th>Items</th><th>Date</th><th>Pickup / Delivery</th><th>Status</th></tr></thead>
          <tbody id="orders-body"></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2>2. Bills &amp; Dues</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead><tr><th>Customer</th><th>Items</th><th>Discount</th><th>Delivery</th><th>Total</th><th>Paid</th><th>Due</th></tr></thead>
          <tbody id="bills-body"></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2>3. Baking Plan (Max 4 kg cake/day)</h2>
      <div id="baking-body"></div>
    </section>

    <section class="card">
      <h2>4. Replies Needed</h2>
      <div id="replies-body"></div>
    </section>
  </main>

  <script>
    const SAMPLE = document.getElementById("messages").value;
    function resetSample() {
      document.getElementById("messages").value = SAMPLE;
      generatePlan();
    }
    async function generatePlan() {
      const text = document.getElementById("messages").value;
      const res = await fetch("/api/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: text })
      });
      const data = await res.json();
      render(data);
    }
    function render(data) {
      document.getElementById("stats").innerHTML = `
        <div class="stat"><div class="label">Total Revenue</div><div class="val">Rs ${data.total_revenue.toLocaleString()}</div></div>
        <div class="stat"><div class="label">Advance Paid</div><div class="val">Rs ${data.total_paid.toLocaleString()}</div></div>
        <div class="stat"><div class="label">Amount Due</div><div class="val">Rs ${data.total_due.toLocaleString()}</div></div>
        <div class="stat"><div class="label">Replies Needed</div><div class="val">${data.replies.length}</div></div>
      `;
      document.getElementById("orders-body").innerHTML = data.orders.map(o => `
        <tr>
          <td><strong>${o.customer}</strong></td>
          <td>${o.items.length ? o.items.join(", ") : "-"}</td>
          <td>${o.delivery_date}</td>
          <td>${o.fulfillment}</td>
          <td><span class="badge ${o.status === 'Confirmed' ? 'ok' : 'warn'}">${o.status}</span></td>
        </tr>
      `).join("");
      document.getElementById("bills-body").innerHTML = data.bills.map(b => `
        <tr>
          <td><strong>${b.customer}</strong></td>
          <td>Rs ${b.items_subtotal}</td>
          <td>-Rs ${b.discount}</td>
          <td>Rs ${b.delivery_fee}</td>
          <td><strong>Rs ${b.total}</strong></td>
          <td>Rs ${b.paid}</td>
          <td><strong>Rs ${b.due}</strong></td>
        </tr>
      `).join("");
      document.getElementById("baking-body").innerHTML = data.baking_plan.map(d => `
        <div style="margin-bottom:0.75rem;">
          <strong>${d.date_label}</strong> —
          <span class="badge ${d.within_limit ? 'ok' : 'warn'}">${d.total_cake_kg} / ${d.limit_kg} kg cake (${d.within_limit ? 'OK' : 'OVER LIMIT'})</span>
          <ul>${d.orders.map(o => `<li><strong>${o.customer}</strong>: ${o.items.join(", ")}</li>`).join("")}</ul>
        </div>
      `).join("");
      document.getElementById("replies-body").innerHTML = data.replies.map(r => `
        <div class="reply-item">
          <div><strong>${r.customer}</strong> (${r.time}) — <span class="badge">${r.reason}</span></div>
          <div style="font-size:0.85rem;color:var(--muted);margin-top:0.25rem;">"${r.original_message}"</div>
          <div class="reply-draft">${r.draft_reply}</div>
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
