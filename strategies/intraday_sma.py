from vnpy.app.cta_strategy import CtaTemplate
from vnpy.trader.object import BarData

class IntradaySmaStrategy(CtaTemplate):
    author = "YourName"

    fast_window = 5
    slow_window = 20
    fixed_size = 1

    parameters = ["fast_window", "slow_window", "fixed_size"]
    variables = ["fast_ma0", "slow_ma0"]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        self.close_array = []

    def on_init(self):
        """策略初始化"""
        self.write_log("策略初始化")
        self.load_bar(10)

    def on_start(self):
        self.write_log("策略启动")

    def on_stop(self):
        self.write_log("策略停止")

    def on_bar(self, bar: BarData):
        self.close_array.append(bar.close_price)
        if len(self.close_array) < self.slow_window:
            return

        fast_ma = sum(self.close_array[-self.fast_window:]) / self.fast_window
        slow_ma = sum(self.close_array[-self.slow_window:]) / self.slow_window

        if fast_ma > slow_ma and self.pos == 0:
            self.buy(bar.close_price, self.fixed_size)
        elif fast_ma < slow_ma and self.pos > 0:
            self.sell(bar.close_price, abs(self.pos))

        self.put_event()