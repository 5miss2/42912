# -*- coding: utf-8 -*-
"""
借用管理服务
"""

from datetime import datetime
from typing import Dict, List, Optional

from models.rental import Rental, RentalStatus
from models.umbrella import UmbrellaStatus
from models.user import UserStatus
from storage.json_storage import JSONStorage


class RentalService:
    """借用管理服务类"""
    
    def __init__(self, storage: JSONStorage, user_service, 
                 umbrella_service, location_service):
        """
        初始化借用服务
        
        Args:
            storage: 数据存储实例
            user_service: 用户服务实例
            umbrella_service: 雨伞服务实例
            location_service: 点位服务实例
        """
        self.storage = storage
        self.user_service = user_service
        self.umbrella_service = umbrella_service
        self.location_service = location_service
        self._rentals: Dict[str, Rental] = {}
        self._load_rentals()
    
    def _load_rentals(self):
        """加载借用记录数据"""
        data = self.storage.load('rentals')
        if data:
            self._rentals = {
                rental['id']: Rental.from_dict(rental) 
                for rental in data
            }
    
    def _save_rentals(self):
        """保存借用记录数据"""
        data = [rental.to_dict() for rental in self._rentals.values()]
        self.storage.save('rentals', data)
    
    def scan_and_rent(self, user_id: str, umbrella_code: str, 
                       location_id: str) -> Rental:
        """
        扫码借用雨伞
        
        Args:
            user_id: 用户ID
            umbrella_code: 雨伞编码（扫码获取）
            location_id: 借伞点位ID
            
        Returns:
            创建的借用记录对象
        """
        # 1. 验证用户
        user = self.user_service.get_user(user_id)
        if not user:
            raise ValueError("用户不存在")
        
        if not user.can_rent():
            if user.status != UserStatus.ACTIVE:
                raise ValueError("用户账户异常，无法借用")
            if user.current_rental_id:
                raise ValueError("您有未归还的雨伞，请先归还")
            if user.deposit < 99.0:
                raise ValueError("押金不足（需至少99元），请先缴纳押金")
            raise ValueError("用户无法借用")
        
        # 2. 验证雨伞
        umbrella = self.umbrella_service.get_umbrella_by_code(umbrella_code)
        if not umbrella:
            raise ValueError("雨伞编码无效，请确认后重试")
        
        if umbrella.status != UmbrellaStatus.AVAILABLE:
            if umbrella.status == UmbrellaStatus.RENTED:
                raise ValueError("雨伞已被借出")
            elif umbrella.status == UmbrellaStatus.DAMAGED:
                raise ValueError("雨伞已损坏，无法借用")
            elif umbrella.status == UmbrellaStatus.MAINTENANCE:
                raise ValueError("雨伞维护中，无法借用")
            elif umbrella.status == UmbrellaStatus.RETIRED:
                raise ValueError("雨伞已退役，无法借用")
            raise ValueError("雨伞当前不可用")
        
        # 3. 验证点位
        location = self.location_service.get_location(location_id)
        if not location:
            raise ValueError("点位不存在")
        
        if not location.is_active:
            raise ValueError("点位已停用")
        
        # 4. 检查雨伞是否在该点位
        if umbrella.current_location_id != location_id:
            raise ValueError("雨伞不在该点位")
        
        # 5. 创建借用记录
        rental = Rental(user_id, umbrella.id, location_id)
        self._rentals[rental.id] = rental
        
        # 6. 更新雨伞状态
        self.umbrella_service.set_umbrella_status(umbrella.id, UmbrellaStatus.RENTED)
        # 从点位移除雨伞
        self.location_service.remove_umbrella_from_location(location_id, umbrella.id)
        # 清除雨伞的点位信息
        self.umbrella_service.update_umbrella(umbrella.id, current_location_id=None)
        
        # 7. 更新用户状态
        self.user_service.update_user(user_id, current_rental_id=rental.id)
        self.user_service.record_rental(user_id)
        
        # 8. 保存数据
        self._save_rentals()
        
        return rental
    
    def return_umbrella(self, rental_id: str, location_id: str) -> Rental:
        """
        归还雨伞
        
        Args:
            rental_id: 借用记录ID
            location_id: 归还点位ID
            
        Returns:
            更新后的借用记录对象
        """
        # 1. 验证借用记录
        rental = self._rentals.get(rental_id)
        if not rental:
            raise ValueError("借用记录不存在")
        
        if rental.status != RentalStatus.ACTIVE:
            raise ValueError("该借用记录已完成或已取消")
        
        # 2. 验证点位
        location = self.location_service.get_location(location_id)
        if not location:
            raise ValueError("归还点位不存在")
        
        if not location.is_active:
            raise ValueError("归还点位已停用")
        
        # 检查点位是否有空位
        if location.get_empty_slots() <= 0:
            raise ValueError("归还点位已满，请选择其他点位")
        
        # 3. 更新借用记录
        rental.return_umbrella(location_id)
        
        # 4. 计算费用
        rental_fee, overdue_fee, total_fee = rental.calculate_fees()
        
        # 5. 更新雨伞状态
        umbrella = self.umbrella_service.get_umbrella(rental.umbrella_id)
        if umbrella:
            self.umbrella_service.set_umbrella_status(umbrella.id, UmbrellaStatus.AVAILABLE)
            # 记录雨伞借用信息
            if rental.rental_duration:
                self.umbrella_service.record_rental(umbrella.id, rental.rental_duration)
            # 将雨伞添加到归还点位
            self.location_service.add_umbrella_to_location(location_id, umbrella.id)
            # 更新雨伞的点位信息
            self.umbrella_service.update_umbrella(umbrella.id, current_location_id=location_id)
        
        # 6. 处理逾期
        if rental.status == RentalStatus.OVERDUE:
            user = self.user_service.get_user(rental.user_id)
            if user:
                self.user_service.record_overdue(user.id)
        
        # 7. 扣除费用（如果有费用）
        if total_fee > 0:
            user = self.user_service.get_user(rental.user_id)
            if user:
                # 检查余额和押金是否足够
                total_available = user.balance + user.deposit
                if total_available >= total_fee:
                    self.user_service.deduct_balance(user.id, total_fee)
                    rental.mark_as_paid()
        
        # 8. 清除用户的当前借用记录
        user = self.user_service.get_user(rental.user_id)
        if user and user.current_rental_id == rental_id:
            self.user_service.update_user(rental.user_id, current_rental_id=None)
        
        # 9. 保存数据
        self._save_rentals()
        
        return rental
    
    def get_rental(self, rental_id: str) -> Optional[Rental]:
        """
        根据ID获取借用记录
        
        Args:
            rental_id: 借用记录ID
            
        Returns:
            借用记录对象，不存在则返回None
        """
        return self._rentals.get(rental_id)
    
    def get_all_rentals(self) -> List[Rental]:
        """
        获取所有借用记录
        
        Returns:
            借用记录列表
        """
        return list(self._rentals.values())
    
    def get_rentals_by_status(self, status: RentalStatus) -> List[Rental]:
        """
        根据状态获取借用记录
        
        Args:
            status: 借用状态
            
        Returns:
            符合条件的借用记录列表
        """
        return [
            rental for rental in self._rentals.values() 
            if rental.status == status
        ]
    
    def get_user_rentals(self, user_id: str) -> List[Rental]:
        """
        获取用户的所有借用记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            该用户的借用记录列表
        """
        return [
            rental for rental in self._rentals.values() 
            if rental.user_id == user_id
        ]
    
    def get_user_active_rental(self, user_id: str) -> Optional[Rental]:
        """
        获取用户当前进行中的借用记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            进行中的借用记录，没有则返回None
        """
        for rental in self._rentals.values():
            if rental.user_id == user_id and rental.status == RentalStatus.ACTIVE:
                return rental
        return None
    
    def get_overdue_rentals(self) -> List[Rental]:
        """
        获取所有逾期的借用记录
        
        Returns:
            逾期的借用记录列表
        """
        return [
            rental for rental in self._rentals.values() 
            if rental.is_overdue()
        ]
    
    def get_umbrella_rentals(self, umbrella_id: str) -> List[Rental]:
        """
        获取雨伞的所有借用记录
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            该雨伞的借用记录列表
        """
        return [
            rental for rental in self._rentals.values() 
            if rental.umbrella_id == umbrella_id
        ]
    
    def pay_rental_fee(self, rental_id: str) -> bool:
        """
        支付借用费用
        
        Args:
            rental_id: 借用记录ID
            
        Returns:
            是否支付成功
        """
        rental = self._rentals.get(rental_id)
        if not rental:
            return False
        
        if rental.is_paid:
            return True
        
        if rental.total_fee <= 0:
            rental.mark_as_paid()
            self._save_rentals()
            return True
        
        # 从用户账户扣除费用
        user = self.user_service.get_user(rental.user_id)
        if not user:
            return False
        
        total_available = user.balance + user.deposit
        if total_available < rental.total_fee:
            raise ValueError("账户余额和押金不足，无法支付")
        
        success = self.user_service.deduct_balance(user.id, rental.total_fee)
        if success:
            rental.mark_as_paid()
            self._save_rentals()
        
        return success
    
    def calculate_rental_fee(self, rental_id: str) -> tuple:
        """
        计算借用费用（用于预估）
        
        Args:
            rental_id: 借用记录ID
            
        Returns:
            (借用费用, 逾期费用, 总费用)
        """
        rental = self._rentals.get(rental_id)
        if not rental:
            raise ValueError("借用记录不存在")
        
        return rental.calculate_fees()
    
    def get_rentals_by_date_range(self, start_date: str, end_date: str) -> List[Rental]:
        """
        获取指定日期范围内的借用记录
        
        Args:
            start_date: 开始日期（ISO格式）
            end_date: 结束日期（ISO格式）
            
        Returns:
            符合条件的借用记录列表
        """
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        
        return [
            rental for rental in self._rentals.values()
            if start_dt <= datetime.fromisoformat(rental.borrow_time) <= end_dt
        ]