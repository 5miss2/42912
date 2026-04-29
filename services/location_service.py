# -*- coding: utf-8 -*-
"""
点位管理服务
"""

from typing import Dict, List, Optional
from models.location import Location
from storage.json_storage import JSONStorage


class LocationService:
    """点位管理服务类"""
    
    def __init__(self, storage: JSONStorage):
        """
        初始化点位服务
        
        Args:
            storage: 数据存储实例
        """
        self.storage = storage
        self._locations: Dict[str, Location] = {}
        self._load_locations()
    
    def _load_locations(self):
        """加载点位数据"""
        data = self.storage.load('locations')
        if data:
            self._locations = {
                loc['id']: Location.from_dict(loc) 
                for loc in data
            }
    
    def _save_locations(self):
        """保存点位数据"""
        data = [loc.to_dict() for loc in self._locations.values()]
        self.storage.save('locations', data)
    
    def create_location(self, name: str, address: str, capacity: int, 
                        description: str = "") -> Location:
        """
        创建新点位
        
        Args:
            name: 点位名称
            address: 点位地址
            capacity: 点位容量
            description: 点位描述
            
        Returns:
            创建的点位对象
        """
        # 检查点位名称是否已存在
        for loc in self._locations.values():
            if loc.name == name:
                raise ValueError(f"点位名称 '{name}' 已存在")
        
        location = Location(name, address, capacity, description)
        self._locations[location.id] = location
        self._save_locations()
        return location
    
    def get_location(self, location_id: str) -> Optional[Location]:
        """
        根据ID获取点位
        
        Args:
            location_id: 点位ID
            
        Returns:
            点位对象，不存在则返回None
        """
        return self._locations.get(location_id)
    
    def get_all_locations(self) -> List[Location]:
        """
        获取所有点位
        
        Returns:
            点位列表
        """
        return list(self._locations.values())
    
    def get_active_locations(self) -> List[Location]:
        """
        获取所有启用的点位
        
        Returns:
            启用的点位列表
        """
        return [loc for loc in self._locations.values() if loc.is_active]
    
    def update_location(self, location_id: str, **kwargs) -> Optional[Location]:
        """
        更新点位信息
        
        Args:
            location_id: 点位ID
            **kwargs: 要更新的字段
            
        Returns:
            更新后的点位对象，不存在则返回None
        """
        location = self._locations.get(location_id)
        if not location:
            return None
        
        # 检查名称冲突
        if 'name' in kwargs:
            for loc in self._locations.values():
                if loc.id != location_id and loc.name == kwargs['name']:
                    raise ValueError(f"点位名称 '{kwargs['name']}' 已存在")
        
        # 更新字段
        allowed_fields = ['name', 'address', 'capacity', 'description', 'is_active']
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(location, key, value)
        
        location.updated_at = __import__('datetime').datetime.now().isoformat()
        self._save_locations()
        return location
    
    def deactivate_location(self, location_id: str) -> bool:
        """
        停用点位
        
        Args:
            location_id: 点位ID
            
        Returns:
            是否成功
        """
        location = self._locations.get(location_id)
        if not location:
            return False
        
        # 检查是否还有雨伞
        if location.get_available_count() > 0:
            raise ValueError("点位内还有雨伞，无法停用")
        
        location.is_active = False
        location.updated_at = __import__('datetime').datetime.now().isoformat()
        self._save_locations()
        return True
    
    def activate_location(self, location_id: str) -> bool:
        """
        启用点位
        
        Args:
            location_id: 点位ID
            
        Returns:
            是否成功
        """
        location = self._locations.get(location_id)
        if not location:
            return False
        
        location.is_active = True
        location.updated_at = __import__('datetime').datetime.now().isoformat()
        self._save_locations()
        return True
    
    def delete_location(self, location_id: str) -> bool:
        """
        删除点位
        
        Args:
            location_id: 点位ID
            
        Returns:
            是否成功
        """
        location = self._locations.get(location_id)
        if not location:
            return False
        
        # 检查是否还有雨伞
        if location.get_available_count() > 0:
            raise ValueError("点位内还有雨伞，无法删除")
        
        del self._locations[location_id]
        self._save_locations()
        return True
    
    def add_umbrella_to_location(self, location_id: str, umbrella_id: str) -> bool:
        """
        向点位添加雨伞
        
        Args:
            location_id: 点位ID
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        location = self._locations.get(location_id)
        if not location:
            return False
        
        if not location.is_active:
            raise ValueError("点位已停用")
        
        success = location.add_umbrella(umbrella_id)
        if success:
            self._save_locations()
        return success
    
    def remove_umbrella_from_location(self, location_id: str, umbrella_id: str) -> bool:
        """
        从点位移除雨伞
        
        Args:
            location_id: 点位ID
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        location = self._locations.get(location_id)
        if not location:
            return False
        
        success = location.remove_umbrella(umbrella_id)
        if success:
            self._save_locations()
        return success
    
    def get_locations_with_available_umbrellas(self) -> List[Location]:
        """
        获取有可用雨伞的点位
        
        Returns:
            有可用雨伞的点位列表
        """
        return [
            loc for loc in self._locations.values() 
            if loc.is_active and loc.get_available_count() > 0
        ]
    
    def get_locations_with_empty_slots(self) -> List[Location]:
        """
        获取有空位的点位
        
        Returns:
            有空位的点位列表
        """
        return [
            loc for loc in self._locations.values() 
            if loc.is_active and loc.get_empty_slots() > 0
        ]