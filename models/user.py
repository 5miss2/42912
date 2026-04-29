# -*- coding: utf-8 -*-
"""
用户模型
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional


class UserStatus(str, Enum):
    """用户状态枚举"""
    ACTIVE = 'active'      # 正常
    SUSPENDED = 'suspended'  # 冻结
    BLACKLISTED = 'blacklisted'  # 黑名单


class User:
    """用户类"""
    
    def __init__(self, phone: str, name: str = "", deposit: float = 0.0):
        """
        初始化用户
        
        Args:
            phone: 手机号
            name: 用户姓名
            deposit: 押金金额
        """
        self.id = str(uuid.uuid4())
        self.phone = phone
        self.name = name
        self.deposit = deposit
        self.balance = 0.0  # 账户余额（用于扣费）
        self.status = UserStatus.ACTIVE
        self.rental_count = 0  # 借用次数
        self.overdue_count = 0  # 逾期次数
        self.total_spent = 0.0  # 总消费金额
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.current_rental_id: Optional[str] = None  # 当前借用记录ID
    
    def add_deposit(self, amount: float) -> bool:
        """
        缴纳押金
        
        Args:
            amount: 押金金额
            
        Returns:
            是否操作成功
        """
        if amount <= 0:
            return False
        self.deposit += amount
        self.updated_at = datetime.now().isoformat()
        return True
    
    def refund_deposit(self, amount: float) -> bool:
        """
        退还押金
        
        Args:
            amount: 退还金额
            
        Returns:
            是否操作成功
        """
        if amount <= 0 or amount > self.deposit:
            return False
        # 检查是否有未归还的雨伞
        if self.current_rental_id:
            return False
        self.deposit -= amount
        self.updated_at = datetime.now().isoformat()
        return True
    
    def recharge_balance(self, amount: float) -> bool:
        """
        充值余额
        
        Args:
            amount: 充值金额
            
        Returns:
            是否操作成功
        """
        if amount <= 0:
            return False
        self.balance += amount
        self.updated_at = datetime.now().isoformat()
        return True
    
    def deduct_balance(self, amount: float) -> bool:
        """
        扣除余额
        
        Args:
            amount: 扣除金额
            
        Returns:
            是否操作成功
        """
        if amount <= 0:
            return False
        # 优先扣除余额，不足部分从押金扣除
        total_available = self.balance + self.deposit
        if total_available < amount:
            return False
        
        if self.balance >= amount:
            self.balance -= amount
        else:
            remaining = amount - self.balance
            self.balance = 0
            self.deposit -= remaining
        
        self.total_spent += amount
        self.updated_at = datetime.now().isoformat()
        return True
    
    def record_rental(self):
        """记录借用"""
        self.rental_count += 1
        self.updated_at = datetime.now().isoformat()
    
    def record_overdue(self):
        """记录逾期"""
        self.overdue_count += 1
        self.updated_at = datetime.now().isoformat()
    
    def suspend(self):
        """冻结用户"""
        self.status = UserStatus.SUSPENDED
        self.updated_at = datetime.now().isoformat()
    
    def activate(self):
        """激活用户"""
        self.status = UserStatus.ACTIVE
        self.updated_at = datetime.now().isoformat()
    
    def add_to_blacklist(self):
        """加入黑名单"""
        self.status = UserStatus.BLACKLISTED
        self.updated_at = datetime.now().isoformat()
    
    def can_rent(self) -> bool:
        """
        检查用户是否可以借用
        
        Returns:
            是否可以借用
        """
        # 检查状态
        if self.status != UserStatus.ACTIVE:
            return False
        
        # 检查是否有未归还的雨伞
        if self.current_rental_id:
            return False
        
        # 检查押金是否足够（至少需要99元押金）
        if self.deposit < 99.0:
            return False
        
        return True
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'phone': self.phone,
            'name': self.name,
            'deposit': self.deposit,
            'balance': self.balance,
            'status': self.status,
            'rental_count': self.rental_count,
            'overdue_count': self.overdue_count,
            'total_spent': self.total_spent,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'current_rental_id': self.current_rental_id
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """
        从字典创建用户对象
        
        Args:
            data: 字典数据
            
        Returns:
            用户对象
        """
        user = cls(
            phone=data['phone'],
            name=data.get('name', ''),
            deposit=data.get('deposit', 0.0)
        )
        user.id = data['id']
        user.balance = data.get('balance', 0.0)
        user.status = UserStatus(data['status']) if isinstance(data['status'], str) else data['status']
        user.rental_count = data.get('rental_count', 0)
        user.overdue_count = data.get('overdue_count', 0)
        user.total_spent = data.get('total_spent', 0.0)
        user.created_at = data['created_at']
        user.updated_at = data['updated_at']
        user.current_rental_id = data.get('current_rental_id')
        return user