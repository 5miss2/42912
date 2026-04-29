# -*- coding: utf-8 -*-
"""
报损记录模型
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional


class DamageStatus(str, Enum):
    """报损状态枚举"""
    PENDING = 'pending'      # 待处理
    PROCESSING = 'processing'  # 处理中
    RESOLVED = 'resolved'    # 已解决
    REJECTED = 'rejected'    # 已驳回


class DamageSeverity(str, Enum):
    """损坏程度枚举"""
    MINOR = 'minor'      # 轻微
    MODERATE = 'moderate'  # 中等
    SEVERE = 'severe'    # 严重
    TOTAL = 'total'      # 完全损坏


class DamageReport:
    """报损记录类"""
    
    def __init__(self, umbrella_id: str, reporter_id: str, description: str, 
                 severity: DamageSeverity = DamageSeverity.MODERATE):
        """
        初始化报损记录
        
        Args:
            umbrella_id: 雨伞ID
            reporter_id: 报告人ID
            description: 损坏描述
            severity: 损坏程度
        """
        self.id = str(uuid.uuid4())
        self.umbrella_id = umbrella_id
        self.reporter_id = reporter_id
        self.description = description
        self.severity = severity
        self.status = DamageStatus.PENDING
        
        self.report_time = datetime.now().isoformat()
        self.process_time: Optional[str] = None
        self.processed_by: Optional[str] = None
        self.process_notes: Optional[str] = None
        
        # 赔偿相关
        self.compensation_amount: Optional[float] = None
        self.is_compensated = False
        
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def start_processing(self, processor_id: str, notes: str = ""):
        """
        开始处理报损
        
        Args:
            processor_id: 处理人ID
            notes: 处理备注
        """
        self.status = DamageStatus.PROCESSING
        self.processed_by = processor_id
        self.process_notes = notes
        self.updated_at = datetime.now().isoformat()
    
    def resolve(self, processor_id: str, notes: str, compensation_amount: Optional[float] = None):
        """
        解决报损
        
        Args:
            processor_id: 处理人ID
            notes: 解决备注
            compensation_amount: 赔偿金额（如有）
        """
        self.status = DamageStatus.RESOLVED
        self.processed_by = processor_id
        self.process_notes = notes
        self.process_time = datetime.now().isoformat()
        
        if compensation_amount is not None:
            self.compensation_amount = compensation_amount
        
        self.updated_at = datetime.now().isoformat()
    
    def reject(self, processor_id: str, notes: str):
        """
        驳回报损
        
        Args:
            processor_id: 处理人ID
            notes: 驳回原因
        """
        self.status = DamageStatus.REJECTED
        self.processed_by = processor_id
        self.process_notes = notes
        self.process_time = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def mark_as_compensated(self):
        """标记为已赔偿"""
        self.is_compensated = True
        self.updated_at = datetime.now().isoformat()
    
    def to_dict(self) -> dict:
        """
        转换为字典
        
        Returns:
            字典表示
        """
        return {
            'id': self.id,
            'umbrella_id': self.umbrella_id,
            'reporter_id': self.reporter_id,
            'description': self.description,
            'severity': self.severity,
            'status': self.status,
            'report_time': self.report_time,
            'process_time': self.process_time,
            'processed_by': self.processed_by,
            'process_notes': self.process_notes,
            'compensation_amount': self.compensation_amount,
            'is_compensated': self.is_compensated,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'DamageReport':
        """
        从字典创建报损记录对象
        
        Args:
            data: 字典数据
            
        Returns:
            报损记录对象
        """
        # 创建临时对象用于初始化
        report = cls.__new__(cls)
        
        report.id = data['id']
        report.umbrella_id = data['umbrella_id']
        report.reporter_id = data['reporter_id']
        report.description = data['description']
        report.severity = DamageSeverity(data['severity']) if isinstance(data['severity'], str) else data['severity']
        report.status = DamageStatus(data['status']) if isinstance(data['status'], str) else data['status']
        
        report.report_time = data['report_time']
        report.process_time = data.get('process_time')
        report.processed_by = data.get('processed_by')
        report.process_notes = data.get('process_notes')
        
        report.compensation_amount = data.get('compensation_amount')
        report.is_compensated = data.get('is_compensated', False)
        
        report.created_at = data['created_at']
        report.updated_at = data['updated_at']
        
        return report