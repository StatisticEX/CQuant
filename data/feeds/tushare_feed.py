"""
Tushare数据源 - A股数据
"""
import data.feeds.tushare_feed as ts
import pandas as pd
from typing import Dict, Optional
import asyncio
from datetime import datetime
from ..base import DataFeed

class TushareDataFeed(DataFeed):
    """Tushare数据源实现"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.token = config.get('token')
        self.pro = None
        
    async def connect(self):
        """连接Tushare"""
        ts.set_token(self.token)
        self.pro = ts.pro_api()
        self._connected = True
        
    async def disconnect(self):
        """断开连接"""
        self._connected = False
    
    async def get_bars(
        self, 
        symbol: str, 
        interval: str,
        start: datetime,
        end: datetime
    ) -> pd.DataFrame:
        """获取K线数据"""
        # 转换时间格式
        start_str = start.strftime('%Y%m%d')
        end_str = end.strftime('%Y%m%d')
        
        # 异步包装同步调用
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            self._fetch_bars,
            symbol, interval, start_str, end_str
        )
        
        # 标准化数据格式
        df = self._standardize_dataframe(df)
        return df
    
    def _fetch_bars(self, symbol: str, interval: str, start: str, end: str):
        """同步获取数据"""
        freq_map = {
            '1m': '1min',
            '5m': '5min',
            '15m': '15min',
            '30m': '30min',
            '1h': '60min',
            '1d': 'D'
        }
        
        if interval == '1d':
            df = self.pro.daily(
                ts_code=symbol,
                start_date=start,
                end_date=end
            )
        else:
            # 分钟数据需要积分权限
            df = ts.pro_bar(
                ts_code=symbol,
                start_date=start,
                end_date=end,
                freq=freq_map.get(interval, 'D')
            )
        
        return df
    
    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化数据格式"""
        # 统一列名
        column_map = {
            'ts_code': 'symbol',
            'trade_date': 'date',
            'open': 'open',
            'high': 'high',
            'low': 'low',
            'close': 'close',
            'vol': 'volume',
            'amount': 'amount'
        }
        
        df = df.rename(columns=column_map)
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date').sort_index()
        
        return df[['symbol', 'open', 'high', 'low', 'close', 'volume']]
    
    async def get_realtime_quote(self, symbol: str) -> Dict:
        """获取实时行情"""
        # 使用Tushare实时接口
        df = ts.get_realtime_quotes(symbol.split('.')[0])
        
        return {
            'symbol': symbol,
            'price': float(df['price'].iloc[0]),
            'bid': float(df['bid'].iloc[0]),
            'ask': float(df['ask'].iloc[0]),
            'volume': float(df['volume'].iloc[0]),
            'timestamp': datetime.now()
        }