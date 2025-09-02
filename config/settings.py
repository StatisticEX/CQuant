# config/settings.py
"""
配置管理 - 支持多环境配置
"""
import os
from pathlib import Path
from typing import Dict, Any
import yaml

class Config:
    """可扩展的配置系统"""

    # 数据源配置
    TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

    # 数据库配置
    DB_CONFIG = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", 5432)),
        "database": os.getenv("DB_NAME", "quant_db"),
        "user": os.getenv("DB_USER", "postgres"),
        "password": os.getenv("DB_PASSWORD", "password"),
    }

    # Redis配置
    REDIS_CONFIG = {
        "host": os.getenv("REDIS_HOST", "localhost"),
        "port": int(os.getenv("REDIS_PORT", 6379)),
        "db": 0,
    }

    # 数据配置
    DATA_CONFIG = {
        "default_start_date": "20200101",
        "default_end_date": "20231231",
        "cache_expire": 3600,  # 缓存过期时间（秒）
        "batch_size": 1000,  # 批量处理大小
    }

    def __init__(self, env: str = 'development'):
        self.env = env
        self.base_dir = Path(__file__).parent.parent
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        # 基础配置
        base_config = {
            'app': {
                'name': 'QuantPlatform',
                'version': '1.0.0',
                'debug': self.env == 'development'
            },
            'database': {
                'timeseries': {
                    'type': 'timescaledb',
                    'host': os.getenv('DB_HOST', 'localhost'),
                    'port': 5432,
                    'database': 'quant_db',
                    'user': 'quant_user',
                    'password': os.getenv('DB_PASSWORD', 'password')
                },
                'cache': {
                    'type': 'redis',
                    'host': os.getenv('REDIS_HOST', 'localhost'),
                    'port': 6379,
                    'db': 0
                }
            },
            'markets': {
                'a_share': {
                    'enabled': True,
                    'trading_hours': '09:30-11:30,13:00-15:00',
                    'timezone': 'Asia/Shanghai'
                },
                # 预留其他市场配置
                'us_stock': {'enabled': False},
                'crypto': {'enabled': False},
                'futures': {'enabled': False}
            },
            'strategies': {
                'max_concurrent': 10,
                'default_capital': 1000000
            },
            'risk': {
                'max_position_size': 0.1,
                'max_leverage': 1.0,
                'stop_loss': 0.02
            }
        }

        # 加载市场特定配置
        market_config_path = self.base_dir / 'config' / 'markets'
        if market_config_path.exists():
            for config_file in market_config_path.glob('*.yaml'):
                with open(config_file, 'r') as f:
                    market_name = config_file.stem
                    base_config['markets'][market_name].update(
                        yaml.safe_load(f)
                    )

        return base_config

    def get(self, key: str, default=None):
        """获取配置项"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            value = value.get(k, default)
            if value is None:
                return default
        return value

# 全局配置实例
config = Config(env=os.getenv('ENV', 'development'))
