"""Quick check of holdings and summary data."""
import httpx

c = httpx.Client(timeout=120, follow_redirects=True)

h = c.get("http://localhost:8000/api/portfolio/holdings/").json()
print("Holdings:", h["total"], "stocks")
for hold in h["holdings"][:3]:
    print(f"  {hold['ticker']}: current={hold.get('current_price')}, value={hold.get('current_value')}, pnl={hold.get('unrealized_pnl')}")

s = c.get("http://localhost:8000/api/portfolio/summary/").json()
print(f"Summary: value={s['total_value']}, invested={s['total_invested']}, pnl={s['total_pnl']}, day_change={s['day_change']}")

# Check recommendations
r = c.get("http://localhost:8000/api/recommendations/").json()
print(f"Recommendations: {r['total']} total")
if r["recommendations"]:
    rec = r["recommendations"][0]
    print(f"  First: {rec.get('ticker')} -> {rec.get('signal')}")
    print(f"  Explanation preview: {(rec.get('explanation') or '')[:200]}")

c.close()
