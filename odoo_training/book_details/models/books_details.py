from odoo import fields, models,api,_


class BooksDetails(models.Model):
    _name = "books.details"
    _description = "Book details "


    name = fields.Char(string='Name of Book')
    image = fields.Image(string='Image')
    author_name_ids= fields.Many2many('res.partner',string='Authors Name')

    book_category = fields.Selection([('fantasy', 'Fantasy'), ('horror', 'Horror'), ('historical_fiction', 'Historical Fiction'),
                              ('nonfiction', 'Nonfiction'), ('biography', 'Biography'),
                              ('autobiography', 'Autobiography'), ('crime', 'Crime'),('memoir','Memoir')], string='Book Category'
                             )
    book_Number = fields.Char(string='ISBN Number')
    publisher_name = fields.Char(string=' Publisher Name')
    published_date = fields.Date(string='Published Date')
    book_available = fields.Boolean(string='Book Availability')
    responsible_id= fields.Many2one('res.users',string='Responsible',required=True, default=lambda self: self.env.user)
    related_partner_id = fields.Many2one('res.partner',string='Related Partner')
    serial_number = fields.Char(string="Serial Number", copy=False, index=True, readonly=False,
                                     default=lambda self: _('New'))
    description = fields.Html('Notes')
    booking_price = fields.Integer(string=' Book Price')
    invoice_reference = fields.Char(string='Payment reference')



    @api.model
    def create(self, vals):
        if vals.get('serial_number', _('New')) == _('New'):
            vals['serial_number'] = self.env['ir.sequence'].next_by_code(
                'book_detail_number') or _('New')
        res = super(BooksDetails, self).create(vals)
        return res



    @api.onchange('related_partner_id')
    def onchange_related_partner_id(self):
        return {'domain': {'related_partner_id': [('is_book_owner', '=', 'True')]}}


