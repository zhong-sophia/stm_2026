import yfinance as yf

def fetch_prices(tickers):
    data = yf.download(
        tickers,
        period="6mo",
        group_by="ticker",
        auto_adjust=True
    )
    return data