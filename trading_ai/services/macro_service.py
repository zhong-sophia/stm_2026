#yfinance can get commodity prices, but not all, e.g. lithium, so we use ETF proxy for lithium.
import yfinance as yf

#todo: add this map to shareasxcompanies, like https://www.listcorp.com/asx/stock-lists/lithium
MATERIAL_MAP = {
    "BHP.AX": "IRONORE",
    "RIO.AX": "IRONORE",
    "PLS.AX": "LITHIUM",
}

#need to add uranium, rare earth, etc. to the map and ticker list as well.
MATERIAL_TICKERS = {
    "GOLD": ["GC=F"],
    "COPPER": ["HG=F"],
    "COAL": ["MTF=F", "XME"],        # fallback to mining ETF
    "IRON_ORE": ["IRONORE=F", "BHP.AX"], # no direct ticker for iron ore, use mining stocks as proxy

    "LITHIUM": ["LIT"],
    "RARE_EARTH": ["REMX"],
    "WTI_CRUDE": "CL=F",   # West Texas Intermediate (US benchmark)
    "BRENT_CRUDE": "BZ=F", # Brent (global benchmark)
    "COBALT": "BATT",    # no direct ticker for cobalt, use battery metals ETF as proxy
    "NICKEL": "NI=F",
    "MILK":"DA=F"
}

def get_material_trend(ticker):
    material = MATERIAL_MAP.get(ticker)
    if not material:
        return 0

    mat_ticker = MATERIAL_TICKERS[material]

    df = yf.download(mat_ticker, period="3mo")

    if df.empty:
        return 0

    trend = df["Close"].pct_change(10).iloc[-1]

    return trend