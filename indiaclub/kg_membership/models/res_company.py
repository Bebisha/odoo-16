from odoo import _, api, fields, models
from datetime import datetime


class ResCompany(models.Model):
    _inherit = 'res.company'

    document = fields.Binary(string='Document')

    # def action_download_file(self):
    #     self.ensure_one()
    #     return {
    #         'type': 'ir.actions.act_url',
    #         'url':  '/web/binary/document' % self.id
    #     }


class ResCountryKg(models.Model):
    _name = 'res.country.kg'
    _description = 'country'
    _rec_name = 'country_id'

    is_club_country = fields.Boolean(string='Club Country', readonly=True, default=True)
    country_id = fields.Many2one('res.country')


class CountryStateKg(models.Model):
    _name = 'res.country.state.kg'
    _rec_name = 'state_id'

    state_id = fields.Many2one(
        'res.country.state',
    )

    country_id = fields.Many2one('res.country.kg', string='Country', required=True, )
    is_club_state = fields.Boolean(string='Club State', readonly=True, default=True)


class StateCityKg(models.Model):
    _name = 'res.city.kg'
    _rec_name = 'name'

    name = fields.Char('City')
    state_id = fields.Many2one(
        'res.country.state.kg',
    )
    state_id_kg = fields.Many2one(
        'res.country.state.kg', string='State'
    )
    country_id = fields.Many2one('res.country.kg', string='Country', required=True, )
    # is_club_state = fields.Boolean(string='Club State', readonly=True, default=True)
