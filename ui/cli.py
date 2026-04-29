# -*- coding: utf-8 -*-
"""
命令行用户界面
"""

import os
import sys
from datetime import datetime
from typing import Optional

from storage.json_storage import JSONStorage
from services import (
    RentalService, DepositService, DamageService, StatisticsService,
    LocationService, UmbrellaService, UserService, OverdueService
)
from models.damage_report import DamageSeverity


class CLI:
    """命令行界面类"""
    
    def __init__(self):
        """初始化CLI"""
        # 初始化存储
        self.storage = JSONStorage()
        
        # 初始化服务（注意顺序，逾期服务依赖其他服务）
        self.location_service = LocationService(self.storage)
        self.umbrella_service = UmbrellaService(self.storage)
        self.user_service = UserService(self.storage)
        self.deposit_service = DepositService(self.storage, self.user_service)
        
        # 初始化逾期服务
        self.overdue_service = OverdueService(
            self.storage,
            None,  # 先设为None，稍后设置
            self.user_service,
            self.umbrella_service,
            self.deposit_service
        )
        
        # 初始化借用服务（传入逾期服务）
        self.rental_service = RentalService(
            self.storage, 
            self.user_service, 
            self.umbrella_service, 
            self.location_service,
            self.overdue_service
        )
        
        # 更新逾期服务的rental_service引用
        self.overdue_service.rental_service = self.rental_service
        
        self.damage_service = DamageService(
            self.storage, 
            self.umbrella_service, 
            self.user_service, 
            self.deposit_service
        )
        self.statistics_service = StatisticsService(
            self.storage,
            self.rental_service,
            self.umbrella_service,
            self.user_service,
            self.location_service,
            self.deposit_service,
            self.damage_service
        )
        
        # 当前登录用户
        self.current_user = None
        self.is_admin = False
        
        # 清屏命令
        self.clear_cmd = 'cls' if os.name == 'nt' else 'clear'
    
    def clear_screen(self):
        """清屏"""
        os.system(self.clear_cmd)
    
    def print_header(self, title: str):
        """打印标题"""
        print("=" * 60)
        print(f"{title:^60}")
        print("=" * 60)
        print()
    
    def print_menu(self, options: list):
        """打印菜单"""
        for i, option in enumerate(options, 1):
            print(f"  {i}. {option}")
        print(f"  0. 返回上级菜单")
        print()
    
    def get_input(self, prompt: str, default: str = None) -> str:
        """获取用户输入"""
        if default:
            result = input(f"{prompt} [{default}]: ").strip()
            return result if result else default
        else:
            return input(f"{prompt}: ").strip()
    
    def get_choice(self, max_choice: int) -> int:
        """获取菜单选择"""
        while True:
            try:
                choice = int(input("请选择 [0-{}]: ".format(max_choice)))
                if 0 <= choice <= max_choice:
                    return choice
                print(f"请输入0到{max_choice}之间的数字")
            except ValueError:
                print("请输入有效的数字")
    
    def pause(self):
        """暂停等待用户输入"""
        input("\n按回车键继续...")
    
    def run(self):
        """运行主程序"""
        while True:
            self.clear_screen()
            self.print_header("共享雨伞系统")
            
            if self.current_user:
                print(f"当前用户: {self.current_user.name or '未设置姓名'} ({self.current_user.phone})")
                if self.is_admin:
                    print("角色: 管理员")
                else:
                    print("角色: 普通用户")
            else:
                print("当前未登录")
            
            print()
            
            if self.current_user:
                self._show_user_menu()
            else:
                self._show_guest_menu()
    
    def _show_guest_menu(self):
        """显示访客菜单"""
        options = [
            "用户注册",
            "用户登录",
            "管理员登录",
            "查看可用点位",
            "退出系统"
        ]
        self.print_menu(options)
        
        choice = self.get_choice(len(options))
        
        if choice == 0:
            self._exit_system()
        elif choice == 1:
            self._register_user()
        elif choice == 2:
            self._login_user()
        elif choice == 3:
            self._login_admin()
        elif choice == 4:
            self._view_available_locations()
        elif choice == 5:
            self._exit_system()
    
    def _show_user_menu(self):
        """显示用户菜单"""
        if self.is_admin:
            options = [
                "扫码借用雨伞",
                "归还雨伞",
                "缴纳押金",
                "查看账户信息",
                "查看借用记录",
                "点位管理",
                "雨伞管理",
                "用户管理",
                "报损处理",
                "逾期管理",
                "统计报表",
                "退出登录"
            ]
        else:
            options = [
                "扫码借用雨伞",
                "归还雨伞",
                "缴纳押金",
                "充值余额",
                "查看账户信息",
                "查看借用记录",
                "上报雨伞损坏",
                "退出登录"
            ]
        
        self.print_menu(options)
        
        max_choice = len(options)
        choice = self.get_choice(max_choice)
        
        if choice == 0:
            return
        
        if self.is_admin:
            if choice == 1:
                self._rent_umbrella()
            elif choice == 2:
                self._return_umbrella()
            elif choice == 3:
                self._deposit_money()
            elif choice == 4:
                self._view_account_info()
            elif choice == 5:
                self._view_rental_history()
            elif choice == 6:
                self._location_management()
            elif choice == 7:
                self._umbrella_management()
            elif choice == 8:
                self._user_management()
            elif choice == 9:
                self._damage_management()
            elif choice == 10:
                self._overdue_management()
            elif choice == 11:
                self._statistics_reports()
            elif choice == 12:
                self._logout()
        else:
            if choice == 1:
                self._rent_umbrella()
            elif choice == 2:
                self._return_umbrella()
            elif choice == 3:
                self._deposit_money()
            elif choice == 4:
                self._recharge_balance()
            elif choice == 5:
                self._view_account_info()
            elif choice == 6:
                self._view_rental_history()
            elif choice == 7:
                self._report_damage()
            elif choice == 8:
                self._logout()
    
    # ==================== 用户认证相关 ====================
    
    def _register_user(self):
        """用户注册"""
        self.clear_screen()
        self.print_header("用户注册")
        
        try:
            phone = self.get_input("请输入手机号（11位）")
            name = self.get_input("请输入姓名（可选）", "")
            deposit_str = self.get_input("请输入缴纳押金金额（至少99元，可选）", "0")
            deposit = float(deposit_str) if deposit_str else 0.0
            
            user = self.user_service.register_user(phone, name, deposit)
            
            print(f"\n注册成功！")
            print(f"用户ID: {user.id}")
            print(f"手机号: {user.phone}")
            print(f"押金: ¥{user.deposit:.2f}")
            
            if user.deposit < 99.0:
                print(f"\n提示：押金不足99元，暂时无法借用雨伞")
            
        except ValueError as e:
            print(f"\n注册失败: {e}")
        
        self.pause()
    
    def _login_user(self):
        """用户登录"""
        self.clear_screen()
        self.print_header("用户登录")
        
        try:
            phone = self.get_input("请输入手机号")
            user = self.user_service.get_user_by_phone(phone)
            
            if user:
                self.current_user = user
                self.is_admin = False
                print(f"\n登录成功！欢迎回来，{user.name or '用户'}")
            else:
                print("\n用户不存在，请先注册")
        
        except Exception as e:
            print(f"\n登录失败: {e}")
        
        self.pause()
    
    def _login_admin(self):
        """管理员登录"""
        self.clear_screen()
        self.print_header("管理员登录")
        
        try:
            # 简单的管理员密码验证
            admin_code = self.get_input("请输入管理员密码")
            
            if admin_code == "admin123":
                # 创建一个虚拟管理员用户
                from models.user import User, UserStatus
                self.current_user = User(phone="admin", name="管理员", deposit=999.0)
                self.current_user.id = "admin"
                self.current_user.status = UserStatus.ACTIVE
                self.is_admin = True
                print("\n管理员登录成功！")
            else:
                print("\n密码错误")
        
        except Exception as e:
            print(f"\n登录失败: {e}")
        
        self.pause()
    
    def _logout(self):
        """退出登录"""
        self.current_user = None
        self.is_admin = False
        print("已退出登录")
        self.pause()
    
    def _exit_system(self):
        """退出系统"""
        print("\n感谢使用共享雨伞系统，再见！")
        sys.exit(0)
    
    # ==================== 核心功能 ====================
    
    def _view_available_locations(self):
        """查看可用点位"""
        self.clear_screen()
        self.print_header("可用点位列表")
        
        locations = self.location_service.get_locations_with_available_umbrellas()
        
        if not locations:
            print("暂无可用点位")
        else:
            print(f"{'点位名称':<15} {'地址':<25} {'可用雨伞':<10} {'状态':<10}")
            print("-" * 65)
            
            for loc in locations:
                status = "运营中" if loc.is_active else "已停用"
                print(f"{loc.name:<15} {loc.address:<25} {loc.get_available_count():<10} {status:<10}")
        
        self.pause()
    
    def _rent_umbrella(self):
        """扫码借用雨伞"""
        self.clear_screen()
        self.print_header("扫码借用雨伞")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        # 检查用户是否可以借用
        if not self.current_user.can_rent():
            if self.current_user.status != 'active':
                print("您的账户异常，无法借用")
            elif self.current_user.current_rental_id:
                print("您有未归还的雨伞，请先归还")
            elif self.current_user.deposit < 99.0:
                print(f"押金不足（当前押金¥{self.current_user.deposit:.2f}，需至少¥99.00）")
            self.pause()
            return
        
        # 显示可用点位
        locations = self.location_service.get_locations_with_available_umbrellas()
        if not locations:
            print("暂无可用点位")
            self.pause()
            return
        
        print("可用点位：")
        for i, loc in enumerate(locations, 1):
            print(f"  {i}. {loc.name} ({loc.get_available_count()}把可用) - {loc.address}")
        
        print()
        try:
            loc_choice = int(self.get_input("请选择点位编号"))
            if loc_choice < 1 or loc_choice > len(locations):
                print("无效的选择")
                self.pause()
                return
            
            selected_location = locations[loc_choice - 1]
            
            # 显示该点位的雨伞
            umbrellas = self.umbrella_service.get_umbrellas_by_location(selected_location.id)
            available_umbrellas = [u for u in umbrellas if u.status.value == 'available']
            
            if not available_umbrellas:
                print("该点位暂无可用雨伞")
                self.pause()
                return
            
            print(f"\n{selected_location.name} 可用雨伞：")
            for i, umb in enumerate(available_umbrellas, 1):
                print(f"  {i}. 编码: {umb.umbrella_code}, 颜色: {umb.color}, 尺寸: {umb.size}")
            
            print()
            umb_choice = int(self.get_input("请选择雨伞编号（模拟扫码）"))
            if umb_choice < 1 or umb_choice > len(available_umbrellas):
                print("无效的选择")
                self.pause()
                return
            
            selected_umbrella = available_umbrellas[umb_choice - 1]
            
            # 确认借用
            confirm = self.get_input(f"确认借用雨伞 {selected_umbrella.umbrella_code}？(y/n)")
            if confirm.lower() != 'y':
                print("已取消借用")
                self.pause()
                return
            
            # 执行借用
            rental = self.rental_service.scan_and_rent(
                self.current_user.id,
                selected_umbrella.umbrella_code,
                selected_location.id
            )
            
            # 更新当前用户信息
            self.current_user = self.user_service.get_user(self.current_user.id)
            
            print(f"\n借用成功！")
            print(f"借用记录ID: {rental.id}")
            print(f"雨伞编码: {selected_umbrella.umbrella_code}")
            print(f"借用点位: {selected_location.name}")
            print(f"借用时间: {rental.borrow_time}")
            print(f"\n计费规则：前2小时免费，超出后每小时¥1.00，每日最高¥10.00")
            print(f"逾期规则：借用超过24小时视为逾期，收取违约金¥20.00")
        
        except ValueError as e:
            print(f"\n借用失败: {e}")
        
        self.pause()
    
    def _return_umbrella(self):
        """归还雨伞"""
        self.clear_screen()
        self.print_header("归还雨伞")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        # 检查是否有未归还的雨伞
        active_rental = self.rental_service.get_user_active_rental(self.current_user.id)
        
        if not active_rental:
            print("您没有正在进行中的借用记录")
            self.pause()
            return
        
        # 显示当前借用信息
        umbrella = self.umbrella_service.get_umbrella(active_rental.umbrella_id)
        borrow_location = self.location_service.get_location(active_rental.borrow_location_id)
        
        print("当前借用信息：")
        print(f"  雨伞编码: {umbrella.umbrella_code if umbrella else '未知'}")
        print(f"  借用点位: {borrow_location.name if borrow_location else '未知'}")
        print(f"  借用时间: {active_rental.borrow_time}")
        
        # 预估费用
        rental_fee, overdue_fee, total_fee = active_rental.calculate_fees()
        duration = active_rental.calculate_duration()
        
        print(f"  已借用时长: {duration:.2f} 小时")
        print(f"  预估费用:")
        print(f"    借用费用: ¥{rental_fee:.2f}")
        print(f"    逾期费用: ¥{overdue_fee:.2f}")
        print(f"    总计: ¥{total_fee:.2f}")
        
        # 显示可用归还点位
        return_locations = self.location_service.get_locations_with_empty_slots()
        if not return_locations:
            print("\n警告：当前所有点位都已满，无法归还！")
            self.pause()
            return
        
        print("\n可选归还点位：")
        for i, loc in enumerate(return_locations, 1):
            print(f"  {i}. {loc.name} (空余{loc.get_empty_slots()}个) - {loc.address}")
        
        try:
            loc_choice = int(self.get_input("\n请选择归还点位编号"))
            if loc_choice < 1 or loc_choice > len(return_locations):
                print("无效的选择")
                self.pause()
                return
            
            return_location = return_locations[loc_choice - 1]
            
            # 确认归还
            confirm = self.get_input(f"确认归还到 {return_location.name}？(y/n)")
            if confirm.lower() != 'y':
                print("已取消归还")
                self.pause()
                return
            
            # 执行归还
            rental = self.rental_service.return_umbrella(
                active_rental.id,
                return_location.id
            )
            
            # 更新当前用户信息
            self.current_user = self.user_service.get_user(self.current_user.id)
            
            print(f"\n归还成功！")
            print(f"归还点位: {return_location.name}")
            print(f"归还时间: {rental.return_time}")
            print(f"实际借用时长: {rental.rental_duration:.2f} 小时")
            print(f"费用明细：")
            print(f"  借用费用: ¥{rental.rental_fee:.2f}")
            print(f"  逾期费用: ¥{rental.overdue_fee:.2f}")
            print(f"  总计: ¥{rental.total_fee:.2f}")
            
            if rental.is_paid:
                print(f"支付状态: 已自动从账户扣除")
            else:
                print(f"支付状态: 待支付（请联系管理员）")
        
        except ValueError as e:
            print(f"\n归还失败: {e}")
        
        self.pause()
    
    def _deposit_money(self):
        """缴纳押金"""
        self.clear_screen()
        self.print_header("缴纳押金")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        print(f"当前押金: ¥{self.current_user.deposit:.2f}")
        print(f"最低押金要求: ¥99.00")
        
        try:
            amount_str = self.get_input("请输入缴纳金额")
            amount = float(amount_str)
            
            if amount <= 0:
                print("金额必须大于0")
                self.pause()
                return
            
            transaction = self.deposit_service.make_deposit(
                self.current_user.id,
                amount,
                "用户在线缴纳押金"
            )
            
            # 更新当前用户信息
            self.current_user = self.user_service.get_user(self.current_user.id)
            
            print(f"\n缴纳成功！")
            print(f"交易时间: {transaction.transaction_time}")
            print(f"缴纳金额: ¥{amount:.2f}")
            print(f"当前押金: ¥{self.current_user.deposit:.2f}")
        
        except ValueError as e:
            print(f"\n缴纳失败: {e}")
        
        self.pause()
    
    def _recharge_balance(self):
        """充值余额"""
        self.clear_screen()
        self.print_header("充值余额")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        print(f"当前余额: ¥{self.current_user.balance:.2f}")
        print(f"当前押金: ¥{self.current_user.deposit:.2f}")
        
        try:
            amount_str = self.get_input("请输入充值金额")
            amount = float(amount_str)
            
            if amount <= 0:
                print("金额必须大于0")
                self.pause()
                return
            
            success = self.user_service.recharge_balance(self.current_user.id, amount)
            
            if success:
                # 更新当前用户信息
                self.current_user = self.user_service.get_user(self.current_user.id)
                print(f"\n充值成功！")
                print(f"充值金额: ¥{amount:.2f}")
                print(f"当前余额: ¥{self.current_user.balance:.2f}")
            else:
                print("\n充值失败")
        
        except ValueError as e:
            print(f"\n充值失败: {e}")
        
        self.pause()
    
    def _view_account_info(self):
        """查看账户信息"""
        self.clear_screen()
        self.print_header("账户信息")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        status_info = self.deposit_service.get_user_deposit_status(self.current_user.id)
        
        print("基本信息：")
        print(f"  用户ID: {status_info['user_id']}")
        print(f"  姓名: {status_info['user_name']}")
        print(f"  手机号: {status_info['phone']}")
        print()
        print("账户状态：")
        print(f"  当前押金: ¥{status_info['current_deposit']:.2f}")
        print(f"  当前余额: ¥{status_info['current_balance']:.2f}")
        print(f"  可用资金: ¥{status_info['total_available']:.2f}")
        print(f"  最低押金要求: ¥{status_info['minimum_required']:.2f}")
        print(f"  是否满足押金要求: {'是' if status_info['meets_minimum'] else '否'}")
        print()
        print("使用记录：")
        print(f"  借用次数: {self.current_user.rental_count} 次")
        print(f"  逾期次数: {self.current_user.overdue_count} 次")
        print(f"  累计消费: ¥{self.current_user.total_spent:.2f}")
        print()
        if status_info['has_active_rental']:
            print("  状态: 有未归还的雨伞")
        else:
            print("  状态: 正常")
        
        # 显示交易记录
        transactions = self.deposit_service.get_user_transactions(self.current_user.id)
        if transactions:
            print("\n最近交易记录：")
            print(f"{'时间':<20} {'类型':<10} {'金额':<12} {'描述'}")
            print("-" * 65)
            for t in transactions[-10:]:  # 只显示最近10条
                t_type = '缴纳' if t.transaction_type == 'deposit' else ('退还' if t.transaction_type == 'refund' else '扣除')
                print(f"{t.transaction_time:<20} {t_type:<10} ¥{t.amount:<10.2f} {t.description}")
        
        self.pause()
    
    def _view_rental_history(self):
        """查看借用记录"""
        self.clear_screen()
        self.print_header("借用记录")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        rentals = self.rental_service.get_user_rentals(self.current_user.id)
        
        if not rentals:
            print("暂无借用记录")
        else:
            print(f"{'借用时间':<20} {'雨伞编码':<12} {'状态':<10} {'费用(元)':<10}")
            print("-" * 60)
            
            for rental in rentals:
                umbrella = self.umbrella_service.get_umbrella(rental.umbrella_id)
                umb_code = umbrella.umbrella_code if umbrella else '未知'
                status_map = {
                    'active': '进行中',
                    'completed': '已完成',
                    'overdue': '已逾期'
                }
                status = status_map.get(rental.status.value, rental.status.value)
                paid = '√' if rental.is_paid else '×'
                
                print(f"{rental.borrow_time:<20} {umb_code:<12} {status:<10} ¥{rental.total_fee:<8.2f} {paid}")
        
        self.pause()
    
    def _report_damage(self):
        """上报雨伞损坏"""
        self.clear_screen()
        self.print_header("上报雨伞损坏")
        
        if not self.current_user:
            print("请先登录")
            self.pause()
            return
        
        try:
            # 先获取用户当前借用的雨伞
            active_rental = self.rental_service.get_user_active_rental(self.current_user.id)
            
            umbrella_code = None
            if active_rental:
                umbrella = self.umbrella_service.get_umbrella(active_rental.umbrella_id)
                if umbrella:
                    umbrella_code = umbrella.umbrella_code
                    print(f"您当前正在借用雨伞: {umbrella_code}")
                    use_current = self.get_input("是否上报此雨伞损坏？(y/n)")
                    if use_current.lower() != 'y':
                        umbrella_code = None
            
            if not umbrella_code:
                umbrella_code = self.get_input("请输入雨伞编码")
            
            # 查找雨伞
            umbrella = self.umbrella_service.get_umbrella_by_code(umbrella_code)
            if not umbrella:
                print("雨伞不存在")
                self.pause()
                return
            
            # 输入损坏描述
            description = self.get_input("请描述损坏情况")
            
            # 选择损坏程度
            print("\n损坏程度：")
            print("  1. 轻微（如污渍、小划痕）")
            print("  2. 中等（如骨架松动、伞面小破损）")
            print("  3. 严重（如骨架断裂、伞面大破损）")
            print("  4. 完全损坏（无法使用）")
            
            severity_choice = int(self.get_input("请选择损坏程度 [1-4]"))
            severity_map = {
                1: DamageSeverity.MINOR,
                2: DamageSeverity.MODERATE,
                3: DamageSeverity.SEVERE,
                4: DamageSeverity.TOTAL
            }
            severity = severity_map.get(severity_choice, DamageSeverity.MODERATE)
            
            # 预估赔偿金额
            estimated_compensation = self.damage_service.COMPENSATION_AMOUNTS.get(severity, 0.0)
            print(f"\n预估赔偿金额: ¥{estimated_compensation:.2f}")
            
            # 确认上报
            confirm = self.get_input("确认上报？(y/n)")
            if confirm.lower() != 'y':
                print("已取消上报")
                self.pause()
                return
            
            # 执行上报
            report = self.damage_service.report_damage(
                umbrella.id,
                self.current_user.id,
                description,
                severity
            )
            
            print(f"\n上报成功！")
            print(f"报损记录ID: {report.id}")
            print(f"雨伞编码: {umbrella_code}")
            print(f"损坏程度: {severity.value}")
            print(f"损坏描述: {description}")
            print(f"上报时间: {report.report_time}")
            print(f"状态: 待处理")
        
        except ValueError as e:
            print(f"\n上报失败: {e}")
        
        self.pause()
    
    # ==================== 管理员功能 ====================
    
    def _location_management(self):
        """点位管理"""
        while True:
            self.clear_screen()
            self.print_header("点位管理")
            
            options = [
                "查看所有点位",
                "添加点位",
                "修改点位",
                "停用/启用点位",
                "删除点位"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._view_all_locations()
            elif choice == 2:
                self._add_location()
            elif choice == 3:
                self._edit_location()
            elif choice == 4:
                self._toggle_location()
            elif choice == 5:
                self._delete_location()
    
    def _view_all_locations(self):
        """查看所有点位"""
        self.clear_screen()
        self.print_header("所有点位列表")
        
        locations = self.location_service.get_all_locations()
        
        if not locations:
            print("暂无点位")
        else:
            print(f"{'ID':<8} {'名称':<15} {'地址':<25} {'容量':<8} {'可用':<8} {'状态':<10}")
            print("-" * 85)
            
            for loc in locations:
                status = "运营中" if loc.is_active else "已停用"
                print(f"{loc.id[-6:]:<8} {loc.name:<15} {loc.address:<25} {loc.capacity:<8} {loc.get_available_count():<8} {status:<10}")
        
        self.pause()
    
    def _add_location(self):
        """添加点位"""
        self.clear_screen()
        self.print_header("添加点位")
        
        try:
            name = self.get_input("点位名称")
            address = self.get_input("点位地址")
            capacity = int(self.get_input("点位容量"))
            description = self.get_input("点位描述（可选）", "")
            
            location = self.location_service.create_location(name, address, capacity, description)
            
            print(f"\n添加成功！")
            print(f"点位ID: {location.id}")
            print(f"点位名称: {location.name}")
        
        except ValueError as e:
            print(f"\n添加失败: {e}")
        
        self.pause()
    
    def _edit_location(self):
        """修改点位"""
        self.clear_screen()
        self.print_header("修改点位")
        
        locations = self.location_service.get_all_locations()
        if not locations:
            print("暂无点位")
            self.pause()
            return
        
        print("点位列表：")
        for i, loc in enumerate(locations, 1):
            print(f"  {i}. {loc.name} ({loc.address})")
        
        try:
            choice = int(self.get_input("\n请选择要修改的点位编号"))
            if choice < 1 or choice > len(locations):
                print("无效的选择")
                self.pause()
                return
            
            location = locations[choice - 1]
            
            print(f"\n当前信息：")
            print(f"  名称: {location.name}")
            print(f"  地址: {location.address}")
            print(f"  容量: {location.capacity}")
            print(f"  描述: {location.description}")
            
            print("\n输入新值（留空保持不变）：")
            new_name = self.get_input("点位名称", location.name)
            new_address = self.get_input("点位地址", location.address)
            new_capacity_str = self.get_input("点位容量", str(location.capacity))
            new_capacity = int(new_capacity_str) if new_capacity_str else location.capacity
            new_description = self.get_input("点位描述", location.description)
            
            # 检查新容量是否小于当前雨伞数量
            if new_capacity < location.get_available_count():
                print(f"\n新容量({new_capacity})小于当前雨伞数量({location.get_available_count()})，无法修改")
                self.pause()
                return
            
            updated = self.location_service.update_location(
                location.id,
                name=new_name,
                address=new_address,
                capacity=new_capacity,
                description=new_description
            )
            
            if updated:
                print("\n修改成功！")
            else:
                print("\n修改失败")
        
        except ValueError as e:
            print(f"\n修改失败: {e}")
        
        self.pause()
    
    def _toggle_location(self):
        """停用/启用点位"""
        self.clear_screen()
        self.print_header("停用/启用点位")
        
        locations = self.location_service.get_all_locations()
        if not locations:
            print("暂无点位")
            self.pause()
            return
        
        print("点位列表：")
        for i, loc in enumerate(locations, 1):
            status = "运营中" if loc.is_active else "已停用"
            print(f"  {i}. {loc.name} - {status}")
        
        try:
            choice = int(self.get_input("\n请选择点位编号"))
            if choice < 1 or choice > len(locations):
                print("无效的选择")
                self.pause()
                return
            
            location = locations[choice - 1]
            
            if location.is_active:
                success = self.location_service.deactivate_location(location.id)
                if success:
                    print(f"\n点位 {location.name} 已停用")
            else:
                success = self.location_service.activate_location(location.id)
                if success:
                    print(f"\n点位 {location.name} 已启用")
        
        except ValueError as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _delete_location(self):
        """删除点位"""
        self.clear_screen()
        self.print_header("删除点位")
        
        locations = self.location_service.get_all_locations()
        if not locations:
            print("暂无点位")
            self.pause()
            return
        
        print("点位列表：")
        for i, loc in enumerate(locations, 1):
            print(f"  {i}. {loc.name} ({loc.get_available_count()}把雨伞)")
        
        try:
            choice = int(self.get_input("\n请选择要删除的点位编号"))
            if choice < 1 or choice > len(locations):
                print("无效的选择")
                self.pause()
                return
            
            location = locations[choice - 1]
            
            # 确认删除
            confirm = self.get_input(f"确认删除点位 {location.name}？(y/n)")
            if confirm.lower() != 'y':
                print("已取消删除")
                self.pause()
                return
            
            success = self.location_service.delete_location(location.id)
            
            if success:
                print(f"\n点位 {location.name} 已删除")
            else:
                print("\n删除失败")
        
        except ValueError as e:
            print(f"\n删除失败: {e}")
        
        self.pause()
    
    def _umbrella_management(self):
        """雨伞管理"""
        while True:
            self.clear_screen()
            self.print_header("雨伞管理")
            
            options = [
                "查看所有雨伞",
                "添加雨伞",
                "分配雨伞到位点",
                "修改雨伞状态",
                "删除雨伞"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._view_all_umbrellas()
            elif choice == 2:
                self._add_umbrella()
            elif choice == 3:
                self._assign_umbrella()
            elif choice == 4:
                self._change_umbrella_status()
            elif choice == 5:
                self._delete_umbrella()
    
    def _view_all_umbrellas(self):
        """查看所有雨伞"""
        self.clear_screen()
        self.print_header("所有雨伞列表")
        
        umbrellas = self.umbrella_service.get_all_umbrellas()
        
        if not umbrellas:
            print("暂无雨伞")
        else:
            print(f"{'编码':<12} {'颜色':<8} {'尺寸':<8} {'状态':<10} {'借用次数':<10} {'所在点位'}")
            print("-" * 75)
            
            for umb in umbrellas:
                status_map = {
                    'available': '可用',
                    'rented': '借出',
                    'damaged': '损坏',
                    'maintenance': '维护',
                    'retired': '退役'
                }
                status = status_map.get(umb.status.value, umb.status.value)
                
                location_name = '无'
                if umb.current_location_id:
                    location = self.location_service.get_location(umb.current_location_id)
                    if location:
                        location_name = location.name
                
                print(f"{umb.umbrella_code:<12} {umb.color:<8} {umb.size:<8} {status:<10} {umb.rental_count:<10} {location_name}")
        
        self.pause()
    
    def _add_umbrella(self):
        """添加雨伞"""
        self.clear_screen()
        self.print_header("添加雨伞")
        
        try:
            umbrella_code = self.get_input("雨伞编码（用于扫码识别）")
            color = self.get_input("雨伞颜色", "蓝色")
            size = self.get_input("雨伞尺寸", "标准")
            
            umbrella = self.umbrella_service.create_umbrella(umbrella_code, color, size)
            
            print(f"\n添加成功！")
            print(f"雨伞ID: {umbrella.id}")
            print(f"雨伞编码: {umbrella.umbrella_code}")
            
            # 询问是否分配到点位
            assign = self.get_input("是否分配到点位？(y/n)")
            if assign.lower() == 'y':
                locations = self.location_service.get_locations_with_empty_slots()
                if not locations:
                    print("所有点位已满，无法分配")
                else:
                    print("\n可选点位：")
                    for i, loc in enumerate(locations, 1):
                        print(f"  {i}. {loc.name} (空余{loc.get_empty_slots()}个)")
                    
                    loc_choice = int(self.get_input("\n请选择点位编号"))
                    if 1 <= loc_choice <= len(locations):
                        selected_loc = locations[loc_choice - 1]
                        self.location_service.add_umbrella_to_location(selected_loc.id, umbrella.id)
                        self.umbrella_service.update_umbrella(umbrella.id, current_location_id=selected_loc.id)
                        print(f"\n已分配到 {selected_loc.name}")
        
        except ValueError as e:
            print(f"\n添加失败: {e}")
        
        self.pause()
    
    def _assign_umbrella(self):
        """分配雨伞到位点"""
        self.clear_screen()
        self.print_header("分配雨伞到位点")
        
        # 获取未分配的雨伞
        all_umbrellas = self.umbrella_service.get_all_umbrellas()
        available_umbrellas = [
            umb for umb in all_umbrellas 
            if umb.status.value == 'available' and not umb.current_location_id
        ]
        
        if not available_umbrellas:
            print("暂无可用分配的雨伞")
            self.pause()
            return
        
        print("可用雨伞：")
        for i, umb in enumerate(available_umbrellas, 1):
            print(f"  {i}. {umb.umbrella_code} ({umb.color}, {umb.size})")
        
        try:
            umb_choice = int(self.get_input("\n请选择雨伞编号"))
            if umb_choice < 1 or umb_choice > len(available_umbrellas):
                print("无效的选择")
                self.pause()
                return
            
            umbrella = available_umbrellas[umb_choice - 1]
            
            # 获取有空位的点位
            locations = self.location_service.get_locations_with_empty_slots()
            if not locations:
                print("所有点位已满，无法分配")
                self.pause()
                return
            
            print("\n可选点位：")
            for i, loc in enumerate(locations, 1):
                print(f"  {i}. {loc.name} (空余{loc.get_empty_slots()}个)")
            
            loc_choice = int(self.get_input("\n请选择点位编号"))
            if loc_choice < 1 or loc_choice > len(locations):
                print("无效的选择")
                self.pause()
                return
            
            location = locations[loc_choice - 1]
            
            # 执行分配
            self.location_service.add_umbrella_to_location(location.id, umbrella.id)
            self.umbrella_service.update_umbrella(umbrella.id, current_location_id=location.id)
            
            print(f"\n分配成功！")
            print(f"雨伞 {umbrella.umbrella_code} 已分配到 {location.name}")
        
        except ValueError as e:
            print(f"\n分配失败: {e}")
        
        self.pause()
    
    def _change_umbrella_status(self):
        """修改雨伞状态"""
        self.clear_screen()
        self.print_header("修改雨伞状态")
        
        umbrellas = self.umbrella_service.get_all_umbrellas()
        if not umbrellas:
            print("暂无雨伞")
            self.pause()
            return
        
        print("雨伞列表：")
        for i, umb in enumerate(umbrellas, 1):
            status_map = {
                'available': '可用',
                'rented': '借出',
                'damaged': '损坏',
                'maintenance': '维护',
                'retired': '退役'
            }
            status = status_map.get(umb.status.value, umb.status.value)
            print(f"  {i}. {umb.umbrella_code} - {status}")
        
        try:
            choice = int(self.get_input("\n请选择雨伞编号"))
            if choice < 1 or choice > len(umbrellas):
                print("无效的选择")
                self.pause()
                return
            
            umbrella = umbrellas[choice - 1]
            
            print("\n可选状态：")
            print("  1. 可用")
            print("  2. 维护中")
            print("  3. 退役")
            
            status_choice = int(self.get_input("请选择新状态 [1-3]"))
            
            status_map = {
                1: 'available',
                2: 'maintenance',
                3: 'retired'
            }
            
            new_status = status_map.get(status_choice)
            if not new_status:
                print("无效的选择")
                self.pause()
                return
            
            # 执行状态变更
            if new_status == 'available':
                self.umbrella_service.mark_as_available(umbrella.id)
            elif new_status == 'maintenance':
                self.umbrella_service.mark_as_maintenance(umbrella.id)
            elif new_status == 'retired':
                self.umbrella_service.mark_as_retired(umbrella.id)
            
            print(f"\n状态已修改为: {new_status}")
        
        except ValueError as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _delete_umbrella(self):
        """删除雨伞"""
        self.clear_screen()
        self.print_header("删除雨伞")
        
        umbrellas = self.umbrella_service.get_all_umbrellas()
        if not umbrellas:
            print("暂无雨伞")
            self.pause()
            return
        
        print("雨伞列表：")
        for i, umb in enumerate(umbrellas, 1):
            print(f"  {i}. {umb.umbrella_code}")
        
        try:
            choice = int(self.get_input("\n请选择要删除的雨伞编号"))
            if choice < 1 or choice > len(umbrellas):
                print("无效的选择")
                self.pause()
                return
            
            umbrella = umbrellas[choice - 1]
            
            # 确认删除
            confirm = self.get_input(f"确认删除雨伞 {umbrella.umbrella_code}？(y/n)")
            if confirm.lower() != 'y':
                print("已取消删除")
                self.pause()
                return
            
            success = self.umbrella_service.delete_umbrella(umbrella.id)
            
            if success:
                print(f"\n雨伞 {umbrella.umbrella_code} 已删除")
            else:
                print("\n删除失败")
        
        except ValueError as e:
            print(f"\n删除失败: {e}")
        
        self.pause()
    
    def _user_management(self):
        """用户管理"""
        while True:
            self.clear_screen()
            self.print_header("用户管理")
            
            options = [
                "查看所有用户",
                "查看用户详情",
                "冻结/激活用户",
                "加入/移出黑名单",
                "扣除用户费用"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._view_all_users()
            elif choice == 2:
                self._view_user_detail()
            elif choice == 3:
                self._toggle_user_status()
            elif choice == 4:
                self._toggle_blacklist()
            elif choice == 5:
                self._deduct_user_fee()
    
    def _view_all_users(self):
        """查看所有用户"""
        self.clear_screen()
        self.print_header("所有用户列表")
        
        users = self.user_service.get_all_users()
        
        if not users:
            print("暂无用户")
        else:
            print(f"{'手机号':<15} {'姓名':<10} {'押金':<10} {'余额':<10} {'借用次数':<10} {'状态'}")
            print("-" * 80)
            
            for user in users:
                status_map = {
                    'active': '正常',
                    'suspended': '冻结',
                    'blacklisted': '黑名单'
                }
                status = status_map.get(user.status.value, user.status.value)
                
                print(f"{user.phone:<15} {(user.name or '-'):<10} ¥{user.deposit:<8.2f} ¥{user.balance:<8.2f} {user.rental_count:<10} {status}")
        
        self.pause()
    
    def _view_user_detail(self):
        """查看用户详情"""
        self.clear_screen()
        self.print_header("查看用户详情")
        
        try:
            phone = self.get_input("请输入用户手机号")
            user = self.user_service.get_user_by_phone(phone)
            
            if not user:
                print("用户不存在")
            else:
                status_info = self.deposit_service.get_user_deposit_status(user.id)
                
                print("基本信息：")
                print(f"  用户ID: {user.id}")
                print(f"  姓名: {user.name or '未设置'}")
                print(f"  手机号: {user.phone}")
                print(f"  注册时间: {user.created_at}")
                print()
                print("账户信息：")
                print(f"  押金: ¥{user.deposit:.2f}")
                print(f"  余额: ¥{user.balance:.2f}")
                print(f"  可用资金: ¥{status_info['total_available']:.2f}")
                print()
                print("使用记录：")
                print(f"  借用次数: {user.rental_count} 次")
                print(f"  逾期次数: {user.overdue_count} 次")
                print(f"  累计消费: ¥{user.total_spent:.2f}")
                print()
                if user.current_rental_id:
                    print(f"  当前借用: 有 (记录ID: {user.current_rental_id})")
                else:
                    print(f"  当前借用: 无")
                
                # 显示借用记录
                rentals = self.rental_service.get_user_rentals(user.id)
                if rentals:
                    print("\n最近借用记录：")
                    print(f"{'时间':<20} {'状态':<10} {'费用(元)'}")
                    print("-" * 45)
                    for r in rentals[-5:]:
                        status_map = {'active': '进行中', 'completed': '已完成', 'overdue': '已逾期'}
                        status = status_map.get(r.status.value, r.status.value)
                        print(f"{r.borrow_time:<20} {status:<10} ¥{r.total_fee:.2f}")
        
        except Exception as e:
            print(f"\n查询失败: {e}")
        
        self.pause()
    
    def _toggle_user_status(self):
        """冻结/激活用户"""
        self.clear_screen()
        self.print_header("冻结/激活用户")
        
        try:
            phone = self.get_input("请输入用户手机号")
            user = self.user_service.get_user_by_phone(phone)
            
            if not user:
                print("用户不存在")
            else:
                print(f"用户: {user.name or '未设置'} ({user.phone})")
                print(f"当前状态: {user.status.value}")
                
                if user.status.value == 'active':
                    confirm = self.get_input("确认冻结该用户？(y/n)")
                    if confirm.lower() == 'y':
                        self.user_service.suspend_user(user.id)
                        print("用户已冻结")
                elif user.status.value == 'suspended':
                    confirm = self.get_input("确认激活该用户？(y/n)")
                    if confirm.lower() == 'y':
                        self.user_service.activate_user(user.id)
                        print("用户已激活")
                else:
                    print("黑名单用户无法直接激活")
        
        except Exception as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _toggle_blacklist(self):
        """加入/移出黑名单"""
        self.clear_screen()
        self.print_header("加入/移出黑名单")
        
        try:
            phone = self.get_input("请输入用户手机号")
            user = self.user_service.get_user_by_phone(phone)
            
            if not user:
                print("用户不存在")
            else:
                print(f"用户: {user.name or '未设置'} ({user.phone})")
                print(f"当前状态: {user.status.value}")
                
                if user.status.value == 'blacklisted':
                    confirm = self.get_input("确认移出黑名单？(y/n)")
                    if confirm.lower() == 'y':
                        self.user_service.activate_user(user.id)
                        print("用户已移出黑名单")
                else:
                    confirm = self.get_input("确认加入黑名单？(y/n)")
                    if confirm.lower() == 'y':
                        self.user_service.add_to_blacklist(user.id)
                        print("用户已加入黑名单")
        
        except Exception as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _deduct_user_fee(self):
        """扣除用户费用"""
        self.clear_screen()
        self.print_header("扣除用户费用")
        
        try:
            phone = self.get_input("请输入用户手机号")
            user = self.user_service.get_user_by_phone(phone)
            
            if not user:
                print("用户不存在")
                self.pause()
                return
            
            print(f"用户: {user.name or '未设置'} ({user.phone})")
            print(f"当前押金: ¥{user.deposit:.2f}")
            print(f"当前余额: ¥{user.balance:.2f}")
            print(f"可用资金: ¥{user.deposit + user.balance:.2f}")
            
            amount = float(self.get_input("\n请输入扣除金额"))
            reason = self.get_input("请输入扣除原因")
            
            if amount <= 0:
                print("金额必须大于0")
                self.pause()
                return
            
            total_available = user.deposit + user.balance
            if total_available < amount:
                print(f"可用资金不足（需要¥{amount:.2f}，当前¥{total_available:.2f}）")
                self.pause()
                return
            
            success = self.user_service.deduct_balance(user.id, amount)
            
            if success:
                # 记录交易
                self.deposit_service.deduct_from_deposit(user.id, amount, reason)
                print(f"\n扣除成功！已扣除¥{amount:.2f}")
            else:
                print("\n扣除失败")
        
        except ValueError as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _damage_management(self):
        """报损处理"""
        while True:
            self.clear_screen()
            self.print_header("报损处理")
            
            options = [
                "查看所有报损记录",
                "处理报损",
                "查看报损统计"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._view_all_damage_reports()
            elif choice == 2:
                self._process_damage_report()
            elif choice == 3:
                self._view_damage_statistics()
    
    def _view_all_damage_reports(self):
        """查看所有报损记录"""
        self.clear_screen()
        self.print_header("所有报损记录")
        
        reports = self.damage_service.get_all_reports()
        
        if not reports:
            print("暂无报损记录")
        else:
            print(f"{'上报时间':<20} {'雨伞编码':<12} {'状态':<10} {'程度':<10} {'赔偿金额'}")
            print("-" * 75)
            
            for report in reports:
                umbrella = self.umbrella_service.get_umbrella(report.umbrella_id)
                umb_code = umbrella.umbrella_code if umbrella else '未知'
                
                status_map = {
                    'pending': '待处理',
                    'processing': '处理中',
                    'resolved': '已解决',
                    'rejected': '已驳回'
                }
                status = status_map.get(report.status.value, report.status.value)
                
                severity_map = {
                    'minor': '轻微',
                    'moderate': '中等',
                    'severe': '严重',
                    'total': '完全'
                }
                severity = severity_map.get(report.severity.value, report.severity.value)
                
                compensation = f"¥{report.compensation_amount:.2f}" if report.compensation_amount else '-'
                
                print(f"{report.report_time:<20} {umb_code:<12} {status:<10} {severity:<10} {compensation}")
        
        self.pause()
    
    def _process_damage_report(self):
        """处理报损"""
        self.clear_screen()
        self.print_header("处理报损")
        
        # 显示待处理和处理中的报损
        pending = self.damage_service.get_reports_by_status('pending')
        processing = self.damage_service.get_reports_by_status('processing')
        
        all_reports = pending + processing
        
        if not all_reports:
            print("暂无需要处理的报损记录")
            self.pause()
            return
        
        print("待处理报损：")
        for i, report in enumerate(all_reports, 1):
            umbrella = self.umbrella_service.get_umbrella(report.umbrella_id)
            umb_code = umbrella.umbrella_code if umbrella else '未知'
            severity_map = {'minor': '轻微', 'moderate': '中等', 'severe': '严重', 'total': '完全'}
            severity = severity_map.get(report.severity.value, report.severity.value)
            print(f"  {i}. {umb_code} - {severity} - {report.status.value}")
        
        try:
            choice = int(self.get_input("\n请选择报损记录编号"))
            if choice < 1 or choice > len(all_reports):
                print("无效的选择")
                self.pause()
                return
            
            report = all_reports[choice - 1]
            umbrella = self.umbrella_service.get_umbrella(report.umbrella_id)
            
            # 显示详情
            print("\n报损详情：")
            print(f"  雨伞编码: {umbrella.umbrella_code if umbrella else '未知'}")
            print(f"  上报时间: {report.report_time}")
            print(f"  损坏程度: {report.severity.value}")
            print(f"  损坏描述: {report.description}")
            print(f"  当前状态: {report.status.value}")
            
            # 预估赔偿金额
            estimated = self.damage_service.COMPENSATION_AMOUNTS.get(report.severity, 0.0)
            print(f"\n预估赔偿金额: ¥{estimated:.2f}")
            
            # 选择操作
            print("\n操作选项：")
            print("  1. 开始处理")
            print("  2. 解决（收取赔偿）")
            print("  3. 驳回")
            
            action = int(self.get_input("请选择操作 [1-3]"))
            
            if action == 1:
                # 开始处理
                if report.status.value != 'pending':
                    print("该报损已在处理中或已完成")
                else:
                    notes = self.get_input("请输入处理备注（可选）", "")
                    self.damage_service.start_processing(report.id, 'admin', notes)
                    print("已开始处理")
            
            elif action == 2:
                # 解决
                notes = self.get_input("请输入解决备注", "")
                amount_str = self.get_input(f"赔偿金额（默认¥{estimated:.2f}）", str(estimated))
                amount = float(amount_str) if amount_str else estimated
                
                # 询问是否向用户收取
                charge_choice = self.get_input("是否向用户收取赔偿？(y/n)")
                charge_to_user = None
                
                if charge_choice.lower() == 'y':
                    # 查找上报用户
                    reporter = self.user_service.get_user(report.reporter_id)
                    if reporter:
                        print(f"上报用户: {reporter.name or '未设置'} ({reporter.phone})")
                        charge_to_user = report.reporter_id
                    else:
                        phone = self.get_input("请输入收取赔偿的用户手机号")
                        user = self.user_service.get_user_by_phone(phone)
                        if user:
                            charge_to_user = user.id
                
                self.damage_service.resolve_report(
                    report.id,
                    'admin',
                    notes,
                    amount,
                    charge_to_user
                )
                print("报损已解决")
            
            elif action == 3:
                # 驳回
                notes = self.get_input("请输入驳回原因", "")
                self.damage_service.reject_report(report.id, 'admin', notes)
                print("报损已驳回")
        
        except ValueError as e:
            print(f"\n操作失败: {e}")
        
        self.pause()
    
    def _view_damage_statistics(self):
        """查看报损统计"""
        self.clear_screen()
        self.print_header("报损统计")
        
        stats = self.damage_service.get_damage_statistics()
        
        print("报损概览：")
        print(f"  总报损数: {stats['total_reports']} 笔")
        print(f"  待处理: {stats['pending']} 笔")
        print(f"  处理中: {stats['processing']} 笔")
        print(f"  已解决: {stats['resolved']} 笔")
        print(f"  已驳回: {stats['rejected']} 笔")
        print()
        print("赔偿情况：")
        print(f"  总赔偿金额: ¥{stats['total_compensation']:.2f}")
        print(f"  已收取: ¥{stats['collected_compensation']:.2f}")
        print(f"  未收取: ¥{stats['uncollected_compensation']:.2f}")
        print()
        print("损坏程度分布：")
        for severity, count in stats['severity_distribution'].items():
            print(f"  {severity}: {count} 笔")
        
        self.pause()
    
    def _statistics_reports(self):
        """统计报表"""
        while True:
            self.clear_screen()
            self.print_header("统计报表")
            
            options = [
                "运营概览",
                "近7日借用统计",
                "点位借用排名",
                "用户借用排名",
                "雨伞使用统计",
                "逾期统计",
                "导出报表"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._show_overview_report()
            elif choice == 2:
                self._show_daily_report()
            elif choice == 3:
                self._show_location_ranking()
            elif choice == 4:
                self._show_user_ranking()
            elif choice == 5:
                self._show_umbrella_usage()
            elif choice == 6:
                self._show_overdue_stats()
            elif choice == 7:
                self._export_report()
    
    def _show_overview_report(self):
        """显示运营概览"""
        self.clear_screen()
        report = self.statistics_service.generate_report('overview')
        print(report)
        self.pause()
    
    def _show_daily_report(self):
        """显示每日统计"""
        self.clear_screen()
        report = self.statistics_service.generate_report('daily')
        print(report)
        self.pause()
    
    def _show_location_ranking(self):
        """显示点位排名"""
        self.clear_screen()
        self.print_header("点位借用排名")
        
        ranking = self.statistics_service.get_location_ranking(10)
        
        if not ranking:
            print("暂无数据")
        else:
            print(f"{'排名':<4} {'点位名称':<15} {'借用数':<8} {'归还数':<8} {'收入(元)':<10}")
            print("-" * 55)
            
            for i, loc in enumerate(ranking, 1):
                print(f"{i:<4} {loc['location_name']:<15} {loc['borrow_count']:<8} {loc['return_count']:<8} ¥{loc['total_fee']:<9.2f}")
        
        self.pause()
    
    def _show_user_ranking(self):
        """显示用户排名"""
        self.clear_screen()
        self.print_header("用户借用排名")
        
        ranking = self.statistics_service.get_user_ranking(10)
        
        if not ranking:
            print("暂无数据")
        else:
            print(f"{'排名':<4} {'姓名':<12} {'手机号':<15} {'借用数':<8} {'消费(元)':<10}")
            print("-" * 55)
            
            for i, user in enumerate(ranking, 1):
                print(f"{i:<4} {user['user_name']:<12} {user['phone']:<15} {user['rental_count']:<8} ¥{user['total_spent']:<9.2f}")
        
        self.pause()
    
    def _show_umbrella_usage(self):
        """显示雨伞使用统计"""
        self.clear_screen()
        self.print_header("雨伞使用统计")
        
        stats = self.statistics_service.get_umbrella_usage_statistics()
        
        print(f"雨伞总数: {stats['total_umbrellas']} 把")
        print(f"总借用次数: {stats['total_rental_count']} 次")
        print(f"总借用时长: {stats['total_rental_hours']} 小时")
        print(f"平均借用次数: {stats['avg_rental_count']} 次/把")
        print(f"平均借用时长: {stats['avg_rental_hours']} 小时/把")
        
        if stats['most_used']:
            print(f"\n使用最多的雨伞：")
            print(f"  编码: {stats['most_used']['code']}")
            print(f"  借用次数: {stats['most_used']['rental_count']} 次")
            print(f"  总时长: {stats['most_used']['total_hours']} 小时")
        
        if stats['least_used']:
            print(f"\n使用最少的雨伞：")
            print(f"  编码: {stats['least_used']['code']}")
            print(f"  借用次数: {stats['least_used']['rental_count']} 次")
        
        self.pause()
    
    def _show_overdue_stats(self):
        """显示逾期统计"""
        self.clear_screen()
        self.print_header("逾期统计")
        
        stats = self.statistics_service.get_overdue_statistics()
        
        print(f"逾期记录总数: {stats['total_overdue_records']} 笔")
        print(f"当前逾期未还: {stats['active_overdue']} 笔")
        print(f"总逾期费用: ¥{stats['total_overdue_fee']:.2f}")
        print(f"已收取: ¥{stats['collected_overdue_fee']:.2f}")
        print(f"未收取: ¥{stats['uncollected_overdue_fee']:.2f}")
        
        if stats['top_overdue_users']:
            print(f"\n逾期次数最多的用户：")
            for user in stats['top_overdue_users']:
                print(f"  {user['name']} ({user['phone']}): {user['overdue_count']} 次")
        
        self.pause()
    
    def _export_report(self):
        """导出报表"""
        self.clear_screen()
        self.print_header("导出报表")
        
        try:
            # 备份所有数据
            backup_dir = self.storage.backup_all()
            print(f"数据已备份到: {backup_dir}")
            
            # 生成文本报表
            overview_report = self.statistics_service.generate_report('overview')
            daily_report = self.statistics_service.generate_report('daily')
            
            # 保存到文件
            report_file = os.path.join(self.storage.get_data_dir(), f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt')
            
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(overview_report)
                f.write('\n\n')
                f.write(daily_report)
            
            print(f"报表已导出到: {report_file}")
        
        except Exception as e:
            print(f"导出失败: {e}")
        
        self.pause()
    
    def _overdue_management(self):
        """逾期管理"""
        while True:
            self.clear_screen()
            self.print_header("逾期管理")
            
            options = [
                "查看逾期记录",
                "查看逾期统计",
                "执行逾期处理",
                "查看逾期配置"
            ]
            self.print_menu(options)
            
            choice = self.get_choice(len(options))
            
            if choice == 0:
                break
            elif choice == 1:
                self._view_overdue_records()
            elif choice == 2:
                self._view_overdue_service_statistics()
            elif choice == 3:
                self._execute_overdue_processing()
            elif choice == 4:
                self._view_overdue_config()
    
    def _view_overdue_records(self):
        """查看逾期记录"""
        self.clear_screen()
        self.print_header("逾期记录")
        
        records = self.overdue_service.get_active_overdue_records()
        
        if not records:
            print("暂无逾期记录")
        else:
            level_map = {
                'level_1': '轻度(1-3天)',
                'level_2': '中度(4-7天)',
                'level_3': '重度(8-14天)',
                'level_4': '严重(15天以上)'
            }
            
            print(f"{'逾期等级':<12} {'逾期天数':<10} {'总费用':<12} {'已收':<10} {'剩余':<10} {'提醒次数'}")
            print("-" * 75)
            
            for record in records:
                user = self.user_service.get_user(record.user_id)
                umbrella = self.umbrella_service.get_umbrella(record.umbrella_id)
                
                level = level_map.get(record.overdue_level.value, record.overdue_level.value)
                days = round(record.get_overdue_days(), 1)
                total_fee = record.total_overdue_fee
                collected = record.collected_fee
                remaining = record.get_remaining_fee()
                
                print(f"{level:<12} {days:<10} ¥{total_fee:<10.2f} ¥{collected:<8.2f} ¥{remaining:<8.2f} {record.reminder_count}")
        
        self.pause()
    
    def _view_overdue_service_statistics(self):
        """查看逾期统计（来自OverdueService）"""
        self.clear_screen()
        self.print_header("逾期统计详情")
        
        stats = self.overdue_service.get_overdue_statistics()
        
        print("逾期概览：")
        print(f"  逾期记录总数: {stats['total_records']} 笔")
        print(f"  未解决逾期: {stats['active_records']} 笔")
        print(f"  已解决逾期: {stats['resolved_records']} 笔")
        print()
        print("逾期等级分布：")
        for level, count in stats['level_distribution'].items():
            level_name = {
                'level_1': '轻度(1-3天)',
                'level_2': '中度(4-7天)',
                'level_3': '重度(8-14天)',
                'level_4': '严重(15天以上)'
            }.get(level, level)
            print(f"  {level_name}: {count} 笔")
        print()
        print("费用统计：")
        print(f"  逾期费用总计: ¥{stats['total_fee']:.2f}")
        print(f"  已收取: ¥{stats['collected_fee']:.2f}")
        print(f"  未收取: ¥{stats['uncollected_fee']:.2f}")
        print()
        print("未解决逾期费用：")
        print(f"  逾期费用总计: ¥{stats['active_total_fee']:.2f}")
        print(f"  已收取: ¥{stats['active_collected_fee']:.2f}")
        print(f"  未收取: ¥{stats['active_uncollected_fee']:.2f}")
        print()
        print(f"受影响用户数: {stats['affected_users']} 人")
        
        self.pause()
    
    def _execute_overdue_processing(self):
        """执行逾期处理"""
        self.clear_screen()
        self.print_header("执行逾期处理")
        
        print("正在处理所有逾期借用记录...")
        print()
        
        stats = self.rental_service.process_overdue()
        
        print("处理结果：")
        print(f"  检查借用记录: {stats['total_checked']} 笔")
        print(f"  新逾期记录: {stats['new_overdue']} 笔")
        print(f"  更新逾期记录: {stats['updated_overdue']} 笔")
        print(f"  自动扣费: {stats['auto_deducted']} 笔")
        print(f"  发送提醒: {stats['reminders_sent']} 次")
        print(f"  冻结用户: {stats['users_suspended']} 人")
        print(f"  加入黑名单: {stats['users_blacklisted']} 人")
        
        self.pause()
    
    def _view_overdue_config(self):
        """查看逾期配置"""
        self.clear_screen()
        self.print_header("逾期配置")
        
        config = self.overdue_service.get_overdue_statistics()['config']
        
        print("逾期费用配置：")
        print(f"  逾期阈值: {config['overdue_threshold_hours']} 小时")
        print(f"  基础违约金: ¥{config['base_penalty']:.2f}")
        print(f"  每日逾期费率: ¥{config['daily_rate']:.2f}")
        print(f"  逾期费用上限: ¥{config['max_fee']:.2f}")
        print()
        print("逾期分级策略：")
        print("  Level 1 (1-3天): 发送提醒")
        print("  Level 2 (4-7天): 发送提醒 + 自动扣费")
        print("  Level 3 (8-14天): 发送提醒 + 自动扣费 + 冻结账户")
        print("  Level 4 (15天以上): 发送提醒 + 自动扣费 + 冻结账户 + 加入黑名单")
        print()
        print("提醒间隔: 24小时")
        
        self.pause()