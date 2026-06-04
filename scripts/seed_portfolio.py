"""
Seed portfolio from Paytm Money screenshot data.
Adds all stocks and records BUY transactions automatically.
"""

import httpx
import time

API = "http://localhost:8000/api"

# Your Paytm Money portfolio (extracted from screenshots)
# Format: (name, nse_ticker, quantity, avg_buy_price)
PORTFOLIO = [
    ("Manappuram Finance",        "MANAPPURAM",    344,  223.27),
    ("Shyam Metalics and Energy", "SHYAMMETL",      76,  530.48),
    ("Vindhya Telelinks",         "VINDHYATEL",     28, 1703.46),
    ("Ambika Cotton Mill",        "AMBIKACOT",      26, 1540.80),
    ("Mahanagar Gas",             "MGL",            40, 1302.13),
    ("Maithan Alloys",            "MAITHANALL",     39, 1058.00),
    ("Senores Pharmaceuticals",   "SENORES",        38,  391.00),
    ("Redington",                 "REDINGTON",     119,  241.13),
    ("Meesho Limited",            "MEESHO",        135,  111.00),
    ("Dynacons Sys & Soln",       "DYNACONS",       15,  981.65),
    ("KRBL",                      "KRBL",           50,  429.96),
    ("EID Parry",                 "EIDPARRY",       16,  815.94),
]


def main():
    client = httpx.Client(timeout=30, follow_redirects=True)
    
    print("=" * 60)
    print("  Stock-AI Portfolio Seeder")
    print("  Adding 12 holdings from Paytm Money")
    print("=" * 60)
    print()

    success = 0
    errors = []

    for name, ticker, qty, avg_price in PORTFOLIO:
        print(f"📦 {name} ({ticker}.NS)")
        print(f"   Qty: {qty} × ₹{avg_price:,.2f} = ₹{qty * avg_price:,.2f}")

        # Step 1: Add the stock (yfinance fetches metadata)
        print(f"   → Adding stock...", end=" ", flush=True)
        try:
            resp = client.post(f"{API}/stocks/", json={
                "ticker": ticker,
                "exchange": "NSE",
            })
            if resp.status_code in (200, 201):
                stock = resp.json()
                stock_id = stock.get("id")
                fetched_name = stock.get("name", "?")
                sector = stock.get("sector", "?")
                print(f"✅ {fetched_name} ({sector})")
            elif resp.status_code == 409 or "already exists" in resp.text.lower():
                # Stock might already exist, try to find it
                print("⚠️  Already exists, looking up...", end=" ", flush=True)
                search_resp = client.get(f"{API}/stocks/search/", params={"q": ticker})
                if search_resp.status_code == 200:
                    results = search_resp.json()
                    stocks_list = results if isinstance(results, list) else results.get("stocks", [])
                    if stocks_list:
                        stock_id = stocks_list[0].get("id")
                        print(f"✅ Found: {stock_id[:8]}...")
                    else:
                        print("❌ Not found")
                        errors.append((name, "Stock not found after conflict"))
                        continue
                else:
                    print(f"❌ Search failed: {search_resp.status_code}")
                    errors.append((name, f"Search failed: {search_resp.text}"))
                    continue
            else:
                print(f"❌ {resp.status_code}: {resp.text[:100]}")
                errors.append((name, resp.text[:200]))
                continue
        except Exception as e:
            print(f"❌ Error: {e}")
            errors.append((name, str(e)))
            continue

        # Step 2: Record BUY transaction
        print(f"   → Recording transaction...", end=" ", flush=True)
        try:
            tx_resp = client.post(f"{API}/portfolio/transactions/", json={
                "stock_id": stock_id,
                "type": "BUY",
                "quantity": qty,
                "price": avg_price,
                "fees": 0,
                "transacted_at": "2025-01-01T10:00:00",
                "notes": "Imported from Paytm Money",
            })
            if tx_resp.status_code in (200, 201):
                print("✅ Transaction recorded")
                success += 1
            else:
                print(f"❌ {tx_resp.status_code}: {tx_resp.text[:100]}")
                errors.append((name, f"Transaction failed: {tx_resp.text[:200]}"))
        except Exception as e:
            print(f"❌ Error: {e}")
            errors.append((name, str(e)))

        print()
        time.sleep(1)  # Be nice to yfinance rate limits

    # Summary
    print("=" * 60)
    print(f"  ✅ Successfully added: {success}/12 stocks")
    if errors:
        print(f"  ❌ Errors: {len(errors)}")
        for name, err in errors:
            print(f"     • {name}: {err[:80]}")
    print("=" * 60)

    # Step 3: Run pipelines
    if success > 0:
        print()
        print("🔄 Running pipelines...")

        print("   → Fetching market data...", end=" ", flush=True)
        r = client.post(f"{API}/pipelines/market-data/run")
        print("✅" if r.status_code == 200 else f"⚠️  {r.status_code}")

        print("   → Computing analytics...", end=" ", flush=True)
        r = client.post(f"{API}/pipelines/analytics/run")
        print("✅" if r.status_code == 200 else f"⚠️  {r.status_code}")

        print("   → Generating recommendations...", end=" ", flush=True)
        r = client.post(f"{API}/pipelines/recommendations/run")
        print("✅" if r.status_code == 200 else f"⚠️  {r.status_code}")

        print()
        print("🎉 Done! Open http://localhost:5173 to see your portfolio!")

    client.close()


if __name__ == "__main__":
    main()
