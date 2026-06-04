"""Run all pipelines with error handling."""
import httpx
import sys

c = httpx.Client(timeout=300, follow_redirects=True)
API = "http://localhost:8000/api"

def run(name, method, url):
    try:
        if method == "POST":
            r = c.post(url)
        else:
            r = c.get(url)
        print(f"  {name}: {r.json().get('message', r.json())}")
        return True
    except Exception as e:
        print(f"  {name}: FAILED - {e}")
        return False

print("=== Running Pipelines ===")
print("1/3 Market data...")
run("market-data", "POST", f"{API}/pipelines/market-data/run")

print("2/3 Analytics...")
run("analytics", "POST", f"{API}/pipelines/analytics/run")

print("3/3 Recommendations...")
run("recommendations", "POST", f"{API}/pipelines/recommendations/run")

print("\n=== Verification ===")
try:
    s = c.get(f"{API}/portfolio/summary/").json()
    print(f"  Value: Rs.{s['total_value']:,.2f}")
    print(f"  P&L: Rs.{s['total_pnl']:,.2f} ({s['total_pnl_pct']:.2f}%)")
    print(f"  Day Change: Rs.{s['day_change']:,.2f}")
    print(f"  Holdings: {s['holdings_count']}")
except Exception as e:
    print(f"  Summary failed: {e}")

c.close()
print("\nDone!")
