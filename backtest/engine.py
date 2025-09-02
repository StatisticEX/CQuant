# backtest/engine.py
"""
回测引擎 - 支持多策略回测
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import matplotlib.pyplot as plt
import seaborn as sns

@dataclass
class BacktestResult:
    """回测结果"""
    strategy_name: str
    total_return: float
    annualized_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    total_trades: int
    equity_curve: pd.Series
    trades: pd.DataFrame
    metrics: Dict

class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.initial_capital = config.get('initial_capital', 1000000)
        self.commission_rate = config.get('commission_rate', 0.0003)
        self.slippage = config.get('slippage', 0.0001)
        
    async def run_backtest(
        self,
        strategy,
        data: pd.DataFrame,
        start_date: datetime,
        end_date: datetime
    ) -> BacktestResult:
        """运行回测"""
        # 初始化
        capital = self.initial_capital
        position = 0
        trades = []
        equity_curve = []
        
        # 按时间遍历数据
        for timestamp in data.index:
            if timestamp < start_date or timestamp > end_date:
                continue
            
            # 获取当前数据
            current_data = data.loc[:timestamp]
            
            # 计算信号
            signals = await strategy.calculate_signals(current_data)
            
            # 执行交易
            for signal in signals:
                if signal.action == 'BUY' and position == 0:
                    # 买入
                    price = signal.price * (1 + self.slippage)
                    quantity = capital / price
                    commission = quantity * price * self.commission_rate
                    
                    position = quantity
                    capital = 0
                    
                    trades.append({
                        'timestamp': timestamp,
                        'action': 'BUY',
                        'price': price,
                        'quantity': quantity,
                        'commission': commission
                    })
                    
                elif signal.action == 'SELL' and position > 0:
                    # 卖出
                    price = signal.price * (1 - self.slippage)
                    commission = position * price * self.commission_rate
                    
                    capital = position * price - commission
                    position = 0
                    
                    trades.append({
                        'timestamp': timestamp,
                        'action': 'SELL',
                        'price': price,
                        'quantity': position,
                        'commission': commission
                    })
            
            # 计算当前权益
            current_price = data.loc[timestamp, 'close']
            total_equity = capital + position * current_price
            equity_curve.append({
                'timestamp': timestamp,
                'equity': total_equity
            })
        
        # 计算回测指标
        result = self._calculate_metrics(
            equity_curve,
            trades,
            strategy.name
        )
        
        return result
    
    def _calculate_metrics(
        self,
        equity_curve: List[Dict],
        trades: List[Dict],
        strategy_name: str
    ) -> BacktestResult:
        """计算回测指标"""
        # 转换为DataFrame
        equity_df = pd.DataFrame(equity_curve).set_index('timestamp')
        trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
        
        # 计算收益率
        equity_df['returns'] = equity_df['equity'].pct_change()
        
        # 总收益率
        total_return = (equity_df['equity'].iloc[-1] / self.initial_capital) - 1
        
        # 年化收益率
        days = (equity_df.index[-1] - equity_df.index[0]).days
        annualized_return = (1 + total_return) ** (365 / days) - 1
        
        # 夏普比率
        sharpe_ratio = self._calculate_sharpe_ratio(equity_df['returns'])
        
        # 最大回撤
        max_drawdown = self._calculate_max_drawdown(equity_df['equity'])
        
        # 胜率和盈亏比
        win_rate, profit_factor = self._calculate_win_metrics(trades_df)
        
        return BacktestResult(
            strategy_name=strategy_name,
            total_return=total_return,
            annualized_return=annualized_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=len(trades_df),
            equity_curve=equity_df['equity'],
            trades=trades_df,
            metrics={
                'total_return': f"{total_return:.2%}",
                'annualized_return': f"{annualized_return:.2%}",
                'sharpe_ratio': f"{sharpe_ratio:.2f}",
                'max_drawdown': f"{max_drawdown:.2%}",
                'win_rate': f"{win_rate:.2%}",
                'profit_factor': f"{profit_factor:.2f}",
                'total_trades': len(trades_df)
            }
        )
    
    def _calculate_sharpe_ratio(self, returns: pd.Series) -> float:
        """计算夏普比率"""
        if returns.std() == 0:
            return 0
        return (returns.mean() * 252) / (returns.std() * np.sqrt(252))
    
    def _calculate_max_drawdown(self, equity: pd.Series) -> float:
        """计算最大回撤"""
        cumulative = (1 + equity.pct_change()).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        return drawdown.min()
    
    def _calculate_win_metrics(self, trades: pd.DataFrame) -> tuple:
        """计算胜率和盈亏比"""
        if trades.empty:
            return 0, 0
        
        # 配对买卖交易
        buy_trades = trades[trades['action'] == 'BUY']
        sell_trades = trades[trades['action'] == 'SELL']
        
        if len(buy_trades) == 0 or len(sell_trades) == 0:
            return 0, 0
        
        # 计算每笔交易盈亏
        profits = []
        for i in range(min(len(buy_trades), len(sell_trades))):
            buy_price = buy_trades.iloc[i]['price']
            sell_price = sell_trades.iloc[i]['price']
            profit = (sell_price - buy_price) / buy_price
            profits.append(profit)
        
        profits = pd.Series(profits)
        winning_trades = profits[profits > 0]
        losing_trades = profits[profits < 0]
        
        win_rate = len(winning_trades) / len(profits) if len(profits) > 0 else 0
        
        avg_win = winning_trades.mean() if len(winning_trades) > 0 else 0
        avg_loss = abs(losing_trades.mean()) if len(losing_trades) > 0 else 1
        
        profit_factor = avg_win / avg_loss if avg_loss != 0 else 0
        
        return win_rate, profit_factor
    
    def plot_results(self, result: BacktestResult):
        """绘制回测结果"""
        fig, axes = plt.subplots(3, 1, figsize=(12, 10))
        
        # 权益曲线
        axes[0].plot(result.equity_curve.index, result.equity_curve.values)
        axes[0].set_title(f'Equity Curve - {result.strategy_name}')
        axes[0].set_ylabel('Equity')
        axes[0].grid(True)
        
        # 回撤
        equity = result.equity_curve
        cumulative = (1 + equity.pct_change()).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        
        axes[1].fill_between(drawdown.index, drawdown.values, 0, alpha=0.3, color='red')
        axes[1].set_title('Drawdown')
        axes[1].set_ylabel('Drawdown %')
        axes[1].grid(True)
        
        # 月度收益热力图
        monthly_returns = equity.resample('M').last().pct_change()
        monthly_pivot = monthly_returns.to_frame('returns').pivot_table(
            values='returns',
            index=monthly_returns.index.month,
            columns=monthly_returns.index.year
        )
        
        sns.heatmap(monthly_pivot, annot=True, fmt='.2%', cmap='RdYlGn', ax=axes[2])
        axes[2].set_title('Monthly Returns Heatmap')
        
        plt.tight_layout()
        return fig