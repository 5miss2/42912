# -*- coding: utf-8 -*-
"""
点位模型
"""

import uuid
from datetime import datetime
from typing import List, Optional


class Location:
    """点位类"""
    
    def __init__(self, name: str, address: str, capacity: int, description: str = ""):
        """
        初始化点位
        
        Args:
            name: 点位名称
            address: 点位地址
            capacity: 点位容量
            description: 点位描述
        """
        self.id = str(uuid.uuid4())
        self.name = name
        self.address = address
        self.capacity = capacity
        self.description = description
        self.umbrellas: List[str] = []  # 存储雨伞ID列表
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
        self.is_active = True
    
    def add_umbrella(self, umbrella_id: str) -> bool:
        """
        添加雨伞到位点
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否添加成功
        """
        if len(self.umbrellas) >= self.capacity:
            return False
        if umbrella_id in self.umbrellas:
            return False
        self.umbrellas.append(umbrella_id)
        self.updated_at = datetime.now().isoformat()
        return True
    
    def remove_umbrella(self, umbrella_id: str) -> bool:
        """
        从点位移除雨伞
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否移除成功
        """
        if umbrella_id in self.umbrellas:
            self.umbrellas.remove(umbrella_id)
            self.updated_at = datetime.now().isoformat()
            return True
        return False
    
    def get_available_count(self) -> int:
        """
        获取可用雨伞数量
        
        Returns:
            可用雨伞数量
        """
        return len(self.umbrellas)
    
    def get_empty_slots(self) -> int:
        """
        获取空位数
        
        Returns:
            空位数
        """
        return self.capacity - len(self.umbrellas)
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'name': self.name,
            'address': self.address,
            'capacity': self.capacity,
            'description': self.description,
            'umbrellas': self.umbrellas,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'is_active': self.is_active
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Location':
        """
        从字典创建点位对象
        
        Args:
            data: 字典数据
            
        Returns:
            点位对象
        """
        location = cls(
            name=data['name'],
            address=data['address'],
            capacity=data['capacity'],
            description=data.get('description', '')
        )
        location.id = data['id']
        location.umbrellas = data.get('umbrellas', [])
        location.created_at = data['created_at']
        location.updated_at = data['updated_at']
        location.is_active = data.get('is_active', True)
        return location