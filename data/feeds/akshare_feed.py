import akshare as ak
import pandas as pd
import asyncio
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta
from ..base import DataFeed

class AkShareFeed(DataFeed):
    """AkShare数据源（免费）"""
    
    def __init__(self):
        super().__init__('AkShareFeed')
        
    async def connect(self) -> bool:
        """连接AkShare（无需认证）"""
        try:
            # 测试连接
            test = ak.stock_zh_a_spot_em()
            self.is_connected = True
            self.logger.info("Connected to AkShare")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect AkShare: {e}")
            return False
    
    async def disconnect(self) -> bool:
        """断开连接"""
        self.is_connected = False
        return True
    
    async def get_symbols(self, market: str = 'A') -> List[str]:
        """获取股票列表"""
        try:
            loop = asyncio.get_event_loop()
            
            # 获取A股列表
            df = await loop.run_in_executor(
                None,
                ak.stock_zh_a_spot_em
            )
            
            # 返回代码列表
            return df['代码'].tolist()
            
        except Exception as e:
            self.logger.error(f"Failed to get symbols: {e}")
            return []
    
    async def get_bars(
        self,
        symbol: str,
        freq: str = '1d',
        start_date: Union[str, datetime] = None,
        end_date: Union[str, datetime] = None,
        adjust: str = 'qfq'
    ) -> pd.DataFrame:
        """获取K线数据"""
        try:
            # 处理股票代码（去掉后缀）
            if '.' in symbol:
                symbol = symbol.split('.')[0]
                
            # 日期格式转换
            if isinstance(start_date, datetime):
                start_date = start_date.strftime('%Y%m%d')
            if isinstance(end_date, datetime):
                end_date = end_date.strftime('%Y%m%d')
                
            if not start_date:
                start_date = '20200101'
            if not end_date:
                end_date = datetime.now().strftime('%Y%m%d')
            
            loop = asyncio.get_event_loop()
            
            # 获取数据
            if freq in ['1d', 'daily', 'D']:
                # 日线数据
                df = await loop.run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist(
                        symbol=symbol,
                        period="daily",
                        start_date=start_date,
                        end_date=end_date,
                        adjust=adjust if adjust else ""
                    )
                )
            elif freq in ['1w', 'weekly', 'W']:
                # 周线数据
                df = await loop.run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist(
                        symbol=symbol,
                        period="weekly",
                        start_date=start_date,
                        end_date=end_date,
                        adjust=adjust if adjust else ""
                    )
                )
            elif freq in ['1M', 'monthly', 'M']:
                # 月线数据
                df = await loop.run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist(
                        symbol=symbol,
                        period="monthly",
                        start_date=start_date,
                        end_date=end_date,
                        adjust=adjust if adjust else ""
                    )
                )
            else:
                # 分钟数据
                period_map = {
                    '1m': '1',
                    '5m': '5',
                    '15m': '15',
                    '30m': '30',
                    '60m': '60',
                    '1h': '60'
                }
                
                df = await loop.run_in_executor(
                    None,
                    lambda: ak.stock_zh_a_hist_min_em(
                        symbol=symbol,
                        period=period_map.get(freq, '5'),
                        start_date=start_date,
                        end_date=end_date,
                        adjust=adjust if adjust else ""
                    )
                )
            
            # 标准化列名
            column_map = {
                '日期': 'date',
                '时间': 'time',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount',
                '换手率': 'turnover'
            }
            
            df = df.rename(columns=column_map)
            
            # 设置索引
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
                df = df.set_index('date')
            elif 'time' in df.columns:
                df['time'] = pd.to_datetime(df['time'])
                df = df.set_index('time')
                
            df = df.sort_index()
            
            self.logger.info(f"Got {len(df)} bars for {symbol}")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to get bars for {symbol}: {e}")
            return pd.DataFrame()
    
    async def get_realtime_quote(self, symbols: Union[str, List[str]]) -> pd.DataFrame:
        """获取实时行情"""
        try:
            loop = asyncio.get_event_loop()
            
            # 获取实时数据
            df = await loop.run_in_executor(
                None,
                ak.stock_zh_a_spot_em
            )
            
            # 筛选需要的股票
            if isinstance(symbols, str):
                symbols = [symbols]
                
            # 处理股票代码
            symbols = [s.split('.')[0] if '.' in s else s for s in symbols]
            
            df = df[df['代码'].isin(symbols)]
            
            # 标准化列名
            column_map = {
                '代码': 'symbol',
                '名称': 'name',
                '最新价': 'price',
                '涨跌幅': 'pct_change',
                '涨跌额': 'change',
                '成交量': 'volume',
                '成交额': 'amount',
                '今开': 'open',
                '昨收': 'pre_close',
                '最高': 'high',
                '最低': 'low'
            }
            
            df = df.rename(columns=column_map)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to get realtime quote: {e}")
            return pd.DataFrame()