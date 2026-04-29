# -*- coding: utf-8 -*-
"""
逾期记录模型
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional


class OverdueLevel(str, Enum):
    """逾期等级枚举"""
    LEVEL_1 = 'level_1'  # 1-3天：轻度逾期
    LEVEL_2 = 'level_2'  # 4-7天：中度逾期
    LEVEL_3 = 'level_3'  # 8-14天：重度逾期
    LEVEL_4 = 'level_4'  # 15天以上：严重逾期


class OverdueActionType(str, Enum):
    """逾期处理动作类型"""
    AUTO_DEDUCT = 'auto_deduct'        # 自动扣费
    REMINDER_SENT = 'reminder_sent'    # 发送提醒
    USER_SUSPENDED = 'user_suspended'  # 冻结用户
    BLACKLISTED = 'blacklisted'        # 加入黑名单
    UMBRELLA_RECOVERY = 'umbrella_recovery'  # 雨伞追回


class OverdueRecord:
    """逾期记录类"""
    
    def __init__(self, rental_id: str, user_id: str, umbrella_id: str,
                 overdue_hours: float):
        """
        初始化逾期记录
        
        Args:
            rental_id: 借用记录ID
            user_id: 用户ID
            umbrella_id: 雨伞ID
            overdue_hours: 逾期时长（小时）
        """
        self.id = str(uuid.uuid4())
        self.rental_id = rental_id
        self.user_id = user_id
        self.umbrella_id = umbrella_id
        
        self.overdue_start_time = datetime.now().isoformat()
        self.initial_overdue_hours = overdue_hours
        self.current_overdue_hours = overdue_hours
        
        # 逾期等级
        self.overdue_level = self._calculate_level(overdue_hours)
        
        # 费用相关
        self.base_overdue_fee = 0.0  # 基础违约金
        self.daily_overdue_fee = 0.0  # 按天累加的逾期费用
        self.total_overdue_fee = 0.0  # 总逾期费用
        self.collected_fee = 0.0  # 已收取费用
        
        # 处理记录
        self.reminder_count = 0  # 提醒次数
        self.last_reminder_time: Optional[str] = None
        self.actions: List[dict] = []  # 处理动作记录
        
        # 状态
        self.is_resolved = False
        self.resolved_time: Optional[str] = None
        self.resolution_type: Optional[str] = None  # returned, compensated, written_off
        
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def _calculate_level(self, hours: float) -> OverdueLevel:
        """
        根据逾期时长计算逾期等级
        
        Args:
            hours: 逾期时长（小时）
            
        Returns:
            逾期等级
        """
        days = hours / 24.0
        if days <= 3:
            return OverdueLevel.LEVEL_1
        elif days <= 7:
            return OverdueLevel.LEVEL_2
        elif days <= 14:
            return OverdueLevel.LEVEL_3
        else:
            return OverdueLevel.LEVEL_4
    
    def update_overdue_status(self, current_hours: float):
        """
        更新逾期状态
        
        Args:
            current_hours: 当前逾期时长
        """
        self.current_overdue_hours = current_hours
        self.overdue_level = self._calculate_level(current_hours)
        self.updated_at = datetime.now().isoformat()
    
    def add_fee(self, base_fee: float, daily_fee: float):
        """
        添加逾期费用
        
        Args:
            base_fee: 基础违约金
            daily_fee: 按天累加费用
        """
        self.base_overdue_fee = base_fee
        self.daily_overdue_fee = daily_fee
        self.total_overdue_fee = base_fee + daily_fee
        self.updated_at = datetime.now().isoformat()
    
    def record_collection(self, amount: float):
        """
        记录收费
        
        Args:
            amount: 收取金额
        """
        self.collected_fee += amount
        self.updated_at = datetime.now().isoformat()
    
    def record_reminder(self):
        """记录发送提醒"""
        self.reminder_count += 1
        self.last_reminder_time = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def record_action(self, action_type: OverdueActionType, description: str,
                      amount: Optional[float] = None):
        """
        记录处理动作
        
        Args:
            action_type: 动作类型
            description: 动作描述
            amount: 涉及金额（如有）
        """
        action = {
            'action_type': action_type.value,
            'description': description,
            'amount': amount,
            'timestamp': datetime.now().isoformat()
        }
        self.actions.append(action)
        self.updated_at = datetime.now().isoformat()
    
    def resolve(self, resolution_type: str):
        """
        标记逾期已解决
        
        Args:
            resolution_type: 解决类型
        """
        self.is_resolved = True
        self.resolved_time = datetime.now().isoformat()
        self.resolution_type = resolution_type
        self.updated_at = datetime.now().isoformat()
    
    def get_overdue_days(self) -> float:
        """
        获取逾期天数
        
        Returns:
            逾期天数
        """
        return self.current_overdue_hours / 24.0
    
    def get_remaining_fee(self) -> float:
        """
        获取剩余未收费用
        
        Returns:
            剩余费用
        """
        return self.total_overdue_fee - self.collected_fee
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'rental_id': self.rental_id,
            'user_id': self.user_id,
            'umbrella_id': self.umbrella_id,
            'overdue_start_time': self.overdue_start_time,
            'initial_overdue_hours': self.initial_overdue_hours,
            'current_overdue_hours': self.current_overdue_hours,
            'overdue_level': self.overdue_level,
            'base_overdue_fee': self.base_overdue_fee,
            'daily_overdue_fee': self.daily_overdue_fee,
            'total_overdue_fee': self.total_overdue_fee,
            'collected_fee': self.collected_fee,
            'reminder_count': self.reminder_count,
            'last_reminder_time': self.last_reminder_time,
            'actions': self.actions,
            'is_resolved': self.is_resolved,
            'resolved_time': self.resolved_time,
            'resolution_type': self.resolution_type,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'OverdueRecord':
        """
        从字典创建逾期记录对象
        
        Args:
            data: 字典数据
            
        Returns:
            逾期记录对象
        """
        # 创建临时对象
        record = cls.__new__(cls)
        
        record.id = data['id']
        record.rental_id = data['rental_id']
        record.user_id = data['user_id']
        record.umbrella_id = data['umbrella_id']
        
        record.overdue_start_time = data['overdue_start_time']
        record.initial_overdue_hours = data['initial_overdue_hours']
        record.current_overdue_hours = data['current_overdue_hours']
        
        record.overdue_level = OverdueLevel(data['overdue_level']) if isinstance(data['overdue_level'], str) else data['overdue_level']
        
        record.base_overdue_fee = data.get('base_overdue_fee', 0.0)
        record.daily_overdue_fee = data.get('daily_overdue_fee', 0.0)
        record.total_overdue_fee = data.get('total_overdue_fee', 0.0)
        record.collected_fee = data.get('collected_fee', 0.0)
        
        record.reminder_count = data.get('reminder_count', 0)
        record.last_reminder_time = data.get('last_reminder_time')
        record.actions = data.get('actions', [])
        
        record.is_resolved = data.get('is_resolved', False)
        record.resolved_time = data.get('resolved_time')
        record.resolution_type = data.get('resolution_type')
        
        record.created_at = data['created_at']
        record.updated_at = data['updated_at']
        
        return record