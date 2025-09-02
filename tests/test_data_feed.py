import asyncio
import pytest
import sys
from datetime import datetime, timedelta

sys.path.append('..')

from data.manager import DataManager

@pytest.mark.asyncio
async def test_data_manager():
    """测试数据管理器"""
    
    # 初始化
    manager = DataManager()
    await manager.initialize()
    
    # 测试获取单个股票数据
    symbol = '000001.SZ'  # 平安银行
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    # 获取日线数据
    df = await manager.get_bars(
        symbol=symbol,
        freq='1d',
        start_date=start_date,
        end_date=end_date,
        source='akshare'  # 使用免费数据源
    )
    
    print(f"\n{symbol} 日线数据:")
    print(df.head())
    print(f"数据shape: {df.shape}")
    
    # 获取实时行情
    quotes = await manager.get_realtime_quotes(['000001', '000002'])
    print("\n实时行情:")
    print(quotes)
    
    # 批量更新数据
    symbols = ['000001.SZ', '000002.SZ', '600000.SH']
    success = await manager.update_symbols_data(symbols, days_back=10)
    print(f"\n批量更新完成: {success}/{len(symbols)}")

if __name__ == "__main__":
    asyncio.run(test_data_manager())