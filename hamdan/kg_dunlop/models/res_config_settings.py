# -*- coding: utf-8 -*-

from odoo import models, fields, api
from ast import literal_eval



class ResConfigSettings(models.TransientModel):
    """"Inherited model for adding extra fields"""
    _inherit = 'res.config.settings'

    discount_limit = fields.Float(string='Discount Limit ', config_parameter='kg_dunlop.discount_limit')
    hamdan_trading_group_image = fields.Binary(string='Image', related='company_id.hamdan_trading_group_image',
                                               readonly=False)
    has_hamdan_trading_group_image = fields.Boolean(string="Hamdan Trading Group Image",
                                                    related='company_id.has_hamdan_trading_group_image', readonly=False)

    # stock_hold_limit = fields.Float(string="Stock hold limit", config_parameter='kg_dunlop.stock_hold_limit')
    arabic_narration_html = fields.Html(string='Arabic Terms and Conditions')
    pos_reminder_recipients = fields.Many2many('res.users', string='POS Reminder Recipients')

    @api.model
    def get_values(self):
        """ Get values for fields in the settings
         and assign the value to the fields"""
        res = super(ResConfigSettings, self).get_values()
        res.update(discount_limit=self.env['ir.config_parameter'].get_param('discount_limit'), )
        res.update(arabic_narration_html=self.env['ir.config_parameter'].get_param('arabic_narration_html'))
        with_user = self.env['ir.config_parameter'].sudo()
        reminder_users = with_user.get_param('kg_dunlop.pos_reminder_recipients')
        res.update(pos_reminder_recipients=[(6, 0, literal_eval(reminder_users))] if reminder_users else [])
        return res

    def set_values(self):
        """ save values in  the settings fields"""
        super(ResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param("discount_limit", self.discount_limit)
        self.env['ir.config_parameter'].sudo().set_param("arabic_narration_html", self.arabic_narration_html)
        self.env['ir.config_parameter'].sudo().set_param('kg_dunlop.pos_reminder_recipients',
                                                          self.pos_reminder_recipients.ids)