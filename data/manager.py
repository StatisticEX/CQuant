import asyncio
import json
import redis
import logging
import pandas as pd
from typing import Dict, List, Optional, Union
from datetime import datetime
from .base import DataFeed
# from .feeds.tushare_feed import TushareFeed
from .feeds.akshare_feed import AkShareFeed
from .storage.database import DataStorage
from config.settings import config

class DataManager:
    """数据管理器 - 统一管理所有数据源"""
    
    def __init__(self):
        self.feeds = {}
        self.storage = DataStorage()
        self.cache = redis.Redis(
            host=config.REDIS_CONFIG['host'],
            port=config.REDIS_CONFIG['port'],
            db=config.REDIS_CONFIG['db'],
            decode_responses=True
        )
        self.logger = logging.getLogger('DataManager')
        
    async def initialize(self):
        """初始化数据管理器"""
        # 注册数据源
        # await self.register_feed('tushare', TushareFeed())
        await self.register_feed('akshare', AkShareFeed())
        
        # 连接所有数据源
        for name, feed in self.feeds.items():
            connected = await feed.connect()
            if connected:
                self.logger.info(f"Feed {name} connected")
            else:
                self.logger.warning(f"Feed {name} failed to connect")
    
    async def register_feed(self, name: str, feed: DataFeed):
        """注册数据源"""
        self.feeds[name] = feed
        self.logger.info(f"Registered feed: {name}")
    
    async def get_bars(
        self,
        symbol: str,
        freq: str = '1d',
        start_date: Union[str, datetime] = None,
        end_date: Union[str, datetime] = None,
        source: str = 'auto',
        use_cache: bool = True
    ) -> pd.DataFrame:
        """
        获取K线数据
        
        Parameters:
        -----------
        symbol: 股票代码
        freq: 频率
        start_date: 开始日期
        end_date: 结束日期
        source: 数据源 ('tushare', 'akshare', 'auto')
        use_cache: 是否使用缓存
        """
        
        # 构建缓存键
        cache_key = f"bars:{symbol}:{freq}:{start_date}:{end_date}"
        
        # 尝试从缓存获取
        if use_cache:
            cached_data = self.cache.get(cache_key)
            if cached_data:
                self.logger.info(f"Got data from cache: {cache_key}")
                return pd.read_json(cached_data)
        
        # 尝试从数据库获取
        db_data = await self.storage.get_bars(symbol, start_date, end_date)
        if not db_data.empty:
            self.logger.info(f"Got data from database: {symbol}")
            # 更新缓存
            self.cache.setex(
                cache_key,
                config.DATA_CONFIG['cache_expire'],
                db_data.to_json()
            )
            return db_data
        
        # 从数据源获取
        df = await self._fetch_from_feed(
            symbol, freq, start_date, end_date, source
        )
        
        if not df.empty:
            # 保存到数据库
            await self.storage.save_bars(symbol, df)
            
            # 更新缓存
            self.cache.setex(
                cache_key,
                config.DATA_CONFIG['cache_expire'],
                df.to_json()
            )
        
        return df
    
    async def _fetch_from_feed(
        self,
        symbol: str,
        freq: str,
        start_date: Union[str, datetime],
        end_date: Union[str, datetime],
        source: str
    ) -> pd.DataFrame:
        """从数据源获取数据"""
        
        # 自动选择数据源
        if source == 'auto':
            # 优先使用tushare（如果有token）
            if config.TUSHARE_TOKEN and 'tushare' in self.feeds:
                source = 'tushare'
            elif 'akshare' in self.feeds:
                source = 'akshare'
            else:
                self.logger.error("No available data feed")
                return pd.DataFrame()
        
        # 获取指定数据源
        feed = self.feeds.get(source)
        if not feed:
            self.logger.error(f"Feed {source} not found")
            return pd.DataFrame()
        
        # 确保已连接
        if not feed.is_connected:
            await feed.connect()
        
        # 获取数据
        df = await feed.get_bars(symbol, freq, start_date, end_date)
        
        return df
    
    async def get_realtime_quotes(
        self,
        symbols: Union[str, List[str]],
        source: str = 'auto'
    ) -> pd.DataFrame:
        """获取实时行情"""
        
        # 选择数据源
        if source == 'auto':
            source = 'akshare' if 'akshare' in self.feeds else 'tushare'
        
        feed = self.feeds.get(source)
        if not feed:
            self.logger.error(f"Feed {source} not found")
            return pd.DataFrame()
        
        # 获取实时数据
        df = await feed.get_realtime_quote(symbols)
        
        # 缓存实时数据（短期）
        if not df.empty:
            for _, row in df.iterrows():
                cache_key = f"quote:{row['symbol']}"
                self.cache.setex(
                    cache_key,
                    60,  # 60秒过期
                    row.to_json()
                )
        
        return df
    
    async def update_symbols_data(
        self,
        symbols: List[str],
        freq: str = '1d',
        days_back: int = 30
    ):
        """批量更新股票数据"""
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        tasks = []
        for symbol in symbols:
            task = self.get_bars(
                symbol=symbol,
                freq=freq,
                start_date=start_date,
                end_date=end_date,
                use_cache=False  # 强制更新
            )
            tasks.append(task)
        
        # 并发获取数据
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success = 0
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error(f"Failed to update {symbols[i]}: {result}")
            elif not result.empty:
                success += 1
        
        self.logger.info(f"Updated {success}/{len(symbols)} symbols")
        
        return success