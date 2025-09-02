# adapters/crypto.py
class CryptoAdapter(MarketAdapter):
    """加密货币市场适配器"""
    
    def get_trading_hours(self) -> Dict:
        return {
            'regular': '00:00-23:59',  # 24/7交易
            'timezone': 'UTC'
        }
    
    def normalize_symbol(self, symbol: str) -> str:
        # BTC/USDT -> BTCUSDT
        return symbol.replace('/', '')