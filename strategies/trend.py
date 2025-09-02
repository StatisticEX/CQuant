"""
趋势跟踪策略 - 初始实现
"""
import pandas as pd
import numpy as np
from typing import Dict, List
from .base import BaseStrategy, Signal
import talib

class TrendFollowingStrategy(BaseStrategy):
    """趋势跟踪策略"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        # 策略参数
        self.fast_period = config.get('fast_period', 20)
        self.slow_period = config.get('slow_period', 50)
        self.atr_period = config.get('atr_period', 14)
        self.atr_multiplier = config.get('atr_multiplier', 2)
        
    async def calculate_signals(self, data: pd.DataFrame) -> List[Signal]:
        """计算交易信号"""
        signals = []
        
        # 预处理数据
        data = self.preprocess_data(data)
        
        # 计算技术指标
        data = self._calculate_indicators(data)
        
        # 生成信号
        latest = data.iloc[-1]
        prev = data.iloc[-2] if len(data) > 1 else latest
        
        # 趋势判断
        if self._is_uptrend(data):
            # 金叉买入信号
            if prev['fast_ma'] <= prev['slow_ma'] and latest['fast_ma'] > latest['slow_ma']:
                signal = Signal(
                    symbol=latest['symbol'] if 'symbol' in latest else 'UNKNOWN',
                    action='BUY',
                    strength=self._calculate_signal_strength(data),
                    price=latest['close'],
                    stop_loss=latest['close'] - latest['atr'] * self.atr_multiplier,
                    take_profit=latest['close'] + latest['atr'] * self.atr_multiplier * 2
                )
                signals.append(signal)
                
        elif self._is_downtrend(data):
            # 死叉卖出信号
            if prev['fast_ma'] >= prev['slow_ma'] and latest['fast_ma'] < latest['slow_ma']:
                signal = Signal(
                    symbol=latest['symbol'] if 'symbol' in latest else 'UNKNOWN',
                    action='SELL',
                    strength=self._calculate_signal_strength(data),
                    price=latest['close']
                )
                signals.append(signal)
        
        return signals
    
    def _calculate_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        # 移动平均线
        data['fast_ma'] = talib.SMA(data['close'].values, timeperiod=self.fast_period)
        data['slow_ma'] = talib.SMA(data['close'].values, timeperiod=self.slow_period)
        
        # ATR (Average True Range) 用于止损
        data['atr'] = talib.ATR(
            data['high'].values,
            data['low'].values,
            data['close'].values,
            timeperiod=self.atr_period
        )
        
        # RSI
        data['rsi'] = talib.RSI(data['close'].values, timeperiod=14)
        
        # MACD
        data['macd'], data['macd_signal'], data['macd_hist'] = talib.MACD(
            data['close'].values,
            fastperiod=12,
            slowperiod=26,
            signalperiod=9
        )
        
        # 布林带
        data['bb_upper'], data['bb_middle'], data['bb_lower'] = talib.BBANDS(
            data['close'].values,
            timeperiod=20,
            nbdevup=2,
            nbdevdn=2
        )
        
        return data
    
    def _is_uptrend(self, data: pd.DataFrame) -> bool:
        """判断上升趋势"""
        latest = data.iloc[-1]
        
        # 多个条件综合判断
        conditions = [
            latest['fast_ma'] > latest['slow_ma'],  # 均线多头
            latest['close'] > latest['bb_middle'],   # 价格在布林带中轨上方
            latest['rsi'] > 50,                      # RSI > 50
            latest['macd'] > latest['macd_signal']   # MACD金叉
        ]
        
        # 至少满足3个条件
        return sum(conditions) >= 3
    
    def _is_downtrend(self, data: pd.DataFrame) -> bool:
        """判断下降趋势"""
        latest = data.iloc[-1]
        
        conditions = [
            latest['fast_ma'] < latest['slow_ma'],   # 均线空头
            latest['close'] < latest['bb_middle'],   # 价格在布林带中轨下方
            latest['rsi'] < 50,                      # RSI < 50
            latest['macd'] < latest['macd_signal']   # MACD死叉
        ]
        
        return sum(conditions) >= 3
    
    def _calculate_signal_strength(self, data: pd.DataFrame) -> float:
        """计算信号强度"""
        latest = data.iloc[-1]
        
        # 基于多个因素计算信号强度
        strength_factors = []
        
        # 均线偏离度
        ma_deviation = abs(latest['fast_ma'] - latest['slow_ma']) / latest['slow_ma']
        strength_factors.append(min(ma_deviation * 10, 1.0))
        
        # RSI极端值
        if latest['rsi'] > 70:
            strength_factors.append(0.8)
        elif latest['rsi'] < 30:
            strength_factors.append(0.8)
        else:
            strength_factors.append(0.5)
        
        # MACD强度
        macd_strength = abs(latest['macd_hist']) / latest['close'] * 100
        strength_factors.append(min(macd_strength, 1.0))
        
        # 平均强度
        return np.mean(strength_factors)