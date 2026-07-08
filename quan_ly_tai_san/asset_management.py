from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AssetManagement(models.Model):
    _name = 'asset.management'
    _description = 'Quản lý Tài sản Nhóm 11'
    _order = 'purchase_date desc, id desc'

    name = fields.Char(string='Tên Tài sản', required=True)
    asset_code = fields.Char(string='Mã Tài sản', copy=False, readonly=True, default='New')
    purchase_date = fields.Date(string='Ngày mua', default=fields.Date.context_today, required=True)
    original_value = fields.Float(string='Nguyên giá (VND)', required=True, default=0.0)
    depreciation_months = fields.Integer(string='Thời gian khấu hao (Tháng)', default=36, required=True)
    
    employee_id = fields.Many2one('hr.employee', string='Nhân viên quản lý/Sử dụng')
    department_id = fields.Many2one('hr.department', related='employee_id.department_id', string='Bộ phận sử dụng', store=True)
    
    monthly_depreciation = fields.Float(string='Khấu hao hàng tháng', compute='_compute_depreciation', store=True)
    depreciated_value = fields.Float(string='Giá trị đã khấu hao', default=0.0)
    remaining_value = fields.Float(string='Giá trị còn lại', compute='_compute_remaining_value', store=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('using', 'Đang sử dụng'),
        ('depreciated', 'Đã khấu hao hết'),
        ('liquidated', 'Đã thanh lý')
    ], string='Trạng thái', default='draft', required=True)

    @api.constrains('original_value', 'depreciation_months')
    def _check_values(self):
        for record in self:
            if record.original_value <= 0:
                raise ValidationError("Nguyên giá tài sản phải lớn hơn 0!")
            if record.depreciation_months <= 0:
                raise ValidationError("Thời gian khấu hao phải lớn hơn 0 tháng!")

    @api.model
    def create(self, vals):
        if vals.get('asset_code', 'New') == 'New':
            vals['asset_code'] = self.env['ir.sequence'].next_by_code('asset.management') or 'New'
        return super(AssetManagement, self).create(vals)

    @api.depends('original_value', 'depreciation_months')
    def _compute_depreciation(self):
        for record in self:
            record.monthly_depreciation = record.original_value / record.depreciation_months if record.depreciation_months > 0 else 0.0

    @api.depends('original_value', 'depreciated_value')
    def _compute_remaining_value(self):
        for record in self:
            record.remaining_value = record.original_value - record.depreciated_value
            # Tự động cập nhật trạng thái nếu đã khấu hao hết
            if record.remaining_value <= 0 and record.state == 'using':
                record.state = 'depreciated'

    def action_confirm(self):
        self.write({'state': 'using'})

    def action_compute_monthly_depreciation_cron(self):
        """Hàm tự động trích khấu hao (Cron Job)"""
        active_assets = self.search([('state', '=', 'using')])
        for asset in active_assets.sudo():
            if asset.remaining_value > 0:
                amount_to_depreciate = min(asset.monthly_depreciation, asset.remaining_value)
                asset.depreciated_value += amount_to_depreciate
                
                # Để chạy phần Kế toán, bạn cần cấu hình tài khoản (Account ID) trong Settings hoặc hard-code ID
                # Lưu ý: Nếu không có ID tài khoản chuẩn, bút toán sẽ bị lỗi, bạn nên bắt đầu với việc ghi Log trước.
                print(f"Đã khấu hao {amount_to_depreciate} cho tài sản {asset.name}")