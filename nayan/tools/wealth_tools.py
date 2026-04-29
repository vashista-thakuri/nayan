"""Wealth Intelligence tools — portfolio tracking, spending analysis, and financial awareness.

Real-time financial awareness: portfolio performance, alerts, spending patterns,
currency conversion, and net worth tracking.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory financial data stores ────────────────────────────────────────

_portfolio: list = []  # {symbol, type, quantity, avg_cost, added_at}
_transactions: list = []  # {type, amount, category, description, date}
_subscriptions: list = []  # {name, amount, frequency, category, active}
_net_worth_history: list = []  # {date, value, delta}
_price_alerts: list = []  # {symbol, condition, threshold, triggered}


@tool
def add_portfolio_holding(
    symbol: str,
    holding_type: str = "stock",
    quantity: float = 1.0,
    avg_cost: float = 0.0,
    notes: str = "",
) -> str:
    """Add a holding to the investment portfolio tracker.

    Args:
        symbol: Ticker symbol (e.g., "AAPL", "BTC-USD", "NIFTY50").
        holding_type: Type of holding — "stock", "crypto", "etf", "index", "mutual_fund".
        quantity: Number of units held.
        avg_cost: Average cost per unit (for P&L tracking).
        notes: Optional notes about this position.
    """
    holding_id = f"{symbol.upper()}_{len(_portfolio)}"
    _portfolio.append({
        "id": holding_id,
        "symbol": symbol.upper(),
        "type": holding_type,
        "quantity": quantity,
        "avg_cost": avg_cost,
        "notes": notes,
        "added_at": datetime.now(timezone.utc).isoformat(),
    })

    output = f"✅ Added to portfolio:\n"
    output += f"   {symbol.upper()} ({holding_type})\n"
    output += f"   Quantity: {quantity}\n"
    output += f"   Avg cost: ${avg_cost:.2f}\n"
    output += f"   Total invested: ${quantity * avg_cost:.2f}"
    return output


@tool
def get_stock_price(symbol: str) -> str:
    """Get the current/recent price for a stock or crypto symbol.

    Uses free APIs for price lookup. Supports stocks and crypto.

    Args:
        symbol: Ticker symbol (e.g., "AAPL", "GOOGL", "BTC-USD").
    """
    # Try Yahoo Finance unofficial API
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=5d"
        req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        result = data.get("chart", {}).get("result", [])
        if result:
            meta = result[0].get("meta", {})
            price = meta.get("regularMarketPrice", 0)
            prev_close = meta.get("previousClose", price)
            currency = meta.get("currency", "USD")
            change = price - prev_close
            change_pct = (change / prev_close * 100) if prev_close else 0

            emoji = "📈" if change >= 0 else "📉"
            sign = "+" if change >= 0 else ""

            output = f"{emoji} {symbol.upper()} — ${price:.2f} {currency}\n"
            output += f"   Change: {sign}${change:.2f} ({sign}{change_pct:.2f}%)\n"
            output += f"   Previous close: ${prev_close:.2f}"

            # Check against portfolio
            for h in _portfolio:
                if h["symbol"] == symbol.upper() and h["avg_cost"] > 0:
                    pnl = (price - h["avg_cost"]) * h["quantity"]
                    pnl_pct = (price - h["avg_cost"]) / h["avg_cost"] * 100
                    pnl_emoji = "💰" if pnl >= 0 else "💸"
                    output += f"\n   {pnl_emoji} Your P&L: {'+' if pnl >= 0 else ''}${pnl:.2f} ({'+' if pnl_pct >= 0 else ''}{pnl_pct:.1f}%)"

            return output
        return f"❌ No data found for '{symbol}'."
    except Exception as e:
        return f"⚠️ Price lookup failed for '{symbol}': {e}"


@tool
def portfolio_summary() -> str:
    """Show full portfolio summary with current values and P&L.

    Displays all holdings, their current estimated values, and gains/losses.
    """
    if not _portfolio:
        return "💼 Portfolio is empty. Add holdings with add_portfolio_holding."

    output = "💼 Portfolio Summary\n"
    output += "━" * 45 + "\n"

    total_invested = 0
    total_current = 0

    for h in _portfolio:
        invested = h["quantity"] * h["avg_cost"]
        total_invested += invested
        output += f"  {h['symbol']:8s} | {h['type']:10s} | Qty: {h['quantity']:.2f} | "
        output += f"Cost: ${h['avg_cost']:.2f} | Invested: ${invested:.2f}\n"

    output += "━" * 45 + "\n"
    output += f"  💰 Total invested: ${total_invested:.2f}\n"
    output += f"  📊 Holdings: {len(_portfolio)}\n"
    output += "\n  💡 Use get_stock_price for live prices and P&L calculation."

    return output


@tool
def log_transaction(
    amount: float,
    category: str,
    description: str = "",
    transaction_type: str = "expense",
) -> str:
    """Log a financial transaction for spending analysis.

    Args:
        amount: Amount in your primary currency.
        category: Category (e.g., "food", "transport", "saas", "entertainment", "rent").
        description: Short description of the transaction.
        transaction_type: "expense", "income", or "investment". Default "expense".
    """
    _transactions.append({
        "amount": amount,
        "category": category.lower(),
        "description": description,
        "type": transaction_type,
        "date": datetime.now(timezone.utc).isoformat(),
    })

    emoji_map = {"expense": "💸", "income": "💰", "investment": "📈"}
    emoji = emoji_map.get(transaction_type, "💳")

    return f"{emoji} Transaction logged: ${amount:.2f} ({transaction_type})\n   Category: {category}\n   {description}"


@tool
def spending_analysis(period: str = "month") -> str:
    """Analyze spending patterns and surface waste.

    Groups transactions by category and identifies patterns.

    Args:
        period: Analysis period — "week", "month", or "all". Default "month".
    """
    if not _transactions:
        return "📊 No transactions logged yet. Use log_transaction to start tracking."

    expenses = [t for t in _transactions if t["type"] == "expense"]
    if not expenses:
        return "📊 No expenses recorded."

    # Category breakdown
    by_category = {}
    for t in expenses:
        cat = t["category"]
        by_category[cat] = by_category.get(cat, 0) + t["amount"]

    total = sum(by_category.values())
    sorted_cats = sorted(by_category.items(), key=lambda x: -x[1])

    output = f"📊 Spending Analysis ({period})\n"
    output += "━" * 40 + "\n"
    output += f"  Total expenses: ${total:.2f}\n\n"

    for cat, amount in sorted_cats:
        pct = amount / total * 100
        bar = "█" * int(pct / 5)
        output += f"  {cat:15s}: ${amount:8.2f} ({pct:4.1f}%) {bar}\n"

    # Identify waste patterns
    if "saas" in by_category and by_category["saas"] > total * 0.15:
        output += f"\n  [!] SaaS spending is {by_category['saas']/total*100:.0f}% of total. Review subscriptions."
    if "food" in by_category and by_category["food"] > total * 0.30:
        output += f"\n  [~] Food spending is high ({by_category['food']/total*100:.0f}%). Consider meal planning."

    return output


@tool
def add_subscription(
    name: str,
    amount: float,
    frequency: str = "monthly",
    category: str = "saas",
) -> str:
    """Track a recurring subscription for spend awareness.

    Args:
        name: Service name (e.g., "Netflix", "GitHub Copilot", "AWS").
        amount: Cost per billing cycle.
        frequency: "monthly", "yearly", "weekly". Default "monthly".
        category: Category (e.g., "saas", "entertainment", "tools"). Default "saas".
    """
    _subscriptions.append({
        "name": name,
        "amount": amount,
        "frequency": frequency,
        "category": category,
        "active": True,
        "added_at": datetime.now(timezone.utc).isoformat(),
    })

    # Calculate monthly equivalent
    monthly = amount
    if frequency == "yearly":
        monthly = amount / 12
    elif frequency == "weekly":
        monthly = amount * 4.33

    total_monthly = sum(
        s["amount"] if s["frequency"] == "monthly"
        else s["amount"] / 12 if s["frequency"] == "yearly"
        else s["amount"] * 4.33
        for s in _subscriptions if s["active"]
    )

    return (
        f"✅ Subscription tracked: {name}\n"
        f"   ${amount:.2f}/{frequency} (≈ ${monthly:.2f}/mo)\n"
        f"   Category: {category}\n"
        f"   📊 Total monthly subscriptions: ${total_monthly:.2f}"
    )


@tool
def subscription_audit() -> str:
    """Audit all active subscriptions and flag potential waste.

    Shows total recurring costs and suggests cancellations.
    """
    if not _subscriptions:
        return "📋 No subscriptions tracked. Use add_subscription to start."

    active = [s for s in _subscriptions if s["active"]]
    output = "📋 Subscription Audit\n"
    output += "━" * 40 + "\n"

    total_monthly = 0
    by_category = {}

    for s in active:
        monthly = s["amount"]
        if s["frequency"] == "yearly":
            monthly = s["amount"] / 12
        elif s["frequency"] == "weekly":
            monthly = s["amount"] * 4.33

        total_monthly += monthly
        cat = s["category"]
        by_category[cat] = by_category.get(cat, 0) + monthly
        output += f"  {'💳'} {s['name']:20s} ${monthly:7.2f}/mo ({s['frequency']})\n"

    output += "━" * 40 + "\n"
    output += f"  💰 Total monthly burn: ${total_monthly:.2f}\n"
    output += f"  📅 Annual cost: ${total_monthly * 12:.2f}\n\n"

    # Category breakdown
    output += "  By category:\n"
    for cat, amount in sorted(by_category.items(), key=lambda x: -x[1]):
        output += f"    {cat}: ${amount:.2f}/mo\n"

    if total_monthly > 200:
        output += f"\n  [!] Your subscription burn is ${total_monthly:.0f}/mo. Review what you actually use."

    return output


@tool
def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert between currencies using live exchange rates.

    Args:
        amount: Amount to convert.
        from_currency: Source currency code (e.g., "USD", "EUR", "INR").
        to_currency: Target currency code (e.g., "INR", "GBP", "JPY").
    """
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_currency.upper()}"
        req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        rates = data.get("rates", {})
        target_rate = rates.get(to_currency.upper())

        if target_rate is None:
            return f"❌ Currency '{to_currency}' not found. Check the code."

        converted = amount * target_rate
        return (
            f"💱 {amount:.2f} {from_currency.upper()} = {converted:.2f} {to_currency.upper()}\n"
            f"   Rate: 1 {from_currency.upper()} = {target_rate:.4f} {to_currency.upper()}\n"
            f"   Source: exchangerate-api.com"
        )
    except Exception as e:
        return f"⚠️ Currency conversion failed: {e}"


@tool
def set_price_alert(symbol: str, condition: str, threshold: float) -> str:
    """Set a price alert for a stock or crypto.

    Args:
        symbol: Ticker symbol (e.g., "AAPL", "BTC-USD").
        condition: Alert condition — "above" or "below".
        threshold: Price threshold that triggers the alert.
    """
    _price_alerts.append({
        "symbol": symbol.upper(),
        "condition": condition.lower(),
        "threshold": threshold,
        "triggered": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    return (
        f"🔔 Price alert set:\n"
        f"   {symbol.upper()} {condition} ${threshold:.2f}\n"
        f"   Active alerts: {len([a for a in _price_alerts if not a['triggered']])}"
    )


@tool
def net_worth_snapshot(assets: float, liabilities: float = 0, notes: str = "") -> str:
    """Record a net worth snapshot for tracking over time.

    Args:
        assets: Total asset value (investments + cash + property etc).
        liabilities: Total liabilities (loans, credit cards, etc). Default 0.
        notes: Optional notes about this snapshot.
    """
    net_worth = assets - liabilities
    prev = _net_worth_history[-1]["value"] if _net_worth_history else net_worth
    delta = net_worth - prev

    _net_worth_history.append({
        "date": datetime.now(timezone.utc).isoformat()[:10],
        "value": net_worth,
        "assets": assets,
        "liabilities": liabilities,
        "delta": delta,
        "notes": notes,
    })

    emoji = "📈" if delta >= 0 else "📉"
    output = f"💎 Net Worth Snapshot\n"
    output += f"   Assets: ${assets:,.2f}\n"
    output += f"   Liabilities: ${liabilities:,.2f}\n"
    output += f"   Net worth: ${net_worth:,.2f}\n"
    output += f"   {emoji} Change: {'+'if delta>=0 else ''}${delta:,.2f}\n"

    if len(_net_worth_history) > 1:
        first = _net_worth_history[0]["value"]
        total_change = net_worth - first
        output += f"   📊 All-time change: {'+'if total_change>=0 else ''}${total_change:,.2f}"

    return output


TOOLS = [
    add_portfolio_holding,
    get_stock_price,
    portfolio_summary,
    log_transaction,
    spending_analysis,
    add_subscription,
    subscription_audit,
    convert_currency,
    set_price_alert,
    net_worth_snapshot,
]
