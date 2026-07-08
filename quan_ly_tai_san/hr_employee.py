from odoo import models, fields

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # Trường liên kết chuẩn đến bảng của Nhóm 11
    assigned_asset_ids = fields.One2many(
        'asset.management', 
        'employee_id', 
        string='Tài sản được bàn giao sử dụng'
    )
    asset_count = fields.Integer(string='Số lượng tài sản', compute='_compute_asset_count')

    def _compute_asset_count(self):
        for record in self:
            record.asset_count = len(record.assigned_asset_ids)