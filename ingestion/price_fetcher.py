import yfinance as yf
import pandas as pd
from influxdb_client import InfluxDBClient, Point, WriteOptions
from dotenv import load_dotenv
import os

load_dotenv()

NIFTY50_TICKERS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "WIPRO.NS",
    "BAJFINANCE.NS",
    "HINDUNILVR.NS"
]


def fetch_and_store(ticker: str, period: str = "5y"):

    print(f"\nFetching data for {ticker}...")

    df = yf.download(ticker, period=period, interval="1d")

    # Convert columns to lowercase
    df.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in df.columns]
    df["ticker"] = ticker

    # PRINT DATA
    print(df.head())

    # SAVE CSV FOR TESTING
    os.makedirs("data/raw", exist_ok=True)

    csv_path = f"data/raw/{ticker}.csv"

    df.to_csv(csv_path)

    print(f"CSV saved at: {csv_path}")

    # InfluxDB Connection
    client = InfluxDBClient(
        url=os.getenv("INFLUX_URL"),
        token=os.getenv("INFLUX_TOKEN"),
        org=os.getenv("INFLUX_ORG")
    )

    write_api = client.write_api(
        write_options=WriteOptions(batch_size=500)
    )

    for ts, row in df.iterrows():

        point = (
            Point("ohlcv")
            .tag("ticker", ticker)
            .field("open", float(row["open"]))
            .field("high", float(row["high"]))
            .field("low", float(row["low"]))
            .field("close", float(row["close"]))
            .field("volume", int(row["volume"]))
            .time(ts)
        )

        write_api.write(
            bucket=os.getenv("INFLUX_BUCKET"),
            record=point
        )

    print(f"Stored {len(df)} rows for {ticker}")

    client.close()


# MAIN EXECUTION BLOCK
if __name__ == "__main__":

    print("Price Fetcher Started")

    for t in NIFTY50_TICKERS:
        fetch_and_store(t)

    print("All tickers processed successfully")