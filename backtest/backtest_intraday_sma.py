from vnpy.app.cta_backtester import BacktesterEngine
from datetime import datetime

engine = BacktesterEngine()
engine.set_parameters(
    vt_symbol="000001.SZ",
    interval="1m",
    start=datetime(2023, 1, 1),
    end=datetime(2023, 2, 1),
    rate=0.00012,
    slippage=0.002,
    size=100,
    pricetick=0.01,
    capital=1_000_000,
)

engine.add_strategy("IntradaySmaStrategy", {"fast_window": 5, "slow_window": 20})

engine.load_data()
engine.run_backtesting()
engine.calculate_result()
engine.calculate_statistics()
engine.show_chart()