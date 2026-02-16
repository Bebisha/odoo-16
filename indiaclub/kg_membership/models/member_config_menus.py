from odoo import _, api, fields, models

class MemberProfession(models.Model):
    _name = 'member.profession'

    name = fields.Char(string='Profession')
class MemberOccupation(models.Model):
    _name = 'member.occupation'

    name = fields.Char(string='Occupation')

class MemberEmployer(models.Model):
    _name = 'member.employer'

    name = fields.Char(string='Corporate')
    max_no_allowed = fields.Integer(string=' Maximum Nos Allowed')

class MemberIndustry(models.Model):
    _name = 'member.industry'

    name = fields.Char(string='Industry')

class MemberReligion(models.Model):
    _name = 'member.religion'

    name = fields.Char(string='Religion')
