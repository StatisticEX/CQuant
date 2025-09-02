import akshare as ak
import pandas as pd

def get_stock_minute_data(symbol="sh600000", start_date="2023-01-01", end_date="2023-02-01", period="1"):
    """
    获取A股分钟数据并返回DataFrame
    period: "1", "5", "15", "30", "60"
    """
    df = ak.stock_zh_a_minute(symbol=symbol, period=period, adjust="qfq")
    df = df[(df.index >= start_date) & (df.index <= end_date)]
    df.reset_index(inplace=True)
    df.rename(columns={"day": "datetime", "volume": "volume", "close": "close_price"}, inplace=True)
    return df