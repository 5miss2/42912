# -*- coding: utf-8 -*-
"""
雨伞管理服务
"""

from typing import Dict, List, Optional
from models.umbrella import Umbrella, UmbrellaStatus
from storage.json_storage import JSONStorage


class UmbrellaService:
    """雨伞管理服务类"""
    
    def __init__(self, storage: JSONStorage):
        """
        初始化雨伞服务
        
        Args:
            storage: 数据存储实例
        """
        self.storage = storage
        self._umbrellas: Dict[str, Umbrella] = {}
        self._code_to_id: Dict[str, str] = {}  # 雨伞编码到ID的映射
        self._load_umbrellas()
    
    def _load_umbrellas(self):
        """加载雨伞数据"""
        data = self.storage.load('umbrellas')
        if data:
            self._umbrellas = {
                umb['id']: Umbrella.from_dict(umb) 
                for umb in data
            }
            # 建立编码映射
            self._code_to_id = {
                umb.umbrella_code: umb.id 
                for umb in self._umbrellas.values()
            }
    
    def _save_umbrellas(self):
        """保存雨伞数据"""
        data = [umb.to_dict() for umb in self._umbrellas.values()]
        self.storage.save('umbrellas', data)
    
    def create_umbrella(self, umbrella_code: str, color: str = "蓝色", 
                         size: str = "标准") -> Umbrella:
        """
        创建新雨伞
        
        Args:
            umbrella_code: 雨伞编码
            color: 雨伞颜色
            size: 雨伞尺寸
            
        Returns:
            创建的雨伞对象
        """
        # 检查编码是否已存在
        if umbrella_code in self._code_to_id:
            raise ValueError(f"雨伞编码 '{umbrella_code}' 已存在")
        
        umbrella = Umbrella(umbrella_code, color, size)
        self._umbrellas[umbrella.id] = umbrella
        self._code_to_id[umbrella_code] = umbrella.id
        self._save_umbrellas()
        return umbrella
    
    def get_umbrella(self, umbrella_id: str) -> Optional[Umbrella]:
        """
        根据ID获取雨伞
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            雨伞对象，不存在则返回None
        """
        return self._umbrellas.get(umbrella_id)
    
    def get_umbrella_by_code(self, umbrella_code: str) -> Optional[Umbrella]:
        """
        根据编码获取雨伞（扫码借用使用）
        
        Args:
            umbrella_code: 雨伞编码
            
        Returns:
            雨伞对象，不存在则返回None
        """
        umbrella_id = self._code_to_id.get(umbrella_code)
        if umbrella_id:
            return self._umbrellas.get(umbrella_id)
        return None
    
    def get_all_umbrellas(self) -> List[Umbrella]:
        """
        获取所有雨伞
        
        Returns:
            雨伞列表
        """
        return list(self._umbrellas.values())
    
    def get_umbrellas_by_status(self, status: UmbrellaStatus) -> List[Umbrella]:
        """
        根据状态获取雨伞
        
        Args:
            status: 雨伞状态
            
        Returns:
            符合条件的雨伞列表
        """
        return [
            umb for umb in self._umbrellas.values() 
            if umb.status == status
        ]
    
    def get_umbrellas_by_location(self, location_id: str) -> List[Umbrella]:
        """
        获取指定点位的雨伞
        
        Args:
            location_id: 点位ID
            
        Returns:
            该点位的雨伞列表
        """
        return [
            umb for umb in self._umbrellas.values() 
            if umb.current_location_id == location_id
        ]
    
    def update_umbrella(self, umbrella_id: str, **kwargs) -> Optional[Umbrella]:
        """
        更新雨伞信息
        
        Args:
            umbrella_id: 雨伞ID
            **kwargs: 要更新的字段
            
        Returns:
            更新后的雨伞对象，不存在则返回None
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return None
        
        # 检查编码冲突
        if 'umbrella_code' in kwargs:
            new_code = kwargs['umbrella_code']
            if new_code in self._code_to_id and self._code_to_id[new_code] != umbrella_id:
                raise ValueError(f"雨伞编码 '{new_code}' 已存在")
            
            # 更新编码映射
            del self._code_to_id[umbrella.umbrella_code]
            self._code_to_id[new_code] = umbrella_id
        
        # 更新字段
        allowed_fields = ['umbrella_code', 'color', 'size', 'current_location_id']
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(umbrella, key, value)
        
        umbrella.updated_at = __import__('datetime').datetime.now().isoformat()
        self._save_umbrellas()
        return umbrella
    
    def set_umbrella_status(self, umbrella_id: str, status: UmbrellaStatus) -> bool:
        """
        设置雨伞状态
        
        Args:
            umbrella_id: 雨伞ID
            status: 新状态
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        umbrella.set_status(status)
        self._save_umbrellas()
        return True
    
    def record_rental(self, umbrella_id: str, hours: float) -> bool:
        """
        记录雨伞借用信息
        
        Args:
            umbrella_id: 雨伞ID
            hours: 借用时长（小时）
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        umbrella.record_rental(hours)
        self._save_umbrellas()
        return True
    
    def mark_as_maintenance(self, umbrella_id: str) -> bool:
        """
        标记雨伞为维护中
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        umbrella.mark_as_maintenance()
        self._save_umbrellas()
        return True
    
    def mark_as_damaged(self, umbrella_id: str) -> bool:
        """
        标记雨伞为损坏
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        umbrella.mark_as_damaged()
        self._save_umbrellas()
        return True
    
    def mark_as_retired(self, umbrella_id: str) -> bool:
        """
        标记雨伞为退役
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        umbrella.mark_as_retired()
        self._save_umbrellas()
        return True
    
    def delete_umbrella(self, umbrella_id: str) -> bool:
        """
        删除雨伞
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            是否成功
        """
        umbrella = self._umbrellas.get(umbrella_id)
        if not umbrella:
            return False
        
        # 检查雨伞状态（已借出的不能删除）
        if umbrella.status == UmbrellaStatus.RENTED:
            raise ValueError("雨伞已借出，无法删除")
        
        # 删除编码映射
        if umbrella.umbrella_code in self._code_to_id:
            del self._code_to_id[umbrella.umbrella_code]
        
        del self._umbrellas[umbrella_id]
        self._save_umbrellas()
        return True
    
    def get_available_count(self) -> int:
        """
        获取可用雨伞总数
        
        Returns:
            可用雨伞数量
        """
        return len([
            umb for umb in self._umbrellas.values() 
            if umb.status == UmbrellaStatus.AVAILABLE
        ])
    
    def get_rented_count(self) -> int:
        """
        获取已借出雨伞数量
        
        Returns:
            已借出雨伞数量
        """
        return len([
            umb for umb in self._umbrellas.values() 
            if umb.status == UmbrellaStatus.RENTED
        ])