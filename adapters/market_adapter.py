"""
市场适配器 - 统一不同市场的接口
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import pandas as pd

class MarketAdapter(ABC):
    """市场适配器基类"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.market_type = config.get('market_type')
        self.trading_calendar = None
        
    @abstractmethod
    def get_trading_hours(self) -> Dict:
        """获取交易时间"""
        pass
    
    @abstractmethod
    def validate_order(self, order: Dict) -> bool:
        """验证订单合法性"""
        pass
    
    @abstractmethod
    def normalize_symbol(self, symbol: str) -> str:
        """标准化交易标的代码"""
        pass