# -*- coding: utf-8 -*-
"""
逾期处理服务
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict

from models.rental import Rental, RentalStatus
from models.overdue_record import (
    OverdueRecord, OverdueLevel, OverdueActionType
)
from models.user import UserStatus
from storage.json_storage import JSONStorage


class OverdueService:
    """逾期处理服务类"""
    
    # 逾期配置参数
    OVERDUE_THRESHOLD_HOURS = 24.0  # 逾期阈值（小时）
    
    # 基础违约金（一次性）
    BASE_OVERDUE_PENALTY = 20.0
    
    # 按天逾期费用配置
    DAILY_OVERDUE_RATE = 5.0  # 每日逾期费用
    
    # 逾期费用上限（防止无限增长）
    MAX_OVERDUE_FEE = 99.0  # 最高不超过押金金额
    
    # 逾期分级处理配置
    OVERDUE_LEVELS = {
        OverdueLevel.LEVEL_1: {
            'min_days': 1,
            'max_days': 3,
            'daily_fee': 5.0,
            'send_reminder': True,
            'auto_deduct': False,
            'suspend_user': False
        },
        OverdueLevel.LEVEL_2: {
            'min_days': 4,
            'max_days': 7,
            'daily_fee': 10.0,
            'send_reminder': True,
            'auto_deduct': True,
            'suspend_user': False
        },
        OverdueLevel.LEVEL_3: {
            'min_days': 8,
            'max_days': 14,
            'daily_fee': 15.0,
            'send_reminder': True,
            'auto_deduct': True,
            'suspend_user': True
        },
        OverdueLevel.LEVEL_4: {
            'min_days': 15,
            'max_days': None,  # 无上限
            'daily_fee': 20.0,
            'send_reminder': True,
            'auto_deduct': True,
            'suspend_user': True,
            'blacklist': True
        }
    }
    
    # 提醒间隔（小时）
    REMINDER_INTERVAL_HOURS = 24.0
    
    def __init__(self, storage: JSONStorage, rental_service, user_service,
                 umbrella_service, deposit_service):
        """
        初始化逾期服务
        
        Args:
            storage: 数据存储实例
            rental_service: 借用服务实例
            user_service: 用户服务实例
            umbrella_service: 雨伞服务实例
            deposit_service: 押金服务实例
        """
        self.storage = storage
        self.rental_service = rental_service
        self.user_service = user_service
        self.umbrella_service = umbrella_service
        self.deposit_service = deposit_service
        
        self._overdue_records: Dict[str, OverdueRecord] = {}
        self._load_overdue_records()
    
    def _load_overdue_records(self):
        """加载逾期记录数据"""
        data = self.storage.load('overdue_records')
        if data:
            self._overdue_records = {
                record['id']: OverdueRecord.from_dict(record)
                for record in data
            }
    
    def _save_overdue_records(self):
        """保存逾期记录数据"""
        data = [record.to_dict() for record in self._overdue_records.values()]
        self.storage.save('overdue_records', data)
    
    def check_and_create_overdue(self, rental: Rental) -> Optional[OverdueRecord]:
        """
        检查借用是否逾期，如果逾期则创建逾期记录
        
        Args:
            rental: 借用记录对象
            
        Returns:
            逾期记录对象（如果已逾期），否则返回None
        """
        # 只检查进行中的借用
        if rental.status != RentalStatus.ACTIVE:
            return None
        
        # 检查是否已存在逾期记录
        existing_record = self._get_overdue_by_rental(rental.id)
        if existing_record:
            return existing_record
        
        # 计算时长
        duration = rental.calculate_duration()
        
        # 检查是否逾期
        if duration <= self.OVERDUE_THRESHOLD_HOURS:
            return None
        
        # 创建逾期记录
        overdue_hours = duration - self.OVERDUE_THRESHOLD_HOURS
        record = OverdueRecord(
            rental_id=rental.id,
            user_id=rental.user_id,
            umbrella_id=rental.umbrella_id,
            overdue_hours=overdue_hours
        )
        
        # 计算逾期费用
        self._calculate_overdue_fee(record)
        
        self._overdue_records[record.id] = record
        self._save_overdue_records()
        
        return record
    
    def _get_overdue_by_rental(self, rental_id: str) -> Optional[OverdueRecord]:
        """
        根据借用记录ID获取逾期记录
        
        Args:
            rental_id: 借用记录ID
            
        Returns:
            逾期记录对象，不存在则返回None
        """
        for record in self._overdue_records.values():
            if record.rental_id == rental_id and not record.is_resolved:
                return record
        return None
    
    def _calculate_overdue_fee(self, record: OverdueRecord):
        """
        计算逾期费用
        
        Args:
            record: 逾期记录对象
        """
        overdue_days = record.get_overdue_days()
        
        # 基础违约金（一次性）
        base_fee = self.BASE_OVERDUE_PENALTY
        
        # 按天计算逾期费用
        daily_fee = 0.0
        remaining_days = overdue_days
        
        # 按等级计算每日费用
        for level, config in self.OVERDUE_LEVELS.items():
            min_days = config['min_days']
            max_days = config['max_days']
            rate = config['daily_fee']
            
            if remaining_days <= 0:
                break
            
            # 计算当前等级覆盖的天数
            if max_days:
                level_days = max(0, min(remaining_days, max_days - min_days + 1))
            else:
                level_days = remaining_days
            
            # 只有超过当前等级最低天数才计算
            if overdue_days >= min_days:
                daily_fee += level_days * rate
            
            remaining_days -= level_days
        
        # 应用费用上限
        total_fee = base_fee + daily_fee
        if total_fee > self.MAX_OVERDUE_FEE:
            total_fee = self.MAX_OVERDUE_FEE
            daily_fee = max(0, total_fee - base_fee)
        
        record.add_fee(base_fee, daily_fee)
    
    def process_overdue_rentals(self) -> dict:
        """
        处理所有逾期的借用记录
        
        Returns:
            处理结果统计字典
        """
        stats = {
            'total_checked': 0,
            'new_overdue': 0,
            'updated_overdue': 0,
            'auto_deducted': 0,
            'reminders_sent': 0,
            'users_suspended': 0,
            'users_blacklisted': 0
        }
        
        # 获取所有进行中的借用记录
        active_rentals = self.rental_service.get_rentals_by_status(RentalStatus.ACTIVE)
        
        for rental in active_rentals:
            stats['total_checked'] += 1
            
            # 检查并创建逾期记录
            record = self.check_and_create_overdue(rental)
            
            if record:
                if record.reminder_count == 0:
                    stats['new_overdue'] += 1
                else:
                    stats['updated_overdue'] += 1
                
                # 更新逾期状态
                duration = rental.calculate_duration()
                overdue_hours = duration - self.OVERDUE_THRESHOLD_HOURS
                record.update_overdue_status(overdue_hours)
                
                # 重新计算费用
                self._calculate_overdue_fee(record)
                
                # 执行分级处理
                level_stats = self._execute_level_processing(record, rental)
                stats['auto_deducted'] += level_stats.get('auto_deducted', 0)
                stats['reminders_sent'] += level_stats.get('reminders_sent', 0)
                stats['users_suspended'] += level_stats.get('users_suspended', 0)
                stats['users_blacklisted'] += level_stats.get('users_blacklisted', 0)
                
                self._save_overdue_records()
        
        return stats
    
    def _execute_level_processing(self, record: OverdueRecord, rental: Rental) -> dict:
        """
        执行逾期分级处理
        
        Args:
            record: 逾期记录对象
            rental: 借用记录对象
            
        Returns:
            处理统计字典
        """
        stats = {
            'auto_deducted': 0,
            'reminders_sent': 0,
            'users_suspended': 0,
            'users_blacklisted': 0
        }
        
        level = record.overdue_level
        config = self.OVERDUE_LEVELS.get(level, {})
        
        if not config:
            return stats
        
        # 1. 发送提醒
        if config.get('send_reminder'):
            # 检查是否需要发送提醒（按间隔）
            should_send = True
            if record.last_reminder_time:
                last_reminder = datetime.fromisoformat(record.last_reminder_time)
                hours_since = (datetime.now() - last_reminder).total_seconds() / 3600.0
                if hours_since < self.REMINDER_INTERVAL_HOURS:
                    should_send = False
            
            if should_send:
                record.record_reminder()
                record.record_action(
                    OverdueActionType.REMINDER_SENT,
                    f"已发送第{record.reminder_count}次逾期提醒"
                )
                stats['reminders_sent'] = 1
        
        # 2. 自动扣费
        if config.get('auto_deduct'):
            remaining_fee = record.get_remaining_fee()
            if remaining_fee > 0:
                user = self.user_service.get_user(record.user_id)
                if user:
                    total_available = user.balance + user.deposit
                    if total_available > 0:
                        # 尝试扣除费用
                        deduct_amount = min(remaining_fee, total_available)
                        try:
                            success = self.user_service.deduct_balance(user.id, deduct_amount)
                            if success:
                                record.record_collection(deduct_amount)
                                record.record_action(
                                    OverdueActionType.AUTO_DEDUCT,
                                    f"自动扣除逾期费用 ¥{deduct_amount:.2f}",
                                    deduct_amount
                                )
                                stats['auto_deducted'] = 1
                        except Exception:
                            pass
        
        # 3. 冻结用户
        if config.get('suspend_user'):
            user = self.user_service.get_user(record.user_id)
            if user and user.status == UserStatus.ACTIVE:
                # 检查是否已冻结过
                already_suspended = any(
                    a['action_type'] == OverdueActionType.USER_SUSPENDED.value
                    for a in record.actions
                )
                if not already_suspended:
                    self.user_service.suspend_user(user.id)
                    record.record_action(
                        OverdueActionType.USER_SUSPENDED,
                        "用户因逾期被冻结"
                    )
                    stats['users_suspended'] = 1
        
        # 4. 加入黑名单
        if config.get('blacklist'):
            user = self.user_service.get_user(record.user_id)
            if user and user.status != UserStatus.BLACKLISTED:
                # 检查是否已加入过黑名单
                already_blacklisted = any(
                    a['action_type'] == OverdueActionType.BLACKLISTED.value
                    for a in record.actions
                )
                if not already_blacklisted:
                    self.user_service.add_to_blacklist(user.id)
                    record.record_action(
                        OverdueActionType.BLACKLISTED,
                        "用户因严重逾期被加入黑名单"
                    )
                    stats['users_blacklisted'] = 1
        
        return stats
    
    def resolve_overdue(self, rental_id: str, resolution_type: str) -> bool:
        """
        解决逾期记录
        
        Args:
            rental_id: 借用记录ID
            resolution_type: 解决类型
            
        Returns:
            是否成功
        """
        record = self._get_overdue_by_rental(rental_id)
        if not record:
            return False
        
        # 检查是否还有未支付的费用
        remaining_fee = record.get_remaining_fee()
        if remaining_fee > 0 and resolution_type != 'written_off':
            # 尝试自动扣费
            user = self.user_service.get_user(record.user_id)
            if user:
                total_available = user.balance + user.deposit
                if total_available >= remaining_fee:
                    self.user_service.deduct_balance(user.id, remaining_fee)
                    record.record_collection(remaining_fee)
                else:
                    # 费用未结清，标记为部分解决
                    pass
        
        record.resolve(resolution_type)
        self._save_overdue_records()
        
        return True
    
    def get_overdue_record(self, record_id: str) -> Optional[OverdueRecord]:
        """
        根据ID获取逾期记录
        
        Args:
            record_id: 逾期记录ID
            
        Returns:
            逾期记录对象，不存在则返回None
        """
        return self._overdue_records.get(record_id)
    
    def get_all_overdue_records(self) -> List[OverdueRecord]:
        """
        获取所有逾期记录
        
        Returns:
            逾期记录列表
        """
        return list(self._overdue_records.values())
    
    def get_active_overdue_records(self) -> List[OverdueRecord]:
        """
        获取所有未解决的逾期记录
        
        Returns:
            未解决的逾期记录列表
        """
        return [
            record for record in self._overdue_records.values()
            if not record.is_resolved
        ]
    
    def get_user_overdue_records(self, user_id: str) -> List[OverdueRecord]:
        """
        获取用户的逾期记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            该用户的逾期记录列表
        """
        return [
            record for record in self._overdue_records.values()
            if record.user_id == user_id
        ]
    
    def get_overdue_statistics(self) -> dict:
        """
        获取逾期统计信息
        
        Returns:
            统计信息字典
        """
        all_records = self.get_all_overdue_records()
        active_records = self.get_active_overdue_records()
        
        # 按等级统计
        level_counts = defaultdict(int)
        for record in active_records:
            level_counts[record.overdue_level.value] += 1
        
        # 费用统计
        total_fee = sum(r.total_overdue_fee for r in all_records)
        collected_fee = sum(r.collected_fee for r in all_records)
        active_total_fee = sum(r.total_overdue_fee for r in active_records)
        active_collected_fee = sum(r.collected_fee for r in active_records)
        
        # 用户统计
        affected_users = set(r.user_id for r in active_records)
        
        return {
            'total_records': len(all_records),
            'active_records': len(active_records),
            'resolved_records': len(all_records) - len(active_records),
            'level_distribution': dict(level_counts),
            'total_fee': total_fee,
            'collected_fee': collected_fee,
            'uncollected_fee': total_fee - collected_fee,
            'active_total_fee': active_total_fee,
            'active_collected_fee': active_collected_fee,
            'active_uncollected_fee': active_total_fee - active_collected_fee,
            'affected_users': len(affected_users),
            'config': {
                'overdue_threshold_hours': self.OVERDUE_THRESHOLD_HOURS,
                'base_penalty': self.BASE_OVERDUE_PENALTY,
                'daily_rate': self.DAILY_OVERDUE_RATE,
                'max_fee': self.MAX_OVERDUE_FEE
            }
        }
    
    def calculate_expected_overdue_fee(self, overdue_hours: float) -> dict:
        """
        计算预期逾期费用（用于预估）
        
        Args:
            overdue_hours: 预期逾期时长（小时）
            
        Returns:
            费用计算结果字典
        """
        # 创建临时记录用于计算
        temp_record = OverdueRecord.__new__(OverdueRecord)
        temp_record.initial_overdue_hours = overdue_hours
        temp_record.current_overdue_hours = overdue_hours
        temp_record.overdue_level = temp_record._calculate_level(overdue_hours)
        temp_record.base_overdue_fee = 0.0
        temp_record.daily_overdue_fee = 0.0
        temp_record.total_overdue_fee = 0.0
        
        self._calculate_overdue_fee(temp_record)
        
        return {
            'overdue_hours': overdue_hours,
            'overdue_days': round(overdue_hours / 24.0, 2),
            'overdue_level': temp_record.overdue_level.value,
            'base_penalty': temp_record.base_overdue_fee,
            'daily_fee': temp_record.daily_overdue_fee,
            'total_fee': temp_record.total_overdue_fee,
            'will_apply_cap': temp_record.total_overdue_fee >= self.MAX_OVERDUE_FEE
        }