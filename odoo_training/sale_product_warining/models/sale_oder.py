from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    project = fields.Char(string='Project')
    product_refer_code = fields.Char("Code" ,compute="duplicate_products")
    # product_refer = fields.Boolean()

    @api.depends('order_line')
    @api.constrains('order_line')
    # @api.onchange('order_line','order_line.product_id')
    def duplicate_products(self):
        product_mapp=self.order_line.mapped('product_id')
        print('product_refer_code', self.product_refer_code)
        products =[]
        no_prdouct=""
        # if self.order_line.product_id:
        #     for rec in self:
        #         products = self.env['sale.oder.line'].search(
        #             [('product_id', '=', rec.product_id),
        #              ('order_line', '=', rec.order_line)])

        for rec in list(set(product_mapp)):
            if rec.default_code and rec.default_code not in products:
                lines = self.order_line.filtered(lambda x:x.product_id.id==rec.id)
                if len(lines)> 1:
                    products.append((rec.default_code))
                    # self.product_refer = True
                    if not no_prdouct:
                        no_prdouct += rec.default_code
                    else:
                        no_prdouct += ',' + rec.default_code
        if no_prdouct:
            self.product_refer_code = 'Internal Reference: ' + no_prdouct
        else:
            self.product_refer_code = ''
        print( ' self.product_refer_code----',self.product_refer_code)

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    refer_code = fields.Char(string='Reference code', compute='onchange_related_partner_id')

    @api.depends('product_id')
    def onchange_related_partner_id(self):
      for rec in self:
          rec.refer_code=rec.default_code

    # @api.model_create_multi
    # def create(self, vals_list):
    #     for vals in vals_list:
    #         if vals['product_id']:
    #             print('pr----------------------', vals['product_id'])
    #             existing_product_soline = self.env['sale.order.line'].search([('product_id', '=', vals['product_id']),('order_id','=',vals['order_id'])])
    #             # existing_product_soline = self.search(
    #             #     [('order_id', '=', vals.get('order_id')),
    #             #      ('product_id', '=', vals.get('product_id'))
    #             #      ], limit=1)
    #     return super(SaleOrderLine, self).create(vals_list)

    # @api.model
    # def create(self, vals_list):
    #     print('vals_list-------------', vals_list)
    #     for vals in vals_list:
    #         print('vlas---------------',vals)
    #         print(vals.get('product_id'))
    #         # vals_list_newproduct = []
    #
    # existing_product_soline = self.search(
    #     [('order_id', '=', vals.get('order_id')),
    #      ('product_id', '=', vals.get('product_id'))
    #      ], limit=1)
    #         print('existing_product_soline', existing_product_soline)
    #         refer_code = existing_product_soline.mapped('product_id.default_code')
    #         self.product_refer_code = refer_code
    #         print("kjkkkjdj", refer_code)
    #         print('existing_product_soline----------------', existing_product_soline)
    #         if existing_product_soline:
    #             warning_msg = _("Customer warning limit exceeded.....")
    #             return {
    #                 'warning': {'title': _('Warning'),
    #                             'message': _('Please note this purchase order is for subcontracting purposes.')}
    #             }

    # return {'warning': {
    #     'title': 'Due',
    #     'message': warning_msg,
    # }}

    # else:
    #         return super(SaleOrderLine, self).create(vals_list)
