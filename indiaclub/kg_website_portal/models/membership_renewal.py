from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class MembershipRenewal(models.Model):
    _inherit = 'membership.renewal'

    @api.model
    def get_values_for_website(self, member):
        if member:
            member_id = self.env['res.partner'].sudo().search([('id', '=', member)])
            dependents = []
            for dep in member_id.dependent_members:
                dependents.append({'dependent_id': dep.dependent_id.id,
                                   'member_name': dep.firstname,
                                   'sur_name': dep.sur_name,
                                   'membership_no': dep.membership_no,
                                   'age': dep.age,
                                   'dependent_type': dep.dependent_type,
                                   })
            return {
                'membership_no': member_id.membership_no,
                'membership_category': member_id.membership_type_id.id,
                'prev_membership_expiry_date': member_id.membership_validity,
                'dependent_lines': dependents
            }

    @api.model
    def load_dependent_values(self, depend_partner, mem_no, new_mem_no, age, member_type, exp_date):
        if depend_partner:
            partner = self.env['res.partner'].sudo().browse(int(depend_partner))

            member_type_obj = self.env['member.category'].sudo().browse(int(member_type))
            vals = {'member_name': partner.id,
                    'member_no': mem_no,
                    'new_member_no': new_mem_no,
                    'age': age,
                    'type': member_type_obj.id,
                    # 'expiry': exp_date
                    }
            member_line = self.env['membership.renewal.line'].sudo().create(vals)
            return {'member_line_id': member_line.id,
                    'partner_name': partner.name,
                    'category_name': member_type_obj.name,
                    'member_line': member_line}

    @api.model
    def delete_membership_line(self, id):
        """A Method used to Delete Academic detail of the applicant.

        Returns:
            It returns True after creating the record for
            the education of the applicant.
        """
        return self.env['membership.renewal.line'].sudo().browse(id).unlink()

    @api.model
    def create_renewal_form(self, values):
        if values:
            member_no = values['member_no']
            partner_id = int(values['partner_id'])
            club_member = values['club_member']
            category_id = int(values['category_id'])
            membership_expiry_date = values['membership_expiry_date']
            rejoin_date = values['rejoin_date']
            no_of_month = values['no_of_month']
            prev_club_member = values['prev_club_member']
            prev_category_id = int(values['prev_category_id'])
            prev_membership_no = values['prev_membership_no']
            prev_membership_expiry_date = values['prev_membership_expiry_date']
            prev_club_total_invoice_amount = values['prev_club_total_invoice_amount']
            project_lines = []
            for i in values['project_cost_ids']:
                project_lines.append((0, 0, {
                    'member_name': int(i['partner_id']),
                    'member_no': i['member_no'],
                    'new_member_no': i['new_member_no'],
                    'age': i['age'],
                    'type': int(i['member_type']),
                    'expiry': i['expiry_date']
                }))
            renewal_id = self.env['membership.renewal'].sudo().create({'member_id': partner_id,
                                                                       'club_member': club_member,
                                                                       'membership_category': category_id,
                                                                       'membership_no': member_no,
                                                                       'membership_expiry': membership_expiry_date,
                                                                       'rejoin_date': rejoin_date,
                                                                       'no_months': no_of_month,
                                                                       'club_member_previous': prev_club_member,
                                                                       'membership_category_previous': prev_category_id,
                                                                       'membership_no_previous': prev_membership_no,
                                                                       'membership_expiry_previous': prev_membership_expiry_date,
                                                                       'invoice_amount': prev_club_total_invoice_amount,
                                                                       'line_ids': project_lines})
            val = values.update({'renewal_id': renewal_id.id})
            return val
