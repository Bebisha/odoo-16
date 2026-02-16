from odoo import fields, models, api, _


class MaterialRequest(models.Model):
    _name = "material.request"
    _description = "Employees Material Request"

    name = fields.Char(string='Title', required=True)
    employees_id = fields.Many2one('res.users', string='Employees')
    date = fields.Date(string='Date')
    order_line_ids = fields.One2many('order.line', 'order_line_id', string='Order Line')
    material_reference = fields.Char(string="Material Reference", copy=False, index=True, readonly=False,
                                     default=lambda self: _('New'))
    state = fields.Selection([('draft', 'Draft'), ('waiting_approval', 'Waiting Approval'), ('approved', 'Approved'),
                              ('create_purchase_order', 'Purchase Order'), ('internal_transfer', 'Internal Transfer'),
                              ('rejected', 'Rejected')], string='State',
                             default='draft')
    request_type = fields.Selection([('purchase_order', 'Purchase Order'), ('internal_transfer', ' Internal Transfer')],
                                    string='Request Type')
    vendor = fields.Many2one('res.partner', string='Vendor', readonly=True)

    internal_picking_id = fields.Many2one('stock.picking.type',
                                          string="Internal Picking")



    @api.model
    def create(self, vals):
        if vals.get('material_reference', _('New')) == _('New'):
            vals['material_reference'] = self.env['ir.sequence'].next_by_code(
                'material_request_code') or _('New')
        res = super(MaterialRequest, self).create(vals)
        return res

    def action_confirm(self):
        for rec in self:
            rec.state = "waiting_approval"

    def action_waiting_approval(self):
        for rec in self:
            rec.state = "approved"

    def action_waiting_rejected(self):
        for rec in self:
            rec.state = "rejected"

    def action_confirm_approval_stage(self):
        # return self.env['ir.actions.act_window']._for_xml_id("material_request.purchase_order_wizard")
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.order.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_material_request_id': self.id}
        }

    def action_create_internal_transfer(self):

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'internal.transfer.wizard',
            'view_mode': 'form',
            'target': 'new',

            'context': {'default_internal_transfer_id': self.id}
        }


class OrderLine(models.Model):
    _name = "order.line"

    description = fields.Char(string='Description')
    quantity = fields.Integer(string='Quantity')
    unit_price = fields.Float(string='Unit Price')
    total_amount = fields.Float(string='Total', compute='_compute_subtotal')
    product_id = fields.Many2one("product.product", string="Product")
    # product_id = fields.Many2one('product.product',string="Product")
    order_line_id = fields.Many2one('material.request', string='Order Line')

    @api.depends('quantity', 'unit_price')
    def _compute_subtotal(self):
        for line in self:
            line.total_amount = line.quantity * line.unit_price
