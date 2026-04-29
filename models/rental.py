# -*- coding: utf-8 -*-
"""
借用记录模型
"""

import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class RentalStatus(str, Enum):
    """借用状态枚举"""
    ACTIVE = 'active'        # 进行中
    COMPLETED = 'completed'  # 已完成
    OVERDUE = 'overdue'      # 已逾期


class Rental:
    """借用记录类"""
    
    # 借用费用配置
    FREE_HOURS = 2.0  # 免费时长（小时）
    HOURLY_RATE = 1.0  # 每小时费率
    MAX_DAILY_RATE = 10.0  # 每日最高费用
    OVERDUE_THRESHOLD_HOURS = 24.0  # 逾期阈值（小时）
    
    # 逾期费用配置（已迁移至OverdueService）
    # 这里保留基础配置用于向后兼容
    BASE_OVERDUE_PENALTY = 20.0  # 基础违约金
    DAILY_OVERDUE_RATE = 5.0     # 每日逾期费用
    MAX_OVERDUE_FEE = 99.0       # 逾期费用上限
    
    def __init__(self, user_id: str, umbrella_id: str, location_id: str):
        """
        初始化借用记录
        
        Args:
            user_id: 用户ID
            umbrella_id: 雨伞ID
            location_id: 借伞点位ID
        """
        self.id = str(uuid.uuid4())
        self.user_id = user_id
        self.umbrella_id = umbrella_id
        self.borrow_location_id = location_id
        self.return_location_id: Optional[str] = None
        
        self.borrow_time = datetime.now().isoformat()
        self.return_time: Optional[str] = None
        
        self.status = RentalStatus.ACTIVE
        self.rental_duration: Optional[float] = None  # 借用时长（小时）
        self.rental_fee = 0.0  # 借用费用（不含逾期）
        self.overdue_fee = 0.0  # 逾期费用
        self.total_fee = 0.0  # 总费用
        self.is_paid = False
        
        # 逾期相关字段（用于记录逾期状态）
        self.is_overdue_recorded = False  # 是否已创建逾期记录
        self.last_overdue_check_time: Optional[str] = None  # 最后检查逾期时间
        
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def calculate_duration(self) -> float:
        """
        计算借用时长
        
        Returns:
            借用时长（小时）
        """
        if not self.return_time:
            borrow_dt = datetime.fromisoformat(self.borrow_time)
            current_dt = datetime.now()
            duration = (current_dt - borrow_dt).total_seconds() / 3600.0
            return duration
        else:
            borrow_dt = datetime.fromisoformat(self.borrow_time)
            return_dt = datetime.fromisoformat(self.return_time)
            duration = (return_dt - borrow_dt).total_seconds() / 3600.0
            return duration
    
    def calculate_rental_fee(self) -> float:
        """
        计算借用费用（不含逾期费用）
        
        Returns:
            借用费用
        """
        duration = self.calculate_duration()
        
        if duration <= self.FREE_HOURS:
            return 0.0
        
        chargeable_hours = duration - self.FREE_HOURS
        days = int(duration // 24) + 1
        
        # 按小时计算
        hourly_fee = chargeable_hours * self.HOURLY_RATE
        
        # 应用每日上限
        daily_capped_fee = min(days * self.MAX_DAILY_RATE, hourly_fee)
        
        return max(hourly_fee, daily_capped_fee)
    
    def calculate_overdue_fee(self, overdue_service=None) -> float:
        """
        计算逾期费用
        
        Args:
            overdue_service: 逾期服务实例（可选，用于精确计算）
            
        Returns:
            逾期费用
        """
        duration = self.calculate_duration()
        
        if duration <= self.OVERDUE_THRESHOLD_HOURS:
            return 0.0
        
        overdue_hours = duration - self.OVERDUE_THRESHOLD_HOURS
        
        # 如果有逾期服务，使用其计算逻辑
        if overdue_service:
            fee_info = overdue_service.calculate_expected_overdue_fee(overdue_hours)
            return fee_info['total_fee']
        
        # 否则使用简单计算（向后兼容）
        base_fee = self.BASE_OVERDUE_PENALTY
        daily_fee = (overdue_hours / 24.0) * self.DAILY_OVERDUE_RATE
        total_overdue = base_fee + daily_fee
        
        return min(total_overdue, self.MAX_OVERDUE_FEE)
    
    def calculate_fees(self, overdue_service=None) -> tuple:
        """
        计算所有费用
        
        Args:
            overdue_service: 逾期服务实例（可选）
            
        Returns:
            (借用费用, 逾期费用, 总费用)
        """
        rental_fee = self.calculate_rental_fee()
        overdue_fee = self.calculate_overdue_fee(overdue_service)
        total_fee = rental_fee + overdue_fee
        
        return rental_fee, overdue_fee, total_fee
    
    def return_umbrella(self, location_id: str) -> bool:
        """
        归还雨伞
        
        Args:
            location_id: 归还点位ID
            
        Returns:
            是否归还成功
        """
        if self.status != RentalStatus.ACTIVE:
            return False
        
        self.return_location_id = location_id
        self.return_time = datetime.now().isoformat()
        
        self.rental_duration = self.calculate_duration()
        
        # 根据是否逾期设置状态
        if self.rental_duration > self.OVERDUE_THRESHOLD_HOURS:
            self.status = RentalStatus.OVERDUE
        else:
            self.status = RentalStatus.COMPLETED
        
        self.updated_at = datetime.now().isoformat()
        return True
    
    def calculate_and_set_fees(self, overdue_service=None):
        """
        计算并设置费用
        
        Args:
            overdue_service: 逾期服务实例（可选）
        """
        self.rental_fee, self.overdue_fee, self.total_fee = self.calculate_fees(overdue_service)
    
    def mark_as_paid(self):
        """标记为已支付"""
        self.is_paid = True
        self.updated_at = datetime.now().isoformat()
    
    def is_overdue(self) -> bool:
        """
        检查是否逾期
        
        Returns:
            是否逾期
        """
        duration = self.calculate_duration()
        return duration > self.OVERDUE_THRESHOLD_HOURS
    
    def get_overdue_hours(self) -> float:
        """
        获取逾期时长
        
        Returns:
            逾期时长（小时），未逾期返回0
        """
        duration = self.calculate_duration()
        if duration <= self.OVERDUE_THRESHOLD_HOURS:
            return 0.0
        return duration - self.OVERDUE_THRESHOLD_HOURS
    
    def mark_overdue_recorded(self):
        """标记逾期记录已创建"""
        self.is_overdue_recorded = True
        self.last_overdue_check_time = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'user_id': self.user_id,
            'umbrella_id': self.umbrella_id,
            'borrow_location_id': self.borrow_location_id,
            'return_location_id': self.return_location_id,
            'borrow_time': self.borrow_time,
            'return_time': self.return_time,
            'status': self.status,
            'rental_duration': self.rental_duration,
            'rental_fee': self.rental_fee,
            'overdue_fee': self.overdue_fee,
            'total_fee': self.total_fee,
            'is_paid': self.is_paid,
            'is_overdue_recorded': self.is_overdue_recorded,
            'last_overdue_check_time': self.last_overdue_check_time,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Rental':
        """
        从字典创建借用记录对象
        
        Args:
            data: 字典数据
            
        Returns:
            借用记录对象
        """
        rental = cls.__new__(cls)
        
        rental.id = data['id']
        rental.user_id = data['user_id']
        rental.umbrella_id = data['umbrella_id']
        rental.borrow_location_id = data['borrow_location_id']
        rental.return_location_id = data.get('return_location_id')
        
        rental.borrow_time = data['borrow_time']
        rental.return_time = data.get('return_time')
        
        rental.status = RentalStatus(data['status']) if isinstance(data['status'], str) else data['status']
        rental.rental_duration = data.get('rental_duration')
        rental.rental_fee = data.get('rental_fee', 0.0)
        rental.overdue_fee = data.get('overdue_fee', 0.0)
        rental.total_fee = data.get('total_fee', 0.0)
        rental.is_paid = data.get('is_paid', False)
        
        rental.is_overdue_recorded = data.get('is_overdue_recorded', False)
        rental.last_overdue_check_time = data.get('last_overdue_check_time')
        
        rental.created_at = data['created_at']
        rental.updated_at = data['updated_at']
        
        return rental