def add_technical_features(df):
    df = df.copy()

    df["return"] = df["Close"].pct_change()
    df["ma5"] = df["Close"].rolling(5).mean()
    df["ma20"] = df["Close"].rolling(20).mean()

    # KEY SIGNAL: trend weakening
    df["ma_cross"] = df["ma5"] < df["ma20"]

    # Volatility spike (early warning)
    df["volatility"] = df["return"].rolling(5).std()

    # Momentum drop Compare today’s price vs 5 trading days ago
    df["momentum"] = df["Close"] / df["Close"].shift(5)

    #todo: check volume spike, news sentiment, etc.

    return df.dropna()