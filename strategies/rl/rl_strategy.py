"""
强化学习策略
"""
import gym
import numpy as np
from stable_baselines3 import PPO, A2C, SAC

class RLTradingEnvironment(gym.Env):
    """强化学习交易环境"""
    
    def __init__(self, data: pd.DataFrame):
        super().__init__()
        self.data = data
        self.current_step = 0
        
        # 动作空间: 买入/卖出/持有
        self.action_space = gym.spaces.Discrete(3)
        
        # 观察空间: 价格、技术指标等
        self.observation_space = gym.spaces.Box(
            low=-np.inf, high=np.inf,
            shape=(50,), dtype=np.float32
        )
        
    def step(self, action):
        """执行动作"""
        # 计算奖励
        reward = self._calculate_reward(action)
        
        # 更新状态
        self.current_step += 1
        done = self.current_step >= len(self.data) - 1
        
        # 获取新观察
        obs = self._get_observation()
        
        return obs, reward, done, {}
    
    def reset(self):
        """重置环境"""
        self.current_step = 0
        return self._get_observation()