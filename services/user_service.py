# -*- coding: utf-8 -*-
"""
用户管理服务
"""

from typing import Dict, List, Optional
from models.user import User, UserStatus
from storage.json_storage import JSONStorage


class UserService:
    """用户管理服务类"""
    
    def __init__(self, storage: JSONStorage):
        """
        初始化用户服务
        
        Args:
            storage: 数据存储实例
        """
        self.storage = storage
        self._users: Dict[str, User] = {}
        self._phone_to_id: Dict[str, str] = {}  # 手机号到ID的映射
        self._load_users()
    
    def _load_users(self):
        """加载用户数据"""
        data = self.storage.load('users')
        if data:
            self._users = {
                user['id']: User.from_dict(user) 
                for user in data
            }
            # 建立手机号映射
            self._phone_to_id = {
                user.phone: user.id 
                for user in self._users.values()
            }
    
    def _save_users(self):
        """保存用户数据"""
        data = [user.to_dict() for user in self._users.values()]
        self.storage.save('users', data)
    
    def register_user(self, phone: str, name: str = "", 
                       deposit: float = 0.0) -> User:
        """
        注册新用户
        
        Args:
            phone: 手机号
            name: 用户姓名
            deposit: 押金金额
            
        Returns:
            创建的用户对象
        """
        # 检查手机号是否已存在
        if phone in self._phone_to_id:
            raise ValueError(f"手机号 '{phone}' 已注册")
        
        # 验证手机号格式（简单验证）
        if not phone.isdigit() or len(phone) != 11:
            raise ValueError("请输入正确的11位手机号")
        
        user = User(phone, name, deposit)
        self._users[user.id] = user
        self._phone_to_id[phone] = user.id
        self._save_users()
        return user
    
    def get_user(self, user_id: str) -> Optional[User]:
        """
        根据ID获取用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户对象，不存在则返回None
        """
        return self._users.get(user_id)
    
    def get_user_by_phone(self, phone: str) -> Optional[User]:
        """
        根据手机号获取用户
        
        Args:
            phone: 手机号
            
        Returns:
            用户对象，不存在则返回None
        """
        user_id = self._phone_to_id.get(phone)
        if user_id:
            return self._users.get(user_id)
        return None
    
    def get_all_users(self) -> List[User]:
        """
        获取所有用户
        
        Returns:
            用户列表
        """
        return list(self._users.values())
    
    def get_users_by_status(self, status: UserStatus) -> List[User]:
        """
        根据状态获取用户
        
        Args:
            status: 用户状态
            
        Returns:
            符合条件的用户列表
        """
        return [
            user for user in self._users.values() 
            if user.status == status
        ]
    
    def update_user(self, user_id: str, **kwargs) -> Optional[User]:
        """
        更新用户信息
        
        Args:
            user_id: 用户ID
            **kwargs: 要更新的字段
            
        Returns:
            更新后的用户对象，不存在则返回None
        """
        user = self._users.get(user_id)
        if not user:
            return None
        
        # 检查手机号冲突
        if 'phone' in kwargs:
            new_phone = kwargs['phone']
            if new_phone in self._phone_to_id and self._phone_to_id[new_phone] != user_id:
                raise ValueError(f"手机号 '{new_phone}' 已被其他用户使用")
            
            # 更新手机号映射
            del self._phone_to_id[user.phone]
            self._phone_to_id[new_phone] = user_id
        
        # 更新字段
        allowed_fields = ['phone', 'name', 'current_rental_id']
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(user, key, value)
        
        user.updated_at = __import__('datetime').datetime.now().isoformat()
        self._save_users()
        return user
    
    def add_deposit(self, user_id: str, amount: float) -> bool:
        """
        用户缴纳押金
        
        Args:
            user_id: 用户ID
            amount: 押金金额
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        if amount <= 0:
            raise ValueError("押金金额必须大于0")
        
        success = user.add_deposit(amount)
        if success:
            self._save_users()
        return success
    
    def refund_deposit(self, user_id: str, amount: float) -> bool:
        """
        退还用户押金
        
        Args:
            user_id: 用户ID
            amount: 退还金额
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        if amount <= 0:
            raise ValueError("退还金额必须大于0")
        
        success = user.refund_deposit(amount)
        if success:
            self._save_users()
        return success
    
    def recharge_balance(self, user_id: str, amount: float) -> bool:
        """
        用户充值余额
        
        Args:
            user_id: 用户ID
            amount: 充值金额
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        if amount <= 0:
            raise ValueError("充值金额必须大于0")
        
        success = user.recharge_balance(amount)
        if success:
            self._save_users()
        return success
    
    def deduct_balance(self, user_id: str, amount: float) -> bool:
        """
        扣除用户余额
        
        Args:
            user_id: 用户ID
            amount: 扣除金额
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        if amount <= 0:
            raise ValueError("扣除金额必须大于0")
        
        success = user.deduct_balance(amount)
        if success:
            self._save_users()
        return success
    
    def record_rental(self, user_id: str) -> bool:
        """
        记录用户借用
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        user.record_rental()
        self._save_users()
        return True
    
    def record_overdue(self, user_id: str) -> bool:
        """
        记录用户逾期
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        user.record_overdue()
        self._save_users()
        return True
    
    def suspend_user(self, user_id: str) -> bool:
        """
        冻结用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        user.suspend()
        self._save_users()
        return True
    
    def activate_user(self, user_id: str) -> bool:
        """
        激活用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        user.activate()
        self._save_users()
        return True
    
    def add_to_blacklist(self, user_id: str) -> bool:
        """
        将用户加入黑名单
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        user.add_to_blacklist()
        self._save_users()
        return True
    
    def can_rent(self, user_id: str) -> bool:
        """
        检查用户是否可以借用雨伞
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否可以借用
        """
        user = self._users.get(user_id)
        if not user:
            return False
        return user.can_rent()
    
    def delete_user(self, user_id: str) -> bool:
        """
        删除用户
        
        Args:
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        user = self._users.get(user_id)
        if not user:
            return False
        
        # 检查是否有未归还的雨伞
        if user.current_rental_id:
            raise ValueError("用户有未归还的雨伞，无法删除")
        
        # 删除手机号映射
        if user.phone in self._phone_to_id:
            del self._phone_to_id[user.phone]
        
        del self._users[user_id]
        self._save_users()
        return True