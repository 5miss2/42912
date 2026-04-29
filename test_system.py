#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
系统功能测试脚本
"""

import sys
sys.path.insert(0, '.')

def test_all():
    """测试所有核心功能"""
    print("=" * 60)
    print("共享雨伞系统 - 功能测试")
    print("=" * 60)
    
    # 测试1: 导入模块
    print("\n[测试1] 模块导入")
    try:
        from ui.cli import CLI
        print("  ✓ CLI导入成功")
    except Exception as e:
        print(f"  ✗ CLI导入失败: {e}")
        return False
    
    # 测试2: 初始化CLI
    print("\n[测试2] CLI初始化")
    try:
        cli = CLI()
        print("  ✓ CLI初始化成功")
    except Exception as e:
        print(f"  ✗ CLI初始化失败: {e}")
        return False
    
    # 测试3: 点位管理
    print("\n[测试3] 点位管理")
    try:
        loc = cli.location_service.create_location('测试点位', '测试地址', 10)
        print(f"  ✓ 创建点位成功: {loc.name}")
        
        locations = cli.location_service.get_all_locations()
        print(f"  ✓ 获取点位列表: {len(locations)} 个")
    except Exception as e:
        print(f"  ✗ 点位管理失败: {e}")
        return False
    
    # 测试4: 雨伞管理
    print("\n[测试4] 雨伞管理")
    try:
        umbrella = cli.umbrella_service.create_umbrella('UMTEST001', '蓝色', '标准')
        print(f"  ✓ 创建雨伞成功: {umbrella.umbrella_code}")
        
        # 分配雨伞到位点
        cli.location_service.add_umbrella_to_location(loc.id, umbrella.id)
        cli.umbrella_service.update_umbrella(umbrella.id, current_location_id=loc.id)
        print(f"  ✓ 分配雨伞到位点成功")
    except Exception as e:
        print(f"  ✗ 雨伞管理失败: {e}")
        return False
    
    # 测试5: 用户管理
    print("\n[测试5] 用户管理")
    try:
        user = cli.user_service.register_user('13900139999', '测试用户', 99.0)
        print(f"  ✓ 创建用户成功: {user.name} ({user.phone})")
        
        # 检查是否可以借用
        can_rent = cli.user_service.can_rent(user.id)
        print(f"  ✓ 用户可借用: {can_rent}")
    except Exception as e:
        print(f"  ✗ 用户管理失败: {e}")
        return False
    
    # 测试6: 借用管理
    print("\n[测试6] 借用管理")
    try:
        rental = cli.rental_service.scan_and_rent(user.id, 'UMTEST001', loc.id)
        print(f"  ✓ 借用雨伞成功: {rental.id[:8]}...")
        
        # 检查雨伞状态
        umbrella_after = cli.umbrella_service.get_umbrella(umbrella.id)
        print(f"  ✓ 雨伞状态变为: {umbrella_after.status.value}")
    except Exception as e:
        print(f"  ✗ 借用管理失败: {e}")
        return False
    
    # 测试7: 归还管理
    print("\n[测试7] 归还管理")
    try:
        returned = cli.rental_service.return_umbrella(rental.id, loc.id)
        print(f"  ✓ 归还雨伞成功")
        print(f"    - 借用时长: {returned.rental_duration:.2f} 小时")
        print(f"    - 费用: ¥{returned.total_fee:.2f}")
        
        # 检查雨伞状态
        umbrella_returned = cli.umbrella_service.get_umbrella(umbrella.id)
        print(f"  ✓ 雨伞状态恢复为: {umbrella_returned.status.value}")
    except Exception as e:
        print(f"  ✗ 归还管理失败: {e}")
        return False
    
    # 测试8: 押金管理
    print("\n[测试8] 押金管理")
    try:
        deposit_stats = cli.deposit_service.get_user_deposit_status(user.id)
        print(f"  ✓ 获取押金状态成功")
        print(f"    - 当前押金: ¥{deposit_stats['current_deposit']:.2f}")
        print(f"    - 当前余额: ¥{deposit_stats['current_balance']:.2f}")
    except Exception as e:
        print(f"  ✗ 押金管理失败: {e}")
        return False
    
    # 测试9: 报损管理
    print("\n[测试9] 报损管理")
    try:
        report = cli.damage_service.report_damage(umbrella.id, user.id, '测试报损')
        print(f"  ✓ 创建报损记录成功: {report.id[:8]}...")
    except Exception as e:
        print(f"  ✗ 报损管理失败: {e}")
        return False
    
    # 测试10: 逾期处理服务
    print("\n[测试10] 逾期处理服务")
    try:
        stats = cli.overdue_service.get_overdue_statistics()
        print(f"  ✓ 获取逾期统计成功")
        print(f"    - 逾期记录总数: {stats['total_records']}")
        print(f"    - 未解决逾期: {stats['active_records']}")
    except Exception as e:
        print(f"  ✗ 逾期服务失败: {e}")
        return False
    
    # 测试11: 统计服务
    print("\n[测试11] 统计服务")
    try:
        overview = cli.statistics_service.get_overview_statistics()
        print(f"  ✓ 获取概览统计成功")
        print(f"    - 雨伞总数: {overview['umbrellas']['total']}")
        print(f"    - 用户总数: {overview['users']['total']}")
        print(f"    - 借用总数: {overview['rentals']['total']}")
    except Exception as e:
        print(f"  ✗ 统计服务失败: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("所有核心功能测试通过！")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = test_all()
    sys.exit(0 if success else 1)