from odoo import models, fields,api

class ProductInherit(models.Model):
    _inherit = "product.template"



    related_book_id = fields.Many2one('books.details',string='Related Book')

    @api.onchange('related_book_id')
    def compute_book_details(self):
        for rec in self:
            rec.list_price = rec.related_book_id.booking_price

            rec.default_code = rec.related_book_id.book_Number
            rec.name = rec.related_book_id.name
