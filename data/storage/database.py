import pandas as pd
import logging
from sqlalchemy import create_engine, text, MetaData, Table, Column
from sqlalchemy import String, Float, Integer, DateTime, BigInteger
from sqlalchemy.pool import QueuePool
from datetime import datetime
from config.settings import config

class DataStorage:
    """数据存储层"""
    
    def __init__(self):
        self.logger = logging.getLogger('DataStorage')
        self._init_database()
        
    def _init_database(self):
        """初始化数据库连接"""
        db_config = config.DB_CONFIG
        
        # 创建数据库引擎
        self.engine = create_engine(
            f"postgresql://{db_config['user']}:{db_config['password']}@"
            f"{db_config['host']}:{db_config['port']}/{db_config['database']}",
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            echo=False
        )
        
        # 创建表
        self._create_tables()
    
    def _create_tables(self):
        """创建数据表"""
        with self.engine.connect() as conn:
            # 创建K线数据表
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS market_bars (
                    id SERIAL PRIMARY KEY,
                    symbol VARCHAR(20) NOT NULL,
                    freq VARCHAR(10) NOT NULL,
                    datetime TIMESTAMP NOT NULL,
                    open DECIMAL(20,4),
                    high DECIMAL(20,4),
                    low DECIMAL(20,4),
                    close DECIMAL(20,4),
                    volume BIGINT,
                    amount DECIMAL(20,4),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(symbol, freq, datetime)
                );
                
                CREATE INDEX IF NOT EXISTS idx_bars_symbol_datetime 
                ON market_bars(symbol, datetime DESC);
                
                CREATE INDEX IF NOT EXISTS idx_bars_datetime 
                ON market_bars(datetime DESC);
            """))
            
            # 创建实时行情表
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS market_quotes (
                    id SERIAL PRIMARY KEY,
                    symbol VARCHAR(20) NOT NULL,
                    datetime TIMESTAMP NOT NULL,
                    price DECIMAL(20,4),
                    bid DECIMAL(20,4),
                    ask DECIMAL(20,4),
                    bid_volume BIGINT,
                    ask_volume BIGINT,
                    volume BIGINT,
                    amount DECIMAL(20,4),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE INDEX IF NOT EXISTS idx_quotes_symbol_datetime 
                ON market_quotes(symbol, datetime DESC);
            """))
            
            # 创建股票信息表
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS stock_info (
                    symbol VARCHAR(20) PRIMARY KEY,
                    name VARCHAR(100),
                    exchange VARCHAR(20),
                    industry VARCHAR(50),
                    list_date DATE,
                    total_shares BIGINT,
                    float_shares BIGINT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            
            conn.commit()
            
        self.logger.info("Database tables created/verified")
    
    async def save_bars(self, symbol: str, df: pd.DataFrame, freq: str = '1d'):
        """保存K线数据"""
        try:
            # 准备数据
            df_to_save = df.copy()
            df_to_save['symbol'] = symbol
            df_to_save['freq'] = freq
            df_to_save['datetime'] = df_to_save.index
            
            # 选择需要的列
            columns = ['symbol', 'freq', 'datetime', 'open', 'high', 'low', 'close', 'volume']
            if 'amount' in df_to_save.columns:
                columns.append('amount')
            
            df_to_save = df_to_save[columns]
            
            # 保存到数据库（使用upsert）
            with self.engine.connect() as conn:
                # 先删除已存在的数据
                conn.execute(
                    text("""
                        DELETE FROM market_bars 
                        WHERE symbol = :symbol 
                        AND freq = :freq 
                        AND datetime >= :start_date 
                        AND datetime <= :end_date
                    """),
                    {
                        'symbol': symbol,
                        'freq': freq,
                        'start_date': df_to_save['datetime'].min(),
                        'end_date': df_to_save['datetime'].max()
                    }
                )
                
                # 插入新数据
                df_to_save.to_sql(
                    'market_bars',
                    conn,
                    if_exists='append',
                    index=False,
                    method='multi'
                )
                
                conn.commit()
            
            self.logger.info(f"Saved {len(df_to_save)} bars for {symbol}")
            
        except Exception as e:
            self.logger.error(f"Failed to save bars: {e}")
    
    async def get_bars(
        self,
        symbol: str,
        start_date: datetime = None,
        end_date: datetime = None,
        freq: str = '1d'
    ) -> pd.DataFrame:
        """获取K线数据"""
        try:
            query = """
                SELECT datetime, open, high, low, close, volume, amount
                FROM market_bars
                WHERE symbol = :symbol AND freq = :freq
            """
            
            params = {'symbol': symbol, 'freq': freq}
            
            if start_date:
                query += " AND datetime >= :start_date"
                params['start_date'] = start_date
                
            if end_date:
                query += " AND datetime <= :end_date"
                params['end_date'] = end_date
            
            query += " ORDER BY datetime"
            
            df = pd.read_sql(
                query,
                self.engine,
                params=params,
                index_col='datetime'
            )
            
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to get bars: {e}")
            return pd.DataFrame()