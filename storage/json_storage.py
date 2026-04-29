# -*- coding: utf-8 -*-
"""
JSON文件存储类
"""

import json
import os
from typing import Any, Dict, List, Optional
from pathlib import Path


class JSONStorage:
    """JSON文件存储类"""
    
    def __init__(self, data_dir: str = None):
        """
        初始化存储
        
        Args:
            data_dir: 数据存储目录路径
        """
        if data_dir is None:
            # 默认使用项目根目录下的data文件夹
            base_dir = Path(__file__).resolve().parent.parent
            self.data_dir = base_dir / 'data'
        else:
            self.data_dir = Path(data_dir)
        
        # 确保数据目录存在
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 定义各个数据文件的路径
        self.files = {
            'locations': self.data_dir / 'locations.json',
            'umbrellas': self.data_dir / 'umbrellas.json',
            'users': self.data_dir / 'users.json',
            'rentals': self.data_dir / 'rentals.json',
            'damage_reports': self.data_dir / 'damage_reports.json',
            'deposit_transactions': self.data_dir / 'deposit_transactions.json',
            'overdue_records': self.data_dir / 'overdue_records.json',
            'settings': self.data_dir / 'settings.json'
        }
        
        # 初始化所有文件
        self._init_files()
    
    def _init_files(self):
        """初始化数据文件"""
        for name, file_path in self.files.items():
            if not file_path.exists():
                # 创建空文件
                with open(file_path, 'w', encoding='utf-8') as f:
                    if name == 'settings':
                        json.dump({}, f, ensure_ascii=False, indent=2)
                    else:
                        json.dump([], f, ensure_ascii=False, indent=2)
    
    def save(self, name: str, data: Any) -> bool:
        """
        保存数据
        
        Args:
            name: 数据名称（对应文件名）
            data: 要保存的数据
            
        Returns:
            是否保存成功
        """
        if name not in self.files:
            raise ValueError(f"未知的数据类型: {name}")
        
        file_path = self.files[name]
        
        try:
            # 先写入临时文件，防止写入过程中出错
            temp_path = file_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            # 替换原文件
            if file_path.exists():
                # 备份原文件
                backup_path = file_path.with_suffix('.bak')
                file_path.replace(backup_path)
            
            temp_path.replace(file_path)
            
            # 删除备份文件
            backup_path = file_path.with_suffix('.bak')
            if backup_path.exists():
                backup_path.unlink()
            
            return True
        except Exception as e:
            # 恢复原文件
            backup_path = file_path.with_suffix('.bak')
            if backup_path.exists():
                backup_path.replace(file_path)
            
            # 清理临时文件
            temp_path = file_path.with_suffix('.tmp')
            if temp_path.exists():
                temp_path.unlink()
            
            print(f"保存数据失败: {e}")
            return False
    
    def load(self, name: str) -> Any:
        """
        加载数据
        
        Args:
            name: 数据名称（对应文件名）
            
        Returns:
            加载的数据，如果文件不存在返回空列表或空字典
        """
        if name not in self.files:
            raise ValueError(f"未知的数据类型: {name}")
        
        file_path = self.files[name]
        
        if not file_path.exists():
            # 返回默认值
            if name == 'settings':
                return {}
            else:
                return []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data
        except json.JSONDecodeError as e:
            print(f"JSON解析错误 ({file_path}): {e}")
            # 尝试从备份文件恢复
            backup_path = file_path.with_suffix('.bak')
            if backup_path.exists():
                try:
                    with open(backup_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    print(f"已从备份文件恢复数据")
                    return data
                except Exception:
                    pass
            
            # 返回默认值
            if name == 'settings':
                return {}
            else:
                return []
        except Exception as e:
            print(f"加载数据失败 ({file_path}): {e}")
            if name == 'settings':
                return {}
            else:
                return []
    
    def save_settings(self, settings: Dict) -> bool:
        """
        保存系统设置
        
        Args:
            settings: 设置字典
            
        Returns:
            是否保存成功
        """
        return self.save('settings', settings)
    
    def load_settings(self) -> Dict:
        """
        加载系统设置
        
        Returns:
            设置字典
        """
        return self.load('settings')
    
    def get_data_dir(self) -> str:
        """
        获取数据目录路径
        
        Returns:
            数据目录路径字符串
        """
        return str(self.data_dir)
    
    def export_all(self, export_dir: str) -> bool:
        """
        导出所有数据到指定目录
        
        Args:
            export_dir: 导出目录路径
            
        Returns:
            是否导出成功
        """
        try:
            export_path = Path(export_dir)
            export_path.mkdir(parents=True, exist_ok=True)
            
            for name, file_path in self.files.items():
                if file_path.exists():
                    import shutil
                    shutil.copy2(file_path, export_path / file_path.name)
            
            return True
        except Exception as e:
            print(f"导出数据失败: {e}")
            return False
    
    def import_all(self, import_dir: str, overwrite: bool = False) -> bool:
        """
        从指定目录导入所有数据
        
        Args:
            import_dir: 导入目录路径
            overwrite: 是否覆盖现有数据
            
        Returns:
            是否导入成功
        """
        try:
            import_path = Path(import_dir)
            
            if not import_path.exists():
                raise ValueError(f"导入目录不存在: {import_dir}")
            
            for name, file_path in self.files.items():
                source_file = import_path / file_path.name
                
                if source_file.exists():
                    if not file_path.exists() or overwrite:
                        import shutil
                        shutil.copy2(source_file, file_path)
            
            return True
        except Exception as e:
            print(f"导入数据失败: {e}")
            return False
    
    def backup_all(self) -> str:
        """
        备份所有数据到时间戳命名的备份目录
        
        Returns:
            备份目录路径
        """
        from datetime import datetime
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = self.data_dir / 'backups' / timestamp
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        self.export_all(str(backup_dir))
        
        return str(backup_dir)