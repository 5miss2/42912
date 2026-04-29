#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
初始化测试数据
"""

from storage.json_storage import JSONStorage
from services import (
    LocationService, UmbrellaService, UserService,
    RentalService, DepositService, DamageService, StatisticsService,
    OverdueService
)


def init_test_data():
    """初始化测试数据"""
    print("正在初始化测试数据...")
    
    # 初始化存储
    storage = JSONStorage()
    
    # 初始化服务（注意顺序，逾期服务依赖其他服务）
    location_service = LocationService(storage)
    umbrella_service = UmbrellaService(storage)
    user_service = UserService(storage)
    deposit_service = DepositService(storage, user_service)
    
    # 初始化逾期服务
    overdue_service = OverdueService(
        storage,
        None,  # 先设为None，稍后设置
        user_service,
        umbrella_service,
        deposit_service
    )
    
    # 初始化借用服务（传入逾期服务）
    rental_service = RentalService(
        storage, user_service, umbrella_service, location_service, overdue_service
    )
    
    # 更新逾期服务的rental_service引用
    overdue_service.rental_service = rental_service
    
    damage_service = DamageService(storage, umbrella_service, user_service, deposit_service)
    statistics_service = StatisticsService(
        storage, rental_service, umbrella_service, user_service,
        location_service, deposit_service, damage_service
    )
    
    # 检查是否已有数据
    existing_locations = location_service.get_all_locations()
    if existing_locations:
        print("检测到已有数据，跳过初始化")
        return False
    
    print("\n1. 创建点位...")
    
    # 创建点位
    locations_data = [
        ("总部大楼", "北京市朝阳区建国路88号", 20, "总部办公楼主入口"),
        ("科技园A座", "北京市海淀区中关村大街1号", 15, "科技园区A座大堂"),
        ("地铁站出口", "北京市朝阳区国贸地铁站C口", 30, "国贸地铁站C出口"),
        ("购物中心", "北京市朝阳区大悦城商场北门", 25, "大悦城购物中心一层"),
        ("公园入口", "北京市海淀区颐和园公园东门", 20, "颐和园公园东门入口处")
    ]
    
    locations = []
    for name, address, capacity, desc in locations_data:
        loc = location_service.create_location(name, address, capacity, desc)
        locations.append(loc)
        print(f"  ✓ 创建点位: {name}")
    
    print("\n2. 创建雨伞...")
    
    # 创建雨伞
    umbrella_colors = ["蓝色", "黑色", "红色", "绿色", "黄色"]
    umbrella_sizes = ["标准", "大号", "小号"]
    
    umbrella_code = 1001
    umbrellas = []
    
    # 为每个点位分配雨伞
    for loc in locations:
        # 分配约70%容量的雨伞
        num_umbrellas = int(loc.capacity * 0.7)
        for i in range(num_umbrellas):
            color = umbrella_colors[umbrella_code % len(umbrella_colors)]
            size = umbrella_sizes[umbrella_code % len(umbrella_sizes)]
            code = f"UM{umbrella_code:04d}"
            
            umbrella = umbrella_service.create_umbrella(code, color, size)
            umbrellas.append(umbrella)
            
            # 分配到点位
            location_service.add_umbrella_to_location(loc.id, umbrella.id)
            umbrella_service.update_umbrella(umbrella.id, current_location_id=loc.id)
            
            umbrella_code += 1
            if umbrella_code % 10 == 0:
                print(f"  ✓ 已创建 {umbrella_code - 1001} 把雨伞...")
    
    print(f"  ✓ 共创建 {len(umbrellas)} 把雨伞")
    
    print("\n3. 创建用户...")
    
    # 创建用户
    users_data = [
        ("13800138001", "张三", 100.0),
        ("13800138002", "李四", 99.0),
        ("13800138003", "王五", 200.0),
        ("13800138004", "赵六", 0.0),
        ("13800138005", "钱七", 150.0),
        ("13800138006", "孙八", 99.0),
        ("13800138007", "周九", 300.0),
        ("13800138008", "吴十", 99.0),
        ("13800138009", "郑十一", 99.0),
        ("13800138010", "王十二", 500.0)
    ]
    
    users = []
    for phone, name, deposit in users_data:
        user = user_service.register_user(phone, name, deposit)
        users.append(user)
        print(f"  ✓ 创建用户: {name} ({phone})")
    
    # 为一些用户充值余额
    user_service.recharge_balance(users[0].id, 50.0)  # 张三充值50
    user_service.recharge_balance(users[2].id, 100.0)  # 王五充值100
    user_service.recharge_balance(users[6].id, 200.0)  # 周九充值200
    
    print("\n4. 创建测试借用记录...")
    
    # 创建一些测试借用记录
    from datetime import datetime, timedelta
    from models.rental import Rental, RentalStatus
    from models.umbrella import UmbrellaStatus
    
    # 模拟用户借用和归还
    try:
        # 用户1借用雨伞1
        if users[0].can_rent():
            rental1 = rental_service.scan_and_rent(
                users[0].id,
                umbrellas[0].umbrella_code,
                locations[0].id
            )
            print(f"  ✓ 张三借用了雨伞 {umbrellas[0].umbrella_code}")
            
            # 立即归还
            rental1 = rental_service.return_umbrella(
                rental1.id,
                locations[1].id
            )
            print(f"  ✓ 张三归还了雨伞到 {locations[1].name}")
        
        # 用户2借用雨伞2，模拟逾期
        if users[1].can_rent():
            rental2 = rental_service.scan_and_rent(
                users[1].id,
                umbrellas[1].umbrella_code,
                locations[1].id
            )
            print(f"  ✓ 李四借用了雨伞 {umbrellas[1].umbrella_code} (模拟逾期)")
    
    except Exception as e:
        print(f"  注意: 创建测试借用记录时出现部分错误: {e}")
    
    print("\n5. 初始化完成！")
    print("=" * 50)
    print(f"点位数量: {len(locations)} 个")
    print(f"雨伞数量: {len(umbrellas)} 把")
    print(f"用户数量: {len(users)} 人")
    print("=" * 50)
    print("\n测试账号：")
    print("  管理员密码: admin123")
    print("\n  普通用户：")
    for user in users[:5]:
        deposit_status = "✓ 押金充足" if user.deposit >= 99 else "✗ 押金不足"
        print(f"    {user.name}: {user.phone} (押金¥{user.deposit:.0f}) - {deposit_status}")
    
    print("\n运行 main.py 启动系统")
    
    return True


if __name__ == "__main__":
    init_test_data()