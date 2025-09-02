# strategies/base.py
"""
策略基类 - 所有策略的基础
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass

@dataclass
class Signal:
    """交易信号"""
    symbol: str
    action: str  # BUY, SELL, HOLD
    strength: float  # 0-1
    price: float
    quantity: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    metadata: Optional[Dict] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class BaseStrategy(ABC):
    """策略基类"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.name = config.get('name', self.__class__.__name__)
        self.symbols = config.get('symbols', [])
        self.capital = config.get('capital', 1000000)
        self.positions = {}
        self.signals = []
        self.performance = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_pnl': 0,
            'sharpe_ratio': 0,
            'max_drawdown': 0
        }
    
    @abstractmethod
    async def calculate_signals(self, data: pd.DataFrame) -> List[Signal]:
        """计算交易信号 - 子类必须实现"""
        pass
    
    def preprocess_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """数据预处理"""
        # 处理缺失值
        data = data.fillna(method='ffill')
        
        # 计算基础指标
        data['returns'] = data['close'].pct_change()
        data['log_returns'] = np.log(data['close'] / data['close'].shift(1))
        
        return data
    
    def calculate_position_size(self, signal: Signal) -> float:
        """计算仓位大小"""
        # Kelly公式或固定比例
        if self.config.get('position_sizing') == 'kelly':
            return self._kelly_criterion(signal)
        else:
            # 固定比例
            max_position = self.config.get('max_position_size', 0.1)
            return self.capital * max_position
    
    def _kelly_criterion(self, signal: Signal) -> float:
        """Kelly公式计算最优仓位"""
        # 简化版本
        win_rate = self.performance['winning_trades'] / max(
            self.performance['total_trades'], 1
        )
        avg_win = 0.02  # 平均盈利
        avg_loss = 0.01  # 平均亏损
        
        kelly = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
        
        # 限制最大仓位
        kelly = min(kelly, 0.25)
        return self.capital * kelly * signal.strength