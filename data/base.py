from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Union
import pandas as pd
from datetime import datetime
import asyncio
import logging

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataFeed(ABC):
    """数据源基类"""
    
    def __init__(self, name: str = None):
        self.name = name or self.__class__.__name__
        self.is_connected = False
        self.logger = logging.getLogger(self.name)
        
    @abstractmethod
    async def connect(self) -> bool:
        """连接数据源"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """断开连接"""
        pass
    
    @abstractmethod
    async def get_symbols(self, market: str = 'A') -> List[str]:
        """获取标的列表"""
        pass
    
    @abstractmethod
    async def get_bars(
        self,
        symbol: str,
        freq: str = '1d',
        start_date: Union[str, datetime] = None,
        end_date: Union[str, datetime] = None,
        adjust: str = 'qfq'
    ) -> pd.DataFrame:
        """
        获取K线数据
        
        Parameters:
        -----------
        symbol: 股票代码
        freq: 频率 (1m, 5m, 15m, 30m, 60m, 1d, 1w, 1M)
        start_date: 开始日期
        end_date: 结束日期
        adjust: 复权类型 (qfq:前复权, hfq:后复权, None:不复权)
        
        Returns:
        --------
        DataFrame with columns: open, high, low, close, volume
        """
        pass
    
    @abstractmethod
    async def get_realtime_quote(self, symbols: Union[str, List[str]]) -> pd.DataFrame:
        """获取实时行情"""
        pass
    
    def validate_symbol(self, symbol: str) -> str:
        """验证和标准化股票代码"""
        # A股代码标准化
        if symbol.isdigit():
            if symbol.startswith('6'):
                return f"{symbol}.SH"
            elif symbol.startswith('0') or symbol.startswith('3'):
                return f"{symbol}.SZ"
        return symbol
    
    def standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化DataFrame格式"""
        standard_columns = {
            'open': 'open',
            'high': 'high', 
            'low': 'low',
            'close': 'close',
            'volume': 'volume',
            'amount': 'amount',
            'turnover': 'turnover'
        }
        
        # 重命名列
        df = df.rename(columns={
            col: standard_columns.get(col.lower(), col)
            for col in df.columns
        })
        
        # 确保必要的列存在
        required = ['open', 'high', 'low', 'close', 'volume']
        for col in required:
            if col not in df.columns:
                self.logger.warning(f"Missing column: {col}")
                
        return df