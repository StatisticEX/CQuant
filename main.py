import json
from datetime import datetime
from utils.data_loader import get_stock_minute_data, save_csv

# ===== 回测引擎 =====
from vnpy.app.cta_backtester import BacktesterEngine

# ===== 引擎配置 =====
from strategies.intraday_sma import IntradaySmaStrategy  # 导入策略类

def run_backtest(config):
    engine = BacktesterEngine()
    engine.set_parameters(
        vt_symbol=config["symbol"],
        interval=config["interval"],
        start=datetime.fromisoformat(config["start_date"]),
        end=datetime.fromisoformat(config["end_date"]),
        rate=0.00012,         # 手续费
        slippage=0.002,       # 滑点
        size=100,             # 合约乘数
        pricetick=0.01,       # 最小价格变动
        capital=1_000_000,    # 初始资金
    )

    engine.add_strategy(config["strategy"], config["strategy_params"])
    engine.load_data()
    engine.run_backtesting()
    engine.calculate_result()
    engine.calculate_statistics()
    engine.show_chart()

def prepare_data(config):
    print(f"拉取 {config['symbol']} 从 {config['start_date']} 到 {config['end_date']} 的分钟数据...")
    df = get_stock_minute_data(
        symbol=config['symbol'].replace('.SZ', '').replace('.SH', ''), 
        start=config['start_date'], 
        end=config['end_date'], 
        period='1'
    )
    save_csv(df, config["data_path"])
    print(f"数据已保存至 {config['data_path']}")

if __name__ == "__main__":
    # 读取配置
    with open("config.json", "r") as f:
        config = json.load(f)

    if config["mode"] == "backtest":
        prepare_data(config)   # 获取并保存数据
        run_backtest(config)
    elif config["mode"] == "paper":
        print("TODO: 实现模拟交易（PaperTrade）模式")
    elif config["mode"] == "live":
        print("TODO: 实现实盘交易（LiveTrade）模式")
    else:
        print("未知模式，请检查 config.json 中的 mode 设置")