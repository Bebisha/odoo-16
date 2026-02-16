from odoo import api, fields, models


class YggTable(models.Model):
    _name = 'ygg.table'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _description = 'YGG Table Config'

    name = fields.Char("Name")
    odoo_model_id = fields.Many2one('ir.model', 'Odoo Table')
    ygg_model_id = fields.Many2one('ir.model', 'YGG DB Model')

    field_lines = fields.One2many('ygg.field.line', 'ygg_table_id', copy=True)
    db_name = fields.Char("Database name")
    date_filter = fields.Boolean('Date Filter', compute="compute_date_filter")
    search_ygg_field = fields.Char('Search Field')
    search_ygg_value = fields.Char('Search Value')

    @api.depends('field_lines')
    def compute_date_filter(self):
        for rec in self:
            line = rec.field_lines.filtered(lambda x: x.date_filter)
            if line:
                rec.date_filter = True
            else:
                rec.date_filter = False


class YggFieldLine(models.Model):
    _name = 'ygg.field.line'
    _description = 'YGG Table Line'

    ygg_table_id = fields.Many2one('ygg.table')
    ygg_field_name = fields.Char('YGG Field Name')
    ygg_field_type = fields.Selection([('char', 'Char'),
                                       ('text', 'Text'),
                                       ('integer', 'Integer'),
                                       ('float', 'Float'),
                                       ('selection', 'Selection'),
                                       ('monetary', 'Monetary'),
                                       ('boolean', 'Boolean'),
                                       ('many2one', 'Many2one'),
                                       ('many2many', 'Many2many'),
                                       ('date', 'Date'),
                                       ('datetime', 'Datetime'),
                                       ], required=True)
    odoo_related_model_id = fields.Char(related='odoo_field_id.relation', string='Related Model')
    odoo_model_id = fields.Many2one(related='ygg_table_id.odoo_model_id')
    odoo_field_id = fields.Many2one('ir.model.fields', 'Odoo Field', domain="[('model_id', '=', odoo_model_id)]")
    primary_key = fields.Selection([('yes', 'Yes'), ('no', 'No')], required=True, default='no')
    date_filter = fields.Boolean('Date Filter', default=False)
    m2o_search_key = fields.Char('M2o Search Key')

    @api.constrains('date_filter')
    def _check_date_filter(self):
        for rec in self:
            if rec.date_filter:
                domain = [
                    ('date_filter', '=', True),
                    ('id', '!=', rec.id),
                    ('ygg_table_id', '=', rec.ygg_table_id.id)
                ]
                nlines = self.search(domain)
                if nlines:
                    nlines.write({'date_filter': False})

    @api.constrains('primary_key')
    def _check_primary_key(self):
        for rec in self:
            if rec.primary_key == 'yes':
                domain = [
                    ('primary_key', '=', 'yes'),
                    ('id', '!=', rec.id),
                    ('ygg_table_id', '=', rec.ygg_table_id.id)
                ]
                nlines = self.search(domain)
                if nlines:
                    nlines.write({'primary_key': 'no'})


