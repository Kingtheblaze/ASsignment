# Solopreneur OS — Meera's Home Bakery Planner

A lightweight, re-runnable tool that turns Meera's daily WhatsApp messages into:
1. **Order Table** (customer, items, date, pickup/delivery, status)
2. **Bills & Dues** (itemized bill, 10% repeat-customer discount, delivery fee logic, advance paid, balance due, total revenue)
3. **Baking Plan** (daily breakdown checked against the 4 kg/day cake limit)
4. **Draft Replies** (messages needing Meera's response with ready-to-send drafts)

## Features
- **Re-runnable**: Paste or append new WhatsApp messages at any time and re-run via CLI or Web UI.
- **Smart Message Handling**:
  - Detects cancellations (`cancel my order`)
  - Detects order modifications (`sorry make the cupcakes 12 not 6`)
  - Deduplicates repeated messages
  - Tracks advance payments (`Paid 1000 advance on GPay`)
  - Flags same-day orders (24-hour notice rule) and ambiguous/inquiry messages
- **Exact Pricing & Rules Engine**:
  - Chocolate truffle: Rs 800/kg | Red velvet: Rs 950/kg | Eggless: +Rs 100/kg
  - Brownie: Rs 60 each | Cookie jar: Rs 350 each
  - Cupcake: Rs 50 each or box of 6 for Rs 270 (auto-optimizes boxes + singles)
  - 10% discount on items for repeat customers (`Anjali`, `Farhan`, `Kavya`)
  - Delivery: Rs 80 (free if items total after discount >= Rs 1,500; pickup is free)
  - 4 kg/day cake baking limit check

## Quick Start

### 1. Run the Web App (Recommended)
```bash
python app.py
```
Open `http://127.0.0.1:8000` in your browser. Paste or edit WhatsApp messages and click **Generate Plan**.

### 2. Run via CLI
```bash
python cli.py
```
Or pass a custom messages file:
```bash
python cli.py --input data/sample_messages.txt
```

### 3. Run Tests
```bash
python -m unittest discover -s tests -v
```

## Environment Variables
Copy `.env.example` to `.env` if you want to customize the server port:
```bash
cp .env.example .env
```
