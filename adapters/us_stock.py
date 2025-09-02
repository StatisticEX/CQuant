class USStockAdapter(MarketAdapter):
    """美股市场适配器"""
    
    def get_trading_hours(self) -> Dict:
        return {
            'pre_market': '04:00-09:30',
            'regular': '09:30-16:00',
            'after_hours': '16:00-20:00',
            'timezone': 'America/New_York'
        }
    
    def validate_order(self, order: Dict) -> bool:
        # PDT规则检查
        if self._is_pattern_day_trader(order):
            return self._check_pdt_requirements(order)
        return True