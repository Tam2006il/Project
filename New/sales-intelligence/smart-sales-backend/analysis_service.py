"""
analysis_service.py
────────────────────
Converts raw ML prediction results into a clean, human-readable
WhatsApp message (NLP layer).
"""

from datetime import datetime


def build_whatsapp_message(results: dict, filename: str = "") -> str:
    """
    Takes the structured ML results dict and returns a formatted
    natural-language WhatsApp message ready to send.
    """

    today_a    = results.get("today_analysis", {})
    forecast   = results.get("tomorrow_forecast", {})
    trending   = results.get("trending_products", [])
    stock_recs = results.get("stock_recommendations", [])

    now_str = datetime.now().strftime("%d %b %Y, %I:%M %p")

    lines = []
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("📊 *SMART SALES — INTELLIGENCE REPORT*")
    lines.append(f"🕒 {now_str}")
    if filename:
        lines.append(f"📁 File: {filename}")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

    # ── Section 1: Today's Summary ──────────────────────────────
    if today_a:
        direction_emoji = "📈" if today_a.get("direction") == "HIGH" else "📉"
        lines.append("")
        lines.append("*📅 TODAY'S SALES SUMMARY*")
        lines.append(f"Date    : {today_a.get('date', 'N/A')} ({today_a.get('day_name', '')})")
        lines.append(f"Season  : {today_a.get('season', 'N/A')}")
        lines.append(f"Weather : {today_a.get('weather', 'N/A')} | {today_a.get('temperature', 'N/A')}°C")
        lines.append(f"Festival: {'Yes 🎉' if today_a.get('is_festival') else 'No'}")
        lines.append(f"Revenue : ₹{today_a.get('total_sales', 0):,.0f}")
        lines.append(f"Units   : {today_a.get('total_units', 0)} units sold")
        lines.append(f"vs Avg  : {today_a.get('delta_pct', 0):+.1f}% → Sales are *{today_a.get('direction', 'N/A')} {direction_emoji}*")

        top_products = today_a.get("top_products", [])
        if top_products:
            lines.append(f"🔥 Top Sellers: {', '.join(top_products)}")

        season_reason = today_a.get("season_reason", "")
        if season_reason:
            lines.append(f"💡 Reason: {season_reason}")

    # ── Section 2: Tomorrow's Forecast ─────────────────────────
    if forecast:
        change = forecast.get("change_pct", 0)
        change_dir = "up" if change >= 0 else "down"
        lines.append("")
        lines.append("*🔮 TOMORROW'S FORECAST*")
        lines.append(f"Date    : {forecast.get('forecast_date', 'N/A')} ({forecast.get('day_name', '')})")
        lines.append(f"Predicted Revenue : ₹{forecast.get('predicted_sales', 0):,.0f}")
        lines.append(f"Range   : ₹{forecast.get('lower_band', 0):,.0f} – ₹{forecast.get('upper_band', 0):,.0f}")
        lines.append(f"Change  : {change:+.1f}% vs today ({change_dir})")
        lines.append(f"Season  : {forecast.get('season', '')} — {forecast.get('season_note', '')}")
        if forecast.get("is_weekend"):
            lines.append("🎉 Weekend boost expected!")

    # ── Section 3: Trending Products ───────────────────────────
    if trending:
        lines.append("")
        lines.append("*📈 TOP TRENDING PRODUCTS*")
        for i, p in enumerate(trending[:5], 1):
            direction = p.get("direction", "Stable")
            d_emoji = "📈" if direction == "Rising" else ("📉" if direction == "Falling" else "➡️")
            lines.append(f"{i}. {p.get('product', 'N/A')} {d_emoji} {direction} | {p.get('avg_qty', 0)} units/day")

    # ── Section 4: Stock Alerts ─────────────────────────────────
    critical = [r for r in stock_recs if r.get("risk") == "CRITICAL"]
    warning  = [r for r in stock_recs if r.get("risk") == "WARNING"]
    safe     = [r for r in stock_recs if r.get("risk") == "SAFE"]

    if critical or warning:
        lines.append("")
        lines.append("*⚠️ STOCK ALERTS*")

        if critical:
            lines.append("🔴 *ORDER IMMEDIATELY:*")
            for r in critical:
                lines.append(
                    f"  • {r.get('product', 'N/A')} — "
                    f"Only {r.get('days_left', 0)} days left! "
                    f"Order {r.get('order_qty', 0)} units now."
                )

        if warning:
            lines.append("🟡 *Restock Soon:*")
            for r in warning[:5]:  # limit to 5
                lines.append(
                    f"  • {r.get('product', 'N/A')} — "
                    f"{r.get('days_left', 0)} days left, "
                    f"order {r.get('order_qty', 0)} units."
                )

    if safe:
        lines.append(f"🟢 {len(safe)} product(s) have adequate stock — no action needed.")

    # ── Footer ──────────────────────────────────────────────────
    lines.append("")
    lines.append("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    lines.append("_Powered by Smart Sales Intelligence Platform_")

    return "\n".join(lines)


def build_summary_dict(results: dict) -> dict:
    """
    Returns a clean summary dict sent back to the frontend
    so the UI can render the results.
    """
    today_a    = results.get("today_analysis", {})
    forecast   = results.get("tomorrow_forecast", {})
    stock_recs = results.get("stock_recommendations", [])
    trending   = results.get("trending_products", [])

    critical_count = len([r for r in stock_recs if r.get("risk") == "CRITICAL"])
    warning_count  = len([r for r in stock_recs if r.get("risk") == "WARNING"])

    return {
        "total_sales"       : today_a.get("total_sales", 0),
        "total_units"       : today_a.get("total_units", 0),
        "sales_direction"   : today_a.get("direction", "N/A"),
        "delta_pct"         : today_a.get("delta_pct", 0),
        "top_products"      : today_a.get("top_products", []),
        "predicted_tomorrow": forecast.get("predicted_sales", 0),
        "forecast_date"     : forecast.get("forecast_date", ""),
        "trending_products" : [p.get("product") for p in trending[:3]],
        "critical_stock"    : critical_count,
        "warning_stock"     : warning_count,
        "stock_recommendations": stock_recs,
        "all_trends"        : results.get("all_trends", []),
    }
