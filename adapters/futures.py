class FuturesAdapter(MarketAdapter):
    """期货市场适配器"""
    
    def __init__(self, config: Dict):
        super().__init__(config)
        self.margin_requirements = {}
        
    def calculate_margin(self, order: Dict) -> float:
        """计算保证金要求"""
        contract = order['symbol']
        return self.margin_requirements.get(contract, 0.1)