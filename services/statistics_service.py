# -*- coding: utf-8 -*-
"""
统计服务
"""

from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Optional

from models.rental import RentalStatus
from models.umbrella import UmbrellaStatus
from models.user import UserStatus
from storage.json_storage import JSONStorage


class StatisticsService:
    """统计服务类"""
    
    def __init__(self, storage: JSONStorage, rental_service, 
                 umbrella_service, user_service, location_service,
                 deposit_service, damage_service):
        """
        初始化统计服务
        
        Args:
            storage: 数据存储实例
            rental_service: 借用服务实例
            umbrella_service: 雨伞服务实例
            user_service: 用户服务实例
            location_service: 点位服务实例
            deposit_service: 押金服务实例
            damage_service: 报损服务实例
        """
        self.storage = storage
        self.rental_service = rental_service
        self.umbrella_service = umbrella_service
        self.user_service = user_service
        self.location_service = location_service
        self.deposit_service = deposit_service
        self.damage_service = damage_service
    
    def get_overview_statistics(self) -> dict:
        """
        获取系统概览统计
        
        Returns:
            概览统计信息字典
        """
        # 雨伞统计
        all_umbrellas = self.umbrella_service.get_all_umbrellas()
        available_count = len([u for u in all_umbrellas if u.status == UmbrellaStatus.AVAILABLE])
        rented_count = len([u for u in all_umbrellas if u.status == UmbrellaStatus.RENTED])
        damaged_count = len([u for u in all_umbrellas if u.status == UmbrellaStatus.DAMAGED])
        maintenance_count = len([u for u in all_umbrellas if u.status == UmbrellaStatus.MAINTENANCE])
        retired_count = len([u for u in all_umbrellas if u.status == UmbrellaStatus.RETIRED])
        
        # 用户统计
        all_users = self.user_service.get_all_users()
        active_users = len([u for u in all_users if u.status == UserStatus.ACTIVE])
        suspended_users = len([u for u in all_users if u.status == UserStatus.SUSPENDED])
        blacklisted_users = len([u for u in all_users if u.status == UserStatus.BLACKLISTED])
        
        # 点位统计
        all_locations = self.location_service.get_all_locations()
        active_locations = len([l for l in all_locations if l.is_active])
        total_capacity = sum(l.capacity for l in all_locations)
        total_umbrellas_in_locations = sum(len(l.umbrellas) for l in all_locations)
        
        # 借用统计
        all_rentals = self.rental_service.get_all_rentals()
        active_rentals = len([r for r in all_rentals if r.status == RentalStatus.ACTIVE])
        completed_rentals = len([r for r in all_rentals if r.status == RentalStatus.COMPLETED])
        overdue_rentals = len([r for r in all_rentals if r.status == RentalStatus.OVERDUE])
        
        total_fee = sum(r.total_fee for r in all_rentals)
        total_paid_fee = sum(r.total_fee for r in all_rentals if r.is_paid)
        
        # 押金统计
        deposit_stats = self.deposit_service.get_deposit_statistics()
        
        # 报损统计
        damage_stats = self.damage_service.get_damage_statistics()
        
        return {
            'umbrellas': {
                'total': len(all_umbrellas),
                'available': available_count,
                'rented': rented_count,
                'damaged': damaged_count,
                'maintenance': maintenance_count,
                'retired': retired_count
            },
            'users': {
                'total': len(all_users),
                'active': active_users,
                'suspended': suspended_users,
                'blacklisted': blacklisted_users
            },
            'locations': {
                'total': len(all_locations),
                'active': active_locations,
                'total_capacity': total_capacity,
                'umbrellas_in_locations': total_umbrellas_in_locations,
                'empty_slots': total_capacity - total_umbrellas_in_locations
            },
            'rentals': {
                'total': len(all_rentals),
                'active': active_rentals,
                'completed': completed_rentals,
                'overdue': overdue_rentals,
                'total_fee': total_fee,
                'total_paid_fee': total_paid_fee,
                'unpaid_fee': total_fee - total_paid_fee
            },
            'deposits': deposit_stats,
            'damages': damage_stats
        }
    
    def get_daily_rental_statistics(self, days: int = 7) -> List[dict]:
        """
        获取每日借用统计
        
        Args:
            days: 统计天数
            
        Returns:
            每日统计列表
        """
        all_rentals = self.rental_service.get_all_rentals()
        daily_stats = []
        
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime('%Y-%m-%d')
            
            # 获取当天的借用记录
            day_rentals = [
                r for r in all_rentals
                if r.borrow_time.startswith(date_str)
            ]
            
            day_completed = [
                r for r in day_rentals
                if r.status == RentalStatus.COMPLETED
            ]
            
            day_overdue = [
                r for r in day_rentals
                if r.status == RentalStatus.OVERDUE
            ]
            
            day_fee = sum(r.total_fee for r in day_rentals if r.is_paid)
            
            daily_stats.append({
                'date': date_str,
                'total_rentals': len(day_rentals),
                'completed': len(day_completed),
                'overdue': len(day_overdue),
                'total_fee': day_fee
            })
        
        return list(reversed(daily_stats))
    
    def get_location_ranking(self, top: int = 10) -> List[dict]:
        """
        获取点位借用排名
        
        Args:
            top: 排名数量
            
        Returns:
            点位排名列表
        """
        all_locations = self.location_service.get_all_locations()
        all_rentals = self.rental_service.get_all_rentals()
        
        location_stats = []
        
        for location in all_locations:
            # 该点位的借出记录
            borrow_rentals = [
                r for r in all_rentals
                if r.borrow_location_id == location.id
            ]
            
            # 该点位的归还记录
            return_rentals = [
                r for r in all_rentals
                if r.return_location_id == location.id
            ]
            
            # 计算收入
            total_fee = sum(
                r.total_fee for r in borrow_rentals 
                if r.is_paid
            )
            
            location_stats.append({
                'location_id': location.id,
                'location_name': location.name,
                'location_address': location.address,
                'capacity': location.capacity,
                'current_umbrellas': len(location.umbrellas),
                'borrow_count': len(borrow_rentals),
                'return_count': len(return_rentals),
                'total_fee': total_fee,
                'is_active': location.is_active
            })
        
        # 按借出数量排序
        location_stats.sort(key=lambda x: x['borrow_count'], reverse=True)
        
        return location_stats[:top]
    
    def get_user_ranking(self, top: int = 10) -> List[dict]:
        """
        获取用户借用排名
        
        Args:
            top: 排名数量
            
        Returns:
            用户排名列表
        """
        all_users = self.user_service.get_all_users()
        
        user_stats = []
        
        for user in all_users:
            user_stats.append({
                'user_id': user.id,
                'user_name': user.name or '未设置',
                'phone': user.phone,
                'rental_count': user.rental_count,
                'overdue_count': user.overdue_count,
                'total_spent': user.total_spent,
                'deposit': user.deposit,
                'balance': user.balance,
                'status': user.status.value
            })
        
        # 按借用数量排序
        user_stats.sort(key=lambda x: x['rental_count'], reverse=True)
        
        return user_stats[:top]
    
    def get_umbrella_usage_statistics(self) -> dict:
        """
        获取雨伞使用统计
        
        Returns:
            雨伞使用统计字典
        """
        all_umbrellas = self.umbrella_service.get_all_umbrellas()
        
        if not all_umbrellas:
            return {
                'total_umbrellas': 0,
                'avg_rental_count': 0,
                'avg_rental_hours': 0,
                'most_used': None,
                'least_used': None
            }
        
        total_rental_count = sum(u.rental_count for u in all_umbrellas)
        total_rental_hours = sum(u.total_rental_hours for u in all_umbrellas)
        
        # 找出使用最多和最少的雨伞
        umbrellas_with_count = [
            (u, u.rental_count) 
            for u in all_umbrellas 
            if u.status not in [UmbrellaStatus.RETIRED]
        ]
        
        most_used = None
        least_used = None
        
        if umbrellas_with_count:
            umbrellas_with_count.sort(key=lambda x: x[1], reverse=True)
            most_used_umb = umbrellas_with_count[0][0]
            least_used_umb = umbrellas_with_count[-1][0]
            
            most_used = {
                'id': most_used_umb.id,
                'code': most_used_umb.umbrella_code,
                'rental_count': most_used_umb.rental_count,
                'total_hours': most_used_umb.total_rental_hours,
                'status': most_used_umb.status.value
            }
            
            least_used = {
                'id': least_used_umb.id,
                'code': least_used_umb.umbrella_code,
                'rental_count': least_used_umb.rental_count,
                'total_hours': least_used_umb.total_rental_hours,
                'status': least_used_umb.status.value
            }
        
        return {
            'total_umbrellas': len(all_umbrellas),
            'total_rental_count': total_rental_count,
            'total_rental_hours': round(total_rental_hours, 2),
            'avg_rental_count': round(total_rental_count / len(all_umbrellas), 2),
            'avg_rental_hours': round(total_rental_hours / len(all_umbrellas), 2),
            'most_used': most_used,
            'least_used': least_used
        }
    
    def get_overdue_statistics(self) -> dict:
        """
        获取逾期统计
        
        Returns:
            逾期统计字典
        """
        all_rentals = self.rental_service.get_all_rentals()
        
        overdue_rentals = [
            r for r in all_rentals 
            if r.status == RentalStatus.OVERDUE or r.overdue_fee > 0
        ]
        
        active_overdue = [
            r for r in overdue_rentals 
            if r.status == RentalStatus.ACTIVE
        ]
        
        total_overdue_fee = sum(r.overdue_fee for r in overdue_rentals)
        collected_overdue_fee = sum(
            r.overdue_fee for r in overdue_rentals 
            if r.is_paid
        )
        
        # 按用户统计逾期
        user_overdue = defaultdict(int)
        for r in overdue_rentals:
            user_overdue[r.user_id] += 1
        
        # 找出逾期次数最多的用户
        top_overdue_users = sorted(
            user_overdue.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:5]
        
        top_users_info = []
        for user_id, count in top_overdue_users:
            user = self.user_service.get_user(user_id)
            if user:
                top_users_info.append({
                    'user_id': user_id,
                    'name': user.name or '未设置',
                    'phone': user.phone,
                    'overdue_count': count
                })
        
        return {
            'total_overdue_records': len(overdue_rentals),
            'active_overdue': len(active_overdue),
            'total_overdue_fee': total_overdue_fee,
            'collected_overdue_fee': collected_overdue_fee,
            'uncollected_overdue_fee': total_overdue_fee - collected_overdue_fee,
            'top_overdue_users': top_users_info
        }
    
    def generate_report(self, report_type: str = 'overview') -> str:
        """
        生成统计报告文本
        
        Args:
            report_type: 报告类型
            
        Returns:
            报告文本
        """
        if report_type == 'overview':
            stats = self.get_overview_statistics()
            report = self._format_overview_report(stats)
        elif report_type == 'daily':
            daily_stats = self.get_daily_rental_statistics(7)
            report = self._format_daily_report(daily_stats)
        elif report_type == 'location':
            location_stats = self.get_location_ranking(10)
            report = self._format_location_report(location_stats)
        else:
            report = "未知的报告类型"
        
        return report
    
    def _format_overview_report(self, stats: dict) -> str:
        """格式化概览报告"""
        lines = [
            "=" * 60,
            "共享雨伞系统 - 运营概览报告",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            "",
            "【雨伞统计】",
            f"  雨伞总数: {stats['umbrellas']['total']} 把",
            f"  可用: {stats['umbrellas']['available']} 把",
            f"  借出: {stats['umbrellas']['rented']} 把",
            f"  损坏: {stats['umbrellas']['damaged']} 把",
            f"  维护中: {stats['umbrellas']['maintenance']} 把",
            f"  已退役: {stats['umbrellas']['retired']} 把",
            "",
            "【用户统计】",
            f"  用户总数: {stats['users']['total']} 人",
            f"  正常: {stats['users']['active']} 人",
            f"  冻结: {stats['users']['suspended']} 人",
            f"  黑名单: {stats['users']['blacklisted']} 人",
            "",
            "【点位统计】",
            f"  点位总数: {stats['locations']['total']} 个",
            f"  运营中: {stats['locations']['active']} 个",
            f"  总容量: {stats['locations']['total_capacity']} 个槽位",
            f"  已使用: {stats['locations']['umbrellas_in_locations']} 个",
            f"  空闲: {stats['locations']['empty_slots']} 个",
            "",
            "【借用统计】",
            f"  借用记录总数: {stats['rentals']['total']} 笔",
            f"  进行中: {stats['rentals']['active']} 笔",
            f"  已完成: {stats['rentals']['completed']} 笔",
            f"  已逾期: {stats['rentals']['overdue']} 笔",
            f"  总收入: ¥{stats['rentals']['total_fee']:.2f}",
            f"  已收款: ¥{stats['rentals']['total_paid_fee']:.2f}",
            f"  未收款: ¥{stats['rentals']['unpaid_fee']:.2f}",
            "",
            "【押金统计】",
            f"  总押金: ¥{stats['deposits']['total_deposit']:.2f}",
            f"  总余额: ¥{stats['deposits']['total_balance']:.2f}",
            f"  缴纳押金用户: {stats['deposits']['users_with_deposit']} 人",
            "",
            "【报损统计】",
            f"  报损总数: {stats['damages']['total_reports']} 笔",
            f"  待处理: {stats['damages']['pending']} 笔",
            f"  已解决: {stats['damages']['resolved']} 笔",
            f"  总赔偿金额: ¥{stats['damages']['total_compensation']:.2f}",
            "",
            "=" * 60
        ]
        return "\n".join(lines)
    
    def _format_daily_report(self, daily_stats: List[dict]) -> str:
        """格式化每日报告"""
        lines = [
            "=" * 60,
            "共享雨伞系统 - 近7日借用统计",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            "",
            f"{'日期':<12} {'借用数':<8} {'完成数':<8} {'逾期数':<8} {'收入(元)':<10}",
            "-" * 50
        ]
        
        for stat in daily_stats:
            lines.append(
                f"{stat['date']:<12} "
                f"{stat['total_rentals']:<8} "
                f"{stat['completed']:<8} "
                f"{stat['overdue']:<8} "
                f"¥{stat['total_fee']:<9.2f}"
            )
        
        lines.extend(["", "=" * 60])
        return "\n".join(lines)
    
    def _format_location_report(self, location_stats: List[dict]) -> str:
        """格式化点位报告"""
        lines = [
            "=" * 70,
            "共享雨伞系统 - 点位借用排名",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 70,
            "",
            f"{'排名':<4} {'点位名称':<15} {'地址':<20} {'借用数':<8} {'收入(元)':<10}",
            "-" * 65
        ]
        
        for i, stat in enumerate(location_stats, 1):
            name = stat['location_name'][:14]
            address = stat['location_address'][:19]
            lines.append(
                f"{i:<4} "
                f"{name:<15} "
                f"{address:<20} "
                f"{stat['borrow_count']:<8} "
                f"¥{stat['total_fee']:<9.2f}"
            )
        
        lines.extend(["", "=" * 70])
        return "\n".join(lines)