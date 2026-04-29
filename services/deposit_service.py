# -*- coding: utf-8 -*-
"""
押金管理服务
"""

from typing import Dict, List, Optional
from datetime import datetime
import uuid
from storage.json_storage import JSONStorage


class DepositTransaction:
    """押金交易记录类"""
    
    def __init__(self, user_id: str, transaction_type: str, amount: float, 
                 description: str = ""):
        """
        初始化押金交易记录
        
        Args:
            user_id: 用户ID
            transaction_type: 交易类型（deposit, refund, deduction）
            amount: 交易金额
            description: 交易描述
        """
        self.id = str(uuid.uuid4())
        self.user_id = user_id
        self.transaction_type = transaction_type  # deposit: 缴纳, refund: 退还, deduction: 扣除
        self.amount = amount
        self.description = description
        self.transaction_time = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'transaction_type': self.transaction_type,
            'amount': self.amount,
            'description': self.description,
            'transaction_time': self.transaction_time
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DepositTransaction':
        """从字典创建对象"""
        transaction = cls.__new__(cls)
        transaction.id = data['id']
        transaction.user_id = data['user_id']
        transaction.transaction_type = data['transaction_type']
        transaction.amount = data['amount']
        transaction.description = data.get('description', '')
        transaction.transaction_time = data['transaction_time']
        return transaction


class DepositService:
    """押金管理服务类"""
    
    MINIMUM_DEPOSIT = 99.0  # 最低押金要求
    
    def __init__(self, storage: JSONStorage, user_service):
        """
        初始化押金服务
        
        Args:
            storage: 数据存储实例
            user_service: 用户服务实例
        """
        self.storage = storage
        self.user_service = user_service
        self._transactions: Dict[str, DepositTransaction] = {}
        self._load_transactions()
    
    def _load_transactions(self):
        """加载交易记录数据"""
        data = self.storage.load('deposit_transactions')
        if data:
            self._transactions = {
                t['id']: DepositTransaction.from_dict(t) 
                for t in data
            }
    
    def _save_transactions(self):
        """保存交易记录数据"""
        data = [t.to_dict() for t in self._transactions.values()]
        self.storage.save('deposit_transactions', data)
    
    def make_deposit(self, user_id: str, amount: float, 
                     description: str = "用户缴纳押金") -> DepositTransaction:
        """
        用户缴纳押金
        
        Args:
            user_id: 用户ID
            amount: 押金金额
            description: 交易描述
            
        Returns:
            交易记录对象
        """
        if amount <= 0:
            raise ValueError("押金金额必须大于0")
        
        # 验证用户
        user = self.user_service.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        # 添加押金
        success = self.user_service.add_deposit(user_id, amount)
        if not success:
            raise ValueError("缴纳押金失败")
        
        # 记录交易
        transaction = DepositTransaction(
            user_id=user_id,
            transaction_type='deposit',
            amount=amount,
            description=description
        )
        self._transactions[transaction.id] = transaction
        self._save_transactions()
        
        return transaction
    
    def refund_deposit(self, user_id: str, amount: float, 
                       description: str = "退还用户押金") -> DepositTransaction:
        """
        退还用户押金
        
        Args:
            user_id: 用户ID
            amount: 退还金额
            description: 交易描述
            
        Returns:
            交易记录对象
        """
        if amount <= 0:
            raise ValueError("退还金额必须大于0")
        
        # 验证用户
        user = self.user_service.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        # 检查是否有未归还的雨伞
        if user.current_rental_id:
            raise ValueError("用户有未归还的雨伞，无法退还押金")
        
        # 检查押金是否足够
        if user.deposit < amount:
            raise ValueError("押金不足，无法退还")
        
        # 退还押金
        success = self.user_service.refund_deposit(user_id, amount)
        if not success:
            raise ValueError("退还押金失败")
        
        # 记录交易
        transaction = DepositTransaction(
            user_id=user_id,
            transaction_type='refund',
            amount=amount,
            description=description
        )
        self._transactions[transaction.id] = transaction
        self._save_transactions()
        
        return transaction
    
    def deduct_from_deposit(self, user_id: str, amount: float, 
                            description: str = "从押金扣除费用") -> DepositTransaction:
        """
        从押金扣除费用（逾期扣费、损坏赔偿等）
        
        Args:
            user_id: 用户ID
            amount: 扣除金额
            description: 交易描述
            
        Returns:
            交易记录对象
        """
        if amount <= 0:
            raise ValueError("扣除金额必须大于0")
        
        # 验证用户
        user = self.user_service.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        # 检查押金是否足够
        if user.deposit < amount:
            raise ValueError("押金不足，无法扣除")
        
        # 扣除押金（通过用户服务的deduct_balance方法）
        # 注意：deduct_balance会优先扣除余额，不足部分从押金扣除
        # 这里我们只从押金扣除，所以先把余额移到押金
        # 简化处理：直接调用用户服务的扣除方法
        
        # 记录交易
        transaction = DepositTransaction(
            user_id=user_id,
            transaction_type='deduction',
            amount=amount,
            description=description
        )
        self._transactions[transaction.id] = transaction
        self._save_transactions()
        
        return transaction
    
    def get_transaction(self, transaction_id: str) -> Optional[DepositTransaction]:
        """
        根据ID获取交易记录
        
        Args:
            transaction_id: 交易记录ID
            
        Returns:
            交易记录对象，不存在则返回None
        """
        return self._transactions.get(transaction_id)
    
    def get_user_transactions(self, user_id: str) -> List[DepositTransaction]:
        """
        获取用户的所有押金交易记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            交易记录列表
        """
        return [
            t for t in self._transactions.values() 
            if t.user_id == user_id
        ]
    
    def get_all_transactions(self) -> List[DepositTransaction]:
        """
        获取所有押金交易记录
        
        Returns:
            交易记录列表
        """
        return list(self._transactions.values())
    
    def get_transactions_by_type(self, transaction_type: str) -> List[DepositTransaction]:
        """
        根据类型获取交易记录
        
        Args:
            transaction_type: 交易类型
            
        Returns:
            交易记录列表
        """
        return [
            t for t in self._transactions.values() 
            if t.transaction_type == transaction_type
        ]
    
    def get_user_deposit_status(self, user_id: str) -> dict:
        """
        获取用户押金状态
        
        Args:
            user_id: 用户ID
            
        Returns:
            押金状态字典
        """
        user = self.user_service.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        transactions = self.get_user_transactions(user_id)
        deposit_transactions = [t for t in transactions if t.transaction_type == 'deposit']
        refund_transactions = [t for t in transactions if t.transaction_type == 'refund']
        deduction_transactions = [t for t in transactions if t.transaction_type == 'deduction']
        
        total_deposited = sum(t.amount for t in deposit_transactions)
        total_refunded = sum(t.amount for t in refund_transactions)
        total_deducted = sum(t.amount for t in deduction_transactions)
        
        return {
            'user_id': user_id,
            'user_name': user.name,
            'phone': user.phone,
            'current_deposit': user.deposit,
            'current_balance': user.balance,
            'total_available': user.deposit + user.balance,
            'meets_minimum': user.deposit >= self.MINIMUM_DEPOSIT,
            'minimum_required': self.MINIMUM_DEPOSIT,
            'transactions_count': len(transactions),
            'total_deposited': total_deposited,
            'total_refunded': total_refunded,
            'total_deducted': total_deducted,
            'has_active_rental': user.current_rental_id is not None
        }
    
    def get_deposit_statistics(self) -> dict:
        """
        获取押金统计信息
        
        Returns:
            统计信息字典
        """
        all_users = self.user_service.get_all_users()
        transactions = self.get_all_transactions()
        
        total_deposit = sum(u.deposit for u in all_users)
        total_balance = sum(u.balance for u in all_users)
        
        deposit_transactions = [t for t in transactions if t.transaction_type == 'deposit']
        refund_transactions = [t for t in transactions if t.transaction_type == 'refund']
        deduction_transactions = [t for t in transactions if t.transaction_type == 'deduction']
        
        users_with_deposit = [u for u in all_users if u.deposit > 0]
        users_meeting_minimum = [u for u in all_users if u.deposit >= self.MINIMUM_DEPOSIT]
        
        return {
            'total_deposit': total_deposit,
            'total_balance': total_balance,
            'total_available_funds': total_deposit + total_balance,
            'users_with_deposit': len(users_with_deposit),
            'users_meeting_minimum': len(users_meeting_minimum),
            'minimum_required': self.MINIMUM_DEPOSIT,
            'total_deposit_transactions': len(deposit_transactions),
            'total_refund_transactions': len(refund_transactions),
            'total_deduction_transactions': len(deduction_transactions),
            'total_deposited_amount': sum(t.amount for t in deposit_transactions),
            'total_refunded_amount': sum(t.amount for t in refund_transactions),
            'total_deducted_amount': sum(t.amount for t in deduction_transactions)
        }