"""Core parser, pricing, and business-rules engine for Meera's Home Bakery."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple


REPEAT_CUSTOMERS = {"anjali", "farhan", "kavya"}

PRICES = {
    "chocolate_truffle_per_kg": 800,
    "red_velvet_per_kg": 950,
    "eggless_surcharge_per_kg": 100,
    "brownie": 60,
    "cupcake_single": 50,
    "cupcake_box_6": 270,
    "cookie_jar": 350,
    "delivery_fee": 80,
    "free_delivery_threshold": 1500,
    "repeat_discount_rate": 0.10,
    "max_cake_kg_per_day": 4.0,
}


@dataclass
class OrderItem:
    name: str
    category: str  # "cake", "brownie", "cupcake", "cookie_jar"
    quantity: float  # kg for cake, count for others
    eggless: bool = False
    unit_price: float = 0.0
    total_price: float = 0.0

    def label(self) -> str:
        if self.category == "cake":
            qty_str = f"{self.quantity:g} kg"
            egg_str = " (Eggless)" if self.eggless else ""
            return f"{qty_str} {self.name}{egg_str}"
        qty_int = int(self.quantity)
        unit = self.name if qty_int == 1 else f"{self.name}s"
        return f"{qty_int} {unit}"


@dataclass
class Order:
    customer: str
    items: List[OrderItem] = field(default_factory=list)
    delivery_date: str = "TBD"
    fulfillment: str = "TBD"  # "Pickup" or "Delivery (<location>)"
    is_delivery: bool = False
    status: str = "Confirmed"  # Confirmed, Cancelled, Rejected (Same-day), Needs Clarification
    paid_amount: float = 0.0
    paid_full: bool = False
    notes: str = ""
    raw_messages: List[str] = field(default_factory=list)

    @property
    def cake_kg(self) -> float:
        return sum(i.quantity for i in self.items if i.category == "cake")


@dataclass
class Bill:
    customer: str
    items_subtotal: float
    discount: float
    items_after_discount: float
    delivery_fee: float
    total: float
    paid: float
    due: float
    status: str


@dataclass
class BakingDay:
    date_label: str
    orders: List[Order]
    total_cake_kg: float
    limit_kg: float = PRICES["max_cake_kg_per_day"]

    @property
    def within_limit(self) -> bool:
        return self.total_cake_kg <= self.limit_kg


@dataclass
class ReplyItem:
    customer: str
    time: str
    reason: str
    original_message: str
    draft_reply: str


@dataclass
class PlanResult:
    orders: List[Order]
    bills: List[Bill]
    baking_plan: List[BakingDay]
    replies: List[ReplyItem]
    total_revenue: float
    total_paid: float
    total_due: float


def _parse_line(line: str) -> Optional[Tuple[str, str, str]]:
    """Parse '1. 09:02 Anjali: message' -> (time, customer, text)."""
    line = line.strip()
    if not line:
        return None
    # Strip optional leading numbering like "1. " or "12) "
    line = re.sub(r"^\d+[\.\)]\s*", "", line)
    m = re.match(r"^(?:(\d{1,2}:\d{2})\s+)?([A-Za-z][A-Za-z\s]{0,30}?):\s*(.+)$", line)
    if not m:
        return None
    time_str = m.group(1) or "--:--"
    customer = m.group(2).strip()
    text = m.group(3).strip()
    return time_str, customer, text


def _word_to_kg(text: str) -> Optional[float]:
    """Extract cake weight in kg (supports 'half', 'one and a half', '1.5', '2', etc.)."""
    t = text.lower()
    if "one and a half" in t or "1 and a half" in t:
        return 1.5
    if "two and a half" in t or "2 and a half" in t:
        return 2.5
    if "half kg" in t or "half a kg" in t:
        return 0.5
    m = re.search(r"(\d+(?:\.\d+)?)\s*kg", t)
    if m:
        return float(m.group(1))
    return None


def _extract_date(text: str, base_date: date) -> Tuple[str, bool]:
    """Return (formatted_date_label, is_same_day)."""
    t = text.lower()
    if "today" in t:
        return base_date.strftime("%a %d %b"), True
    if "tomorrow" in t or "tmrw" in t or "tmw" in t:
        d = base_date + timedelta(days=1)
        return d.strftime("%a %d %b"), False

    weekdays = {
        "mon": 0, "monday": 0,
        "tue": 1, "tuesday": 1,
        "wed": 2, "wednesday": 2,
        "thu": 3, "thursday": 3,
        "fri": 4, "friday": 4,
        "sat": 5, "saturday": 5,
        "sun": 6, "sunday": 6,
    }
    for word, target_wd in weekdays.items():
        if re.search(rf"\b{word}\b", t):
            days_ahead = (target_wd - base_date.weekday()) % 7
            if days_ahead == 0:
                return base_date.strftime("%a %d %b"), True
            d = base_date + timedelta(days=days_ahead)
            return d.strftime("%a %d %b"), False
    return "TBD", False


def _extract_fulfillment(text: str) -> Tuple[str, bool]:
    """Return (fulfillment_label, is_delivery)."""
    t = text.lower()
    if "pickup" in t or "pick up" in t:
        return "Pickup", False
    if "deliver" in t or "delivery" in t:
        # Try to extract location after "to <location>"
        m = re.search(
            r"\bto\s+([A-Za-z0-9\s]+?)(?:\s+on\s+(?:mon|tue|wed|thu|fri|sat|sun|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|[.,!]|$)",
            text,
            re.IGNORECASE,
        )
        if m:
            loc = m.group(1).strip()
            return f"Delivery ({loc})", True
        return "Delivery", True
    return "TBD", False


def _price_cupcakes(count: int) -> float:
    boxes = count // 6
    singles = count % 6
    return boxes * PRICES["cupcake_box_6"] + singles * PRICES["cupcake_single"]


def _extract_items(text: str) -> List[OrderItem]:
    """Extract bakery items and compute their base prices."""
    items: List[OrderItem] = []
    t = text.lower()
    eggless = "eggless" in t

    # Cakes: Chocolate truffle or Red velvet
    if "truffle" in t or "chocolate cake" in t or "choco" in t:
        kg = _word_to_kg(t) or 1.0
        rate = PRICES["chocolate_truffle_per_kg"] + (PRICES["eggless_surcharge_per_kg"] if eggless else 0)
        items.append(
            OrderItem(
                name="Chocolate Truffle Cake",
                category="cake",
                quantity=kg,
                eggless=eggless,
                unit_price=rate,
                total_price=round(kg * rate, 2),
            )
        )
    elif "red velvet" in t:
        kg = _word_to_kg(t) or 1.0
        rate = PRICES["red_velvet_per_kg"] + (PRICES["eggless_surcharge_per_kg"] if eggless else 0)
        items.append(
            OrderItem(
                name="Red Velvet Cake",
                category="cake",
                quantity=kg,
                eggless=eggless,
                unit_price=rate,
                total_price=round(kg * rate, 2),
            )
        )

    # Brownies
    m_brownie = re.search(r"(\d+)\s*brownie", t)
    if m_brownie:
        qty = int(m_brownie.group(1))
        items.append(
            OrderItem(
                name="Brownie",
                category="brownie",
                quantity=qty,
                unit_price=PRICES["brownie"],
                total_price=qty * PRICES["brownie"],
            )
        )

    # Cupcakes (supports "12 cupcakes" or "cupcakes 12")
    m_cupcake = re.search(r"(\d+)\s*cupcake|cupcakes?\s*(\d+)", t)
    if m_cupcake:
        qty = int(m_cupcake.group(1) or m_cupcake.group(2))
        items.append(
            OrderItem(
                name="Cupcake",
                category="cupcake",
                quantity=qty,
                unit_price=PRICES["cupcake_single"],
                total_price=_price_cupcakes(qty),
            )
        )

    # Cookie jars
    m_cookie = re.search(r"(\d+)\s*cookie\s*jar", t)
    if m_cookie:
        qty = int(m_cookie.group(1))
        items.append(
            OrderItem(
                name="Cookie Jar",
                category="cookie_jar",
                quantity=qty,
                unit_price=PRICES["cookie_jar"],
                total_price=qty * PRICES["cookie_jar"],
            )
        )

    return items


def process_messages(raw_text: str, base_date: Optional[date] = None) -> PlanResult:
    """Process WhatsApp messages and return orders, bills, baking plan, and draft replies."""
    if base_date is None:
        base_date = date(2026, 12, 16)  # Wednesday, 16 Dec

    orders_by_customer: Dict[str, Order] = {}
    replies: List[ReplyItem] = []
    seen_messages = set()

    for raw_line in raw_text.splitlines():
        parsed = _parse_line(raw_line)
        if not parsed:
            continue
        time_str, customer, text = parsed
        cust_key = customer.lower()
        dedup_key = (cust_key, re.sub(r"\s+", " ", text.lower()).strip())
        if dedup_key in seen_messages:
            continue
        seen_messages.add(dedup_key)

        t_lower = text.lower()

        # 1. Cancellation
        if "cancel" in t_lower:
            if cust_key in orders_by_customer:
                orders_by_customer[cust_key].status = "Cancelled"
                orders_by_customer[cust_key].raw_messages.append(raw_line.strip())
            else:
                orders_by_customer[cust_key] = Order(
                    customer=customer,
                    status="Cancelled",
                    raw_messages=[raw_line.strip()],
                )
            replies.append(
                ReplyItem(
                    customer=customer,
                    time=time_str,
                    reason="Order cancellation",
                    original_message=text,
                    draft_reply=f"Hi {customer}, no problem at all! I've cancelled your order. Hope to bake for you again soon.",
                )
            )
            continue

        # 2. Payment update
        if "paid full" in t_lower or "full amount" in t_lower:
            if cust_key in orders_by_customer:
                orders_by_customer[cust_key].paid_full = True
                orders_by_customer[cust_key].raw_messages.append(raw_line.strip())
            continue

        m_paid = re.search(r"paid\s*(?:rs\.?\s*)?(\d+)", t_lower)
        if m_paid:
            amount = float(m_paid.group(1))
            if cust_key in orders_by_customer:
                orders_by_customer[cust_key].paid_amount += amount
                orders_by_customer[cust_key].raw_messages.append(raw_line.strip())
            continue

        # 3. Modification (e.g. "make the cupcakes 12 not 6" or "make it 2 kg instead?")
        if ("make " in t_lower or "change" in t_lower or "not " in t_lower or "instead" in t_lower) and cust_key in orders_by_customer:
            existing = orders_by_customer[cust_key]
            new_items = _extract_items(text)
            if new_items:
                for ni in new_items:
                    replaced = False
                    for idx, ei in enumerate(existing.items):
                        if ei.category == ni.category:
                            existing.items[idx] = ni
                            replaced = True
                            break
                    if not replaced:
                        existing.items.append(ni)
                existing.raw_messages.append(raw_line.strip())
                continue
            new_kg = _word_to_kg(text)
            if new_kg is not None:
                for ei in existing.items:
                    if ei.category == "cake":
                        ei.quantity = new_kg
                        ei.total_price = round(new_kg * ei.unit_price, 2)
                        existing.raw_messages.append(raw_line.strip())
                        break
                continue

        # 4. Inquiry / Ambiguous order
        if "gluten free" in t_lower or "same as last time" in t_lower or "?" in text and not _extract_items(text):
            if "same as last time" in t_lower:
                reason = "Ambiguous order ('same as last time')"
                draft = f"Hi {customer}! Just to confirm — would you like your usual order, and for which day and pickup/delivery?"
                orders_by_customer[cust_key] = Order(
                    customer=customer,
                    status="Needs Clarification",
                    raw_messages=[raw_line.strip()],
                )
            else:
                reason = "Customer inquiry"
                if "gluten free" in t_lower:
                    draft = f"Hi {customer}! Thanks for reaching out. Currently my menu is regular (non-gluten-free), but let me know if you'd like to try anything from the standard menu!"
                else:
                    draft = f"Hi {customer}! Thanks for reaching out. Currently I only offer items from my standard menu, but let me know if you'd like to order any of those!"
            replies.append(
                ReplyItem(
                    customer=customer,
                    time=time_str,
                    reason=reason,
                    original_message=text,
                    draft_reply=draft,
                )
            )
            continue

        # 5. Standard order
        items = _extract_items(text)
        date_label, is_same_day = _extract_date(text, base_date)
        fulfillment, is_delivery = _extract_fulfillment(text)

        if is_same_day:
            orders_by_customer[cust_key] = Order(
                customer=customer,
                items=items,
                delivery_date=date_label,
                fulfillment=fulfillment,
                is_delivery=is_delivery,
                status="Rejected (Same-day)",
                raw_messages=[raw_line.strip()],
            )
            tomorrow_label = (base_date + timedelta(days=1)).strftime("%a %d %b")
            replies.append(
                ReplyItem(
                    customer=customer,
                    time=time_str,
                    reason="Same-day order (24h notice required)",
                    original_message=text,
                    draft_reply=f"Hi {customer}, I need at least 24 hours' notice for orders, so I can't do today. Would tomorrow ({tomorrow_label}) work for you?",
                )
            )
            continue

        if items:
            orders_by_customer[cust_key] = Order(
                customer=customer,
                items=items,
                delivery_date=date_label,
                fulfillment=fulfillment,
                is_delivery=is_delivery,
                status="Confirmed",
                raw_messages=[raw_line.strip()],
            )

    orders = list(orders_by_customer.values())

    # Compute Bills
    bills: List[Bill] = []
    total_revenue = 0.0
    total_paid = 0.0
    total_due = 0.0

    for order in orders:
        if order.status != "Confirmed":
            continue
        items_subtotal = sum(i.total_price for i in order.items)
        is_repeat = order.customer.lower() in REPEAT_CUSTOMERS
        discount = round(items_subtotal * PRICES["repeat_discount_rate"], 2) if is_repeat else 0.0
        items_after_discount = round(items_subtotal - discount, 2)
        delivery_fee = (
            PRICES["delivery_fee"]
            if (order.is_delivery and items_after_discount < PRICES["free_delivery_threshold"])
            else 0.0
        )
        total = round(items_after_discount + delivery_fee, 2)
        paid = total if order.paid_full else order.paid_amount
        due = round(total - paid, 2)

        bills.append(
            Bill(
                customer=order.customer,
                items_subtotal=items_subtotal,
                discount=discount,
                items_after_discount=items_after_discount,
                delivery_fee=delivery_fee,
                total=total,
                paid=paid,
                due=due,
                status=order.status,
            )
        )
        total_revenue += total
        total_paid += paid
        total_due += due

    # Compute Baking Plan grouped by date
    days_map: Dict[str, List[Order]] = {}
    for order in orders:
        if order.status == "Confirmed":
            days_map.setdefault(order.delivery_date, []).append(order)

    baking_plan: List[BakingDay] = []
    for d_label, d_orders in days_map.items():
        cake_kg = sum(o.cake_kg for o in d_orders)
        baking_plan.append(BakingDay(date_label=d_label, orders=d_orders, total_cake_kg=cake_kg))

    return PlanResult(
        orders=orders,
        bills=bills,
        baking_plan=baking_plan,
        replies=replies,
        total_revenue=round(total_revenue, 2),
        total_paid=round(total_paid, 2),
        total_due=round(total_due, 2),
    )


def format_plan_text(plan: PlanResult) -> str:
    """Format PlanResult as a clean, readable CLI report."""
    lines: List[str] = []
    lines.append("=" * 64)
    lines.append("1. ORDER TABLE")
    lines.append("=" * 64)
    for o in plan.orders:
        items_str = ", ".join(i.label() for i in o.items) if o.items else "-"
        lines.append(f"- {o.customer} | {items_str} | {o.delivery_date} | {o.fulfillment} | [{o.status}]")

    lines.append("\n" + "=" * 64)
    lines.append("2. BILLS & DUES")
    lines.append("=" * 64)
    for b in plan.bills:
        lines.append(
            f"- {b.customer}: Items Rs {b.items_subtotal:,.0f} | Disc -Rs {b.discount:,.0f} | "
            f"Deliv Rs {b.delivery_fee:,.0f} | Total Rs {b.total:,.0f} | Paid Rs {b.paid:,.0f} | Due Rs {b.due:,.0f}"
        )
    lines.append(f"\nTOTAL REVENUE: Rs {plan.total_revenue:,.0f} | PAID: Rs {plan.total_paid:,.0f} | DUE: Rs {plan.total_due:,.0f}")

    lines.append("\n" + "=" * 64)
    lines.append("3. BAKING PLAN (Max 4.0 kg cake/day)")
    lines.append("=" * 64)
    for day in plan.baking_plan:
        status = "OK" if day.within_limit else "OVER LIMIT!"
        lines.append(f"\n{day.date_label} — Cake: {day.total_cake_kg:g} / {day.limit_kg:g} kg [{status}]")
        for o in day.orders:
            lines.append(f"  * {o.customer}: {', '.join(i.label() for i in o.items)}")

    lines.append("\n" + "=" * 64)
    lines.append("4. REPLIES NEEDED")
    lines.append("=" * 64)
    for r in plan.replies:
        lines.append(f"- {r.customer} ({r.time}) [{r.reason}]")
        lines.append(f"  Draft: \"{r.draft_reply}\"")

    return "\n".join(lines)

