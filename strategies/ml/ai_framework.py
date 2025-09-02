"""
AI策略框架 - 支持多种机器学习模型
"""
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from typing import Dict, List
import lightgbm as lgb
from transformers import AutoModel

class AIStrategyFramework:
    """AI策略框架"""
    
    def __init__(self, model_type: str = 'ensemble'):
        self.model_type = model_type
        self.models = {}
        self._init_models()
    
    def _init_models(self):
        """初始化模型"""
        if self.model_type == 'lgb':
            self.models['predictor'] = LightGBMPredictor()
        elif self.model_type == 'lstm':
            self.models['predictor'] = LSTMPredictor()
        elif self.model_type == 'transformer':
            self.models['predictor'] = TransformerPredictor()
        elif self.model_type == 'ensemble':
            self.models = {
                'lgb': LightGBMPredictor(),
                'lstm': LSTMPredictor(),
                'transformer': TransformerPredictor()
            }

class LSTMPredictor(nn.Module):
    """LSTM预测模型"""
    
    def __init__(self, input_dim=50, hidden_dim=128, num_layers=3):
        super().__init__()
        self.lstm = nn.LSTM(
            input_dim, hidden_dim, num_layers,
            batch_first=True, dropout=0.2
        )
        self.attention = nn.MultiheadAttention(hidden_dim, 8)
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 3)  # 买入/持有/卖出
        )
        
    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        output = self.fc(attn_out[:, -1, :])
        return torch.softmax(output, dim=1)

class TransformerPredictor(nn.Module):
    """Transformer预测模型"""
    
    def __init__(self, d_model=512, nhead=8, num_layers=6):
        super().__init__()
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model, nhead),
            num_layers
        )
        self.classifier = nn.Linear(d_model, 3)
        
    def forward(self, x):
        transformer_out = self.transformer(x)
        return self.classifier(transformer_out)
