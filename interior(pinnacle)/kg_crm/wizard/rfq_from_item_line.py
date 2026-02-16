from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.website.tools import text_from_html


class Pofromestimation(models.TransientModel):
    _name = "estimation.po.creation"
    _description = "PO from Estimation"

    @api.model
    def get_default_line_ids(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        return self.env['crm.estimation.category.line'].browse(self._context.get('active_ids', [])).ids

    @api.model
    def get_default_ids(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        data = self.env['crm.estimation.category.line'].browse(self._context.get('active_ids', []))
        for dat in data:
            if dat.budget_utilized > dat.budget:
                return True

    @api.model
    def get_default_multi_ids(self):
        # sale_orders = self.env['sale.order'].browse(self.so_ids.ids)
        data = self.env['crm.estimation.category.line'].browse(self._context.get('active_ids', [])).mapped(
            'is_warning_budget')
        if len(data) > 1:
            for multi in data:
                if multi:
                    return True

    line_ids = fields.Many2many('crm.estimation.category.line', default=get_default_line_ids)
    vendor_id = fields.Many2one('res.partner', required=True)
    is_warning = fields.Boolean(default=get_default_ids)
    is_multi = fields.Boolean(default=get_default_multi_ids)

    # @api.depends('line_ids')
    # def _compute_warning_msg(self):
    #     for rec in self:
    #         if any(l.is_warning_budget for l in rec.line_ids):
    #             rec.is_warning = True
    #         else:
    #             rec.is_warning = False
    #
    #     # for rec in self.line_ids:
    #     #     self.is_warning = False
    #     #     if rec.is_warning_budget:
    #     #         self.is_warning = True

    def create_draft_po(self):
        line_items = self.env['crm.estimation.category.line'].browse(self.line_ids.ids)
        vals = self._prepare_po_vals()
        # for order in line_items:
        #     if order.po_created:
        #         raise ValidationError(_(
        #             "Purchase order already created for the Item %s with category %s.",
        #         )%(order.item.name,order.category_id.name))
        po = self.env['purchase.order'].sudo().create(vals)
        for so in line_items:
            # so.po_created = True
            so.category_line_id.update({'po_id': [(4, po.id)]})
            so.update({'po_ref': [(4, po.id)]})
        return {
            'name': _('PO'),
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'view_id': self.env.ref('purchase.purchase_order_form').id,
            'type': 'ir.actions.act_window',
            'res_id': po.id,
        }

    def _prepare_po_vals(self):
        line_items = self.env['crm.estimation.category.line'].browse(self.line_ids.ids)
        po_lines = []

        for rec in line_items:
            text = text_from_html(rec.description, True)
            acc = rec.category_line_id.project_id.analytic_account_id.id

            po_lines.append((0, 0, {
                'product_id': rec.category_id.product_id.id,
                'name': text,
                'product_qty': rec.qty,
                'price_unit': rec.rate,
                'budget': rec.budget,
                'estimation_item_line_id': rec.id,
                'product_uom': rec.item.id,
                'analytic_distribution': {acc: 100},
                'line_no': rec.line_no,
                'boq_line_total': rec.sub_total
            }))

        if not po_lines:
            raise ValidationError(_("No product list found for purchase order creation"))

        # 🔥 Sum all amount values in line_items
        lpo_sales_price = sum(line_items.mapped('amount'))
        lpo_discounted_price = sum(line_items.mapped('sub_total'))
        discount_perc = sum(line_items.mapped('discount_perc')) / len(line_items) if line_items else 0
        discount_amount = sum(line_items.mapped('discount')) / len(line_items) if line_items else 0

        po_vals = {
            'partner_id': self.vendor_id.id,
            'company_id': self.env.company.id,
            'origin': line_items[0].estimation_id.name,
            'order_line': po_lines,
            'estimation_id': line_items[0].estimation_id.id,
            'project_rel_id': line_items[0].estimation_id.project_id.id,
            'lpo_sales_price': lpo_sales_price,
            'lpo_discounted_price': lpo_discounted_price,
            'price': lpo_discounted_price,
            'lpo_budget_cost': lpo_discounted_price,
            'discount_perc': discount_perc,
            'discount_per': discount_perc,
            'discount_amount': discount_amount,
            'discount': discount_amount,
            'lpo_net_price':lpo_sales_price,
            'estimation_name':line_items[0].estimation_id.name
        }
        return po_vals
