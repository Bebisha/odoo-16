from odoo import fields, models, api, _, exceptions
from odoo.exceptions import AccessError, MissingError, ValidationError, UserError
from datetime import date, datetime


class HolidaysRequest(models.Model):
    _inherit = 'hr.leave'

    is_annual = fields.Boolean(compute='get_is_anual', copy=False)
    air_ticket = fields.Many2one('air.ticket')
    is_settled = fields.Boolean(default=False)

    def unlink(self):
        res_user = self.env['res.users'].search([('id', '=', self._uid)])
        if not res_user.has_group('kg_purchase.group_time_off_user_id'):
            raise exceptions.UserError("You don't have the permission to delete this Time Off!")
        return super(HolidaysRequest, self).unlink()

    @api.depends('holiday_status_id')
    def get_is_anual(self):
        for rec in self:
            rec.is_annual = False
            if rec.holiday_status_id.code == 'AL':
                rec.is_annual = True
            else:
                rec.is_annual = False

    #
    @api.model_create_multi
    def create(self, vals):
        res = super(HolidaysRequest, self).create(vals)
        if res:
            if res.leave_type_request_unit == 'hour':
                if res.number_of_days_display > .375:
                    raise ValidationError('Can not Take Early Leaves more than 3 Hours')
            # if res.employee_ids:
            #     for employee in res.employee_ids:
            #         if res.request_date_from < employee.confirmation_date:
            #             if employee.employment_status == 'probation':
            #                 if not employee.is_allow:
            #                     raise ValidationError(
            #                         _("The Requested Employee is in Probation Period. If you want to request contact HR to Allow Request."))
            #
            #         leave_date = res.request_date_from
            #         contct_date = res.employee_id.first_contract_date
            #         if leave_date and contct_date:
            #             if leave_date.year == contct_date.year and not employee.is_approve:
            #                 raise ValidationError(
            #                     _("You are not allowed to take leave in join year. If you want to request contact HR"))
            #         else:
            #             raise ValidationError(_("This employee does not have contract"))
        return res

    def action_validate(self):
        res = super(HolidaysRequest, self).action_validate()
        if len(self.air_ticket) != 0:
            self.air_ticket.is_used = True
        return res

    def action_refuse(self):
        res = super(HolidaysRequest, self).action_refuse()
        if len(self.air_ticket) != 0:
            self.air_ticket.is_used = False
        return res

    # def write(self, vals):
    #     res = super(HolidaysRequest, self).write(vals)
    #     if 'request_date_from' in vals:
    #         leave_date = vals.get('request_date_from')
    #         contct_date = res.employee_id.first_contract_date
    #         if leave_date and contct_date:
    #             if leave_date.year == contct_date.year and not res.employee_id.allow_join_year_leave:
    #                 raise ValidationError(
    #                     _("You are not allowed to take leave in join year. If you want to request contact HR"))
    #     return res

    class InhTimeoffType(models.Model):
        _inherit = 'hr.leave.type'
        _description = 'Inherit Leave Type'

        code = fields.Char()
