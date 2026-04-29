# -*- coding: utf-8 -*-
"""
报损处理服务
"""

from typing import Dict, List, Optional

from models.damage_report import DamageReport, DamageStatus, DamageSeverity
from models.umbrella import UmbrellaStatus
from storage.json_storage import JSONStorage


class DamageService:
    """报损处理服务类"""
    
    # 赔偿金额配置
    COMPENSATION_AMOUNTS = {
        DamageSeverity.MINOR: 10.0,      # 轻微损坏：10元
        DamageSeverity.MODERATE: 30.0,   # 中等损坏：30元
        DamageSeverity.SEVERE: 60.0,     # 严重损坏：60元
        DamageSeverity.TOTAL: 99.0       # 完全损坏：99元（全额赔偿）
    }
    
    def __init__(self, storage: JSONStorage, umbrella_service, 
                 user_service, deposit_service):
        """
        初始化报损服务
        
        Args:
            storage: 数据存储实例
            umbrella_service: 雨伞服务实例
            user_service: 用户服务实例
            deposit_service: 押金服务实例
        """
        self.storage = storage
        self.umbrella_service = umbrella_service
        self.user_service = user_service
        self.deposit_service = deposit_service
        self._reports: Dict[str, DamageReport] = {}
        self._load_reports()
    
    def _load_reports(self):
        """加载报损记录数据"""
        data = self.storage.load('damage_reports')
        if data:
            self._reports = {
                report['id']: DamageReport.from_dict(report) 
                for report in data
            }
    
    def _save_reports(self):
        """保存报损记录数据"""
        data = [report.to_dict() for report in self._reports.values()]
        self.storage.save('damage_reports', data)
    
    def report_damage(self, umbrella_id: str, reporter_id: str, 
                      description: str, severity: DamageSeverity = DamageSeverity.MODERATE) -> DamageReport:
        """
        上报雨伞损坏
        
        Args:
            umbrella_id: 雨伞ID
            reporter_id: 报告人ID
            description: 损坏描述
            severity: 损坏程度
            
        Returns:
            创建的报损记录对象
        """
        # 验证雨伞
        umbrella = self.umbrella_service.get_umbrella(umbrella_id)
        if not umbrella:
            raise ValueError("雨伞不存在")
        
        # 雨伞已损坏或退役，不再接受报损
        if umbrella.status in [UmbrellaStatus.DAMAGED, UmbrellaStatus.RETIRED]:
            raise ValueError("雨伞已标记为损坏或退役")
        
        # 创建报损记录
        report = DamageReport(
            umbrella_id=umbrella_id,
            reporter_id=reporter_id,
            description=description,
            severity=severity
        )
        self._reports[report.id] = report
        
        # 标记雨伞为损坏
        self.umbrella_service.mark_as_damaged(umbrella_id)
        
        # 保存数据
        self._save_reports()
        
        return report
    
    def get_report(self, report_id: str) -> Optional[DamageReport]:
        """
        根据ID获取报损记录
        
        Args:
            report_id: 报损记录ID
            
        Returns:
            报损记录对象，不存在则返回None
        """
        return self._reports.get(report_id)
    
    def get_all_reports(self) -> List[DamageReport]:
        """
        获取所有报损记录
        
        Returns:
            报损记录列表
        """
        return list(self._reports.values())
    
    def get_reports_by_status(self, status: DamageStatus) -> List[DamageReport]:
        """
        根据状态获取报损记录
        
        Args:
            status: 报损状态
            
        Returns:
            符合条件的报损记录列表
        """
        return [
            report for report in self._reports.values() 
            if report.status == status
        ]
    
    def get_umbrella_reports(self, umbrella_id: str) -> List[DamageReport]:
        """
        获取雨伞的所有报损记录
        
        Args:
            umbrella_id: 雨伞ID
            
        Returns:
            报损记录列表
        """
        return [
            report for report in self._reports.values() 
            if report.umbrella_id == umbrella_id
        ]
    
    def get_user_reports(self, user_id: str) -> List[DamageReport]:
        """
        获取用户的所有报损记录
        
        Args:
            user_id: 用户ID
            
        Returns:
            报损记录列表
        """
        return [
            report for report in self._reports.values() 
            if report.reporter_id == user_id
        ]
    
    def start_processing(self, report_id: str, processor_id: str, 
                         notes: str = "") -> DamageReport:
        """
        开始处理报损
        
        Args:
            report_id: 报损记录ID
            processor_id: 处理人ID
            notes: 处理备注
            
        Returns:
            更新后的报损记录对象
        """
        report = self._reports.get(report_id)
        if not report:
            raise ValueError("报损记录不存在")
        
        if report.status != DamageStatus.PENDING:
            raise ValueError("该报损记录已在处理中或已完成")
        
        report.start_processing(processor_id, notes)
        self._save_reports()
        
        return report
    
    def resolve_report(self, report_id: str, processor_id: str, notes: str,
                       compensation_amount: Optional[float] = None,
                       charge_to_user: Optional[str] = None) -> DamageReport:
        """
        解决报损
        
        Args:
            report_id: 报损记录ID
            processor_id: 处理人ID
            notes: 解决备注
            compensation_amount: 赔偿金额（如不指定则按损坏程度计算）
            charge_to_user: 向谁收取赔偿（用户ID）
            
        Returns:
            更新后的报损记录对象
        """
        report = self._reports.get(report_id)
        if not report:
            raise ValueError("报损记录不存在")
        
        if report.status in [DamageStatus.RESOLVED, DamageStatus.REJECTED]:
            raise ValueError("该报损记录已完成处理")
        
        # 计算赔偿金额
        if compensation_amount is None:
            compensation_amount = self.COMPENSATION_AMOUNTS.get(report.severity, 0.0)
        
        # 解决报损
        report.resolve(processor_id, notes, compensation_amount)
        
        # 如果需要向用户收取赔偿
        if charge_to_user and compensation_amount > 0:
            user = self.user_service.get_user(charge_to_user)
            if user:
                # 检查用户账户是否有足够资金
                total_available = user.balance + user.deposit
                if total_available >= compensation_amount:
                    # 扣除费用
                    self.user_service.deduct_balance(charge_to_user, compensation_amount)
                    # 记录押金交易
                    self.deposit_service.deduct_from_deposit(
                        charge_to_user, 
                        compensation_amount, 
                        f"雨伞损坏赔偿 - 报损记录ID: {report_id}"
                    )
                    report.mark_as_compensated()
        
        # 保存数据
        self._save_reports()
        
        return report
    
    def reject_report(self, report_id: str, processor_id: str, 
                      notes: str) -> DamageReport:
        """
        驳回报损
        
        Args:
            report_id: 报损记录ID
            processor_id: 处理人ID
            notes: 驳回原因
            
        Returns:
            更新后的报损记录对象
        """
        report = self._reports.get(report_id)
        if not report:
            raise ValueError("报损记录不存在")
        
        if report.status in [DamageStatus.RESOLVED, DamageStatus.REJECTED]:
            raise ValueError("该报损记录已完成处理")
        
        report.reject(processor_id, notes)
        
        # 恢复雨伞状态（如果之前被标记为损坏）
        umbrella = self.umbrella_service.get_umbrella(report.umbrella_id)
        if umbrella and umbrella.status == UmbrellaStatus.DAMAGED:
            # 检查雨伞是否在点位
            if umbrella.current_location_id:
                self.umbrella_service.set_umbrella_status(
                    report.umbrella_id, 
                    UmbrellaStatus.AVAILABLE
                )
        
        self._save_reports()
        
        return report
    
    def get_damage_statistics(self) -> dict:
        """
        获取报损统计信息
        
        Returns:
            统计信息字典
        """
        all_reports = self.get_all_reports()
        
        pending_count = len(self.get_reports_by_status(DamageStatus.PENDING))
        processing_count = len(self.get_reports_by_status(DamageStatus.PROCESSING))
        resolved_count = len(self.get_reports_by_status(DamageStatus.RESOLVED))
        rejected_count = len(self.get_reports_by_status(DamageStatus.REJECTED))
        
        total_compensation = sum(
            report.compensation_amount 
            for report in all_reports 
            if report.compensation_amount is not None
        )
        
        collected_compensation = sum(
            report.compensation_amount 
            for report in all_reports 
            if report.compensation_amount is not None and report.is_compensated
        )
        
        severity_counts = {}
        for severity in DamageSeverity:
            severity_counts[severity.value] = len([
                r for r in all_reports if r.severity == severity
            ])
        
        return {
            'total_reports': len(all_reports),
            'pending': pending_count,
            'processing': processing_count,
            'resolved': resolved_count,
            'rejected': rejected_count,
            'total_compensation': total_compensation,
            'collected_compensation': collected_compensation,
            'uncollected_compensation': total_compensation - collected_compensation,
            'severity_distribution': severity_counts,
            'compensation_rates': {
                k.value: v for k, v in self.COMPENSATION_AMOUNTS.items()
            }
        }