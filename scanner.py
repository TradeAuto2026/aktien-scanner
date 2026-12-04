#!/usr/bin/env python3
"""
Quality & Momentum Scanner v1.0
Educational research prototype. Does NOT place orders.

Markets: US and Europe
Strategy: 50% Buffett-inspired fundamentals + 50% momentum/trend.
Data: Yahoo Finance via yfinance (unofficial interface).
"""

from __future__ import annotations
import argparse
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

DEFAULT_UNIVERSE = [
    ("MSFT", "US"), ("GOOGL", "US"), ("NVDA", "US"),
    ("BRK-B", "US"), ("JNJ", "US"), ("V", "US"),
    ("SAP.DE", "EU"), ("SIE.DE", "EU"), ("ALV.DE", "EU"),
    ("ASML.AS", "EU"), ("NESN.SW", "EU"), ("MC.PA", "EU"),
]

def num(value):
    try:
        x = float(value)
        return x if math.isfinite(x) else np.nan
    except (TypeError, ValueError):
        return np.nan

def scale(value, low, high):
    value = num(value)
    if np.isnan(value) or high == low:
        return np.nan
    return max(0.0, min(1.0, (value - low) / (high - low)))

def weighted_average(parts):
    available = [(score, weight) for score, weight in parts if not np.isnan(score)]
    total_weight = sum(weight for _, weight in parts)
    used_weight = sum(weight for _, weight in available)
    if not used_weight:
        return np.nan, 0.0
    return sum(s * w for s, w in available) / used_weight, used_weight / total_weight

def fundamental_score(info):
    # Quality block: 50 points. Ratios are rough screening proxies, not intrinsic valuation.
    debt = num(info.get("debtToEquity"))
    current_ratio = num(info.get("currentRatio"))
    revenue_growth = num(info.get("revenueGrowth"))
    earnings_growth = num(info.get("earningsGrowth"))
    roe = num(info.get("returnOnEquity"))
    operating_margin = num(info.get("operatingMargins"))
    market_cap = num(info.get("marketCap"))
    free_cash_flow = num(info.get("freeCashflow"))
    pe = num(info.get("trailingPE"))

    stability, stability_cov = weighted_average([
        (scale(debt, 200, 0), 0.65),
        (scale(current_ratio, 0.8, 2.0), 0.35),
    ])
    growth, growth_cov = weighted_average([
        (scale(revenue_growth, -0.10, 0.20), 0.55),
        (scale(earnings_growth, -0.20, 0.30), 0.45),
    ])
    quality, quality_cov = weighted_average([
        (scale(roe, 0.0, 0.25), 0.50),
        (scale(operating_margin, 0.0, 0.30), 0.50),
    ])

    fcf_yield = (free_cash_flow / market_cap
                 if not np.isnan(free_cash_flow) and not np.isnan(market_cap) and market_cap > 0
                 else np.nan)
    valuation, valuation_cov = weighted_average([
        (scale(fcf_yield, -0.02, 0.08), 0.60),
        (scale(pe, 40, 8) if not np.isnan(pe) and pe > 0 else np.nan, 0.40),
    ])

    blocks = [(stability, 15), (growth, 15), (quality, 10), (valuation, 10)]
    fraction, coverage = weighted_average(blocks)
    points = fraction * 50 if not np.isnan(fraction) else np.nan

    details = {
        "quality_stability_15": stability * 15 if not np.isnan(stability) else np.nan,
        "quality_growth_15": growth * 15 if not np.isnan(growth) else np.nan,
        "quality_moat_proxy_10": quality * 10 if not np.isnan(quality) else np.nan,
        "quality_valuation_proxy_10": valuation * 10 if not np.isnan(valuation) else np.nan,
        "quality_data_coverage_pct": coverage * 100,
        "roe_pct": roe * 100 if not np.isnan(roe) else np.nan,
        "revenue_growth_pct": revenue_growth * 100 if not np.isnan(revenue_growth) else np.nan,
        "earnings_growth_pct": earnings_growth * 100 if not np.isnan(earnings_growth) else np.nan,
        "debt_to_equity": debt,
        "operating_margin_pct": operating_margin * 100 if not np.isnan(operating_margin) else np.nan,
        "trailing_pe": pe,
        "fcf_yield_pct": fcf_yield * 100 if not np.isnan(fcf_yield) else np.nan,
    }
    return points, details

def momentum_score(history):
    if history is None or history.empty or "Close" not in history:
        return np.nan, {}
    close = history["Close"].dropna()
    volume = history["Volume"].dropna() if "Volume" in history else pd.Series(dtype=float)
    if len(close) < 60:
        return np.nan, {"momentum_data_coverage_pct": 0.0}

    last = float(close.iloc[-1])
    ma50 = float(close.tail(50).mean())
    ma200 = float(close.tail(200).mean()) if len(close) >= 200 else np.nan
    ret6 = last / float(close.iloc[-min(126, len(close))]) - 1
    ret12 = last / float(close.iloc[-min(252, len(close))]) - 1 if len(close) >= 60 else np.nan

    mom, _ = weighted_average([
        (scale(ret6, -0.20, 0.30), 0.60),
        (scale(ret12, -0.30, 0.40), 0.40),
    ])
    trend200 = (1.0 if last > ma200 else 0.0) if not np.isnan(ma200) else np.nan
    trend, _ = weighted_average([
        (1.0 if last > ma50 else 0.0, 0.45),
        (trend200, 0.55),
    ])

    volume_ratio = np.nan
    if len(volume) >= 21:
        avg_volume = float(volume.tail(21).iloc[:-1].mean())
        if avg_volume > 0:
            volume_ratio = float(volume.iloc[-1]) / avg_volume
    volume_score = scale(volume_ratio, 0.7, 2.0)
    trend_volume, _ = weighted_average([(trend, 0.70), (volume_score, 0.30)])

    # v1 proxy: own 200-day trend stands in for broad-market context.
    market_context = trend200
    fraction, coverage = weighted_average([
        (mom, 25), (trend_volume, 15), (market_context, 10)
    ])
    points = fraction * 50 if not np.isnan(fraction) else np.nan
    return points, {
        "momentum_6m_pct": ret6 * 100,
        "momentum_12m_pct": ret12 * 100 if not np.isnan(ret12) else np.nan,
        "price_above_50dma": last > ma50,
        "price_above_200dma": last > ma200 if not np.isnan(ma200) else None,
        "volume_vs_20d": volume_ratio,
        "momentum_data_coverage_pct": coverage * 100,
    }

def label(total, qcov, mcov):
    if np.isnan(total) or qcov < 70 or mcov < 70:
        return "Insufficient data"
    if total >= 90: return "Top candidate"
    if total >= 80: return "Preferred candidate"
    if total >= 70: return "Candidate"
    if total >= 60: return "Watch"
    return "Exclude"

def analyze(ticker, region, period):
    print(f"Analysiere {ticker} ...")
    row = {"ticker": ticker, "region": region,
           "as_of_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        stock = yf.Ticker(ticker)
        info = stock.get_info()
        history = stock.history(period=period, auto_adjust=True, actions=False)
        qscore, qdetails = fundamental_score(info)
        mscore, mdetails = momentum_score(history)
        total = qscore + mscore if not np.isnan(qscore) and not np.isnan(mscore) else np.nan
        row.update({
            "company": info.get("longName") or info.get("shortName") or "",
            "currency": info.get("currency", ""),
            "quality_score_50": round(qscore, 2) if not np.isnan(qscore) else np.nan,
            "momentum_score_50": round(mscore, 2) if not np.isnan(mscore) else np.nan,
            "total_score_100": round(total, 2) if not np.isnan(total) else np.nan,
            "classification": label(total,
                qdetails.get("quality_data_coverage_pct", 0),
                mdetails.get("momentum_data_coverage_pct", 0)),
        })
        row.update(qdetails)
        row.update(mdetails)
    except Exception as exc:
        row.update({"company": "", "classification": "Data error", "error": str(exc)[:300]})
    return row

def main():
    parser = argparse.ArgumentParser(description="Quality & Momentum Scanner v1.0")
    parser.add_argument("--universe", default="universe.csv")
    parser.add_argument("--output", default="scanner_results.csv")
    parser.add_argument("--period", default="2y")
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()

    universe_path = Path(args.universe)
    if not universe_path.exists():
        pd.DataFrame(DEFAULT_UNIVERSE, columns=["ticker", "region"]).to_csv(universe_path, index=False)
        print(f"Beispiel-Universum erstellt: {universe_path}")
    universe = pd.read_csv(universe_path)
    if not {"ticker", "region"}.issubset(universe.columns):
        raise ValueError("Universum muss die Spalten ticker,region enthalten.")

    rows = []
    print(f"\nQuality & Momentum Scanner v1.0 — {len(universe)} Aktien")
    print("Nur Analyse: Es werden KEINE Börsenaufträge ausgelöst.\n")
    for _, item in universe.dropna(subset=["ticker"]).drop_duplicates("ticker").iterrows():
        rows.append(analyze(str(item["ticker"]).strip(), str(item["region"]).strip(), args.period))
        time.sleep(max(0, args.delay))

    result = pd.DataFrame(rows).sort_values("total_score_100", ascending=False, na_position="last")
    result.to_csv(args.output, index=False)
    json_output = str(Path(args.output).with_suffix(".json"))
    # pandas converts missing numeric values to JSON null, which the app can display safely.
    result.to_json(json_output, orient="records", force_ascii=False, indent=2)
    show = ["ticker", "company", "quality_score_50", "momentum_score_50",
            "total_score_100", "classification"]
    print("\nErgebnisse:")
    print(result[[c for c in show if c in result.columns]].to_string(index=False))
    print(f"\nCSV gespeichert in: {args.output}")
    print(f"JSON für die App gespeichert in: {json_output}")
    print("Hinweis: Scores sind experimentelle Screening-Werte, keine Gewinnwahrscheinlichkeiten.")

if __name__ == "__main__":
    main()
