# -*- coding: utf-8 -*-
"""
雨伞模型
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional


class UmbrellaStatus(str, Enum):
    """雨伞状态枚举"""
    AVAILABLE = 'available'  # 可用
    RENTED = 'rented'        # 已借出
    DAMAGED = 'damaged'      # 已损坏
    MAINTENANCE = 'maintenance'  # 维护中
    RETIRED = 'retired'      # 已退役


class Umbrella:
    """雨伞类"""
    
    def __init__(self, umbrella_code: str, color: str = "蓝色", size: str = "标准"):
        """
        初始化雨伞
        
        Args:
            umbrella_code: 雨伞编码（用于扫码识别）
            color: 雨伞颜色
            size: 雨伞尺寸
        """
        self.id = str(uuid.uuid4())
        self.umbrella_code = umbrella_code  # 扫码识别码
        self.color = color
        self.size = size
        self.status = UmbrellaStatus.AVAILABLE
        self.current_location_id: Optional[str] = None  # 当前点位ID
        self.rental_count = 0  # 借用次数
        self.total_rental_hours = 0.0  # 总借用时长（小时）
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.last_maintenance_at: Optional[str] = None
    
    def set_status(self, status: UmbrellaStatus):
        """
        设置雨伞状态
        
        Args:
            status: 新状态
        """
        self.status = status
        self.updated_at = datetime.now().isoformat()
    
    def record_rental(self, hours: float):
        """
        记录借用信息
        
        Args:
            hours: 借用时长（小时）
        """
        self.rental_count += 1
        self.total_rental_hours += hours
        self.updated_at = datetime.now().isoformat()
    
    def mark_as_maintenance(self):
        """标记为维护中"""
        self.status = UmbrellaStatus.MAINTENANCE
        self.last_maintenance_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def mark_as_available(self):
        """标记为可用"""
        self.status = UmbrellaStatus.AVAILABLE
        self.updated_at = datetime.now().isoformat()
    
    def mark_as_damaged(self):
        """标记为损坏"""
        self.status = UmbrellaStatus.DAMAGED
        self.updated_at = datetime.now().isoformat()
    
    def mark_as_retired(self):
        """标记为退役"""
        self.status = UmbrellaStatus.RETIRED
        self.updated_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'umbrella_code': self.umbrella_code,
            'color': self.color,
            'size': self.size,
            'status': self.status,
            'current_location_id': self.current_location_id,
            'rental_count': self.rental_count,
            'total_rental_hours': self.total_rental_hours,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'last_maintenance_at': self.last_maintenance_at
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Umbrella':
        """
        从字典创建雨伞对象
        
        Args:
            data: 字典数据
            
        Returns:
            雨伞对象
        """
        umbrella = cls(
            umbrella_code=data['umbrella_code'],
            color=data.get('color', '蓝色'),
            size=data.get('size', '标准')
        )
        umbrella.id = data['id']
        umbrella.status = UmbrellaStatus(data['status']) if isinstance(data['status'], str) else data['status']
        umbrella.current_location_id = data.get('current_location_id')
        umbrella.rental_count = data.get('rental_count', 0)
        umbrella.total_rental_hours = data.get('total_rental_hours', 0.0)
        umbrella.created_at = data['created_at']
        umbrella.updated_at = data['updated_at']
        umbrella.last_maintenance_at = data.get('last_maintenance_at')
        return umbrella