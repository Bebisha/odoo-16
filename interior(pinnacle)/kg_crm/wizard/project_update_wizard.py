from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class ProjectWizard(models.TransientModel):
    _name = "project.update.wizard"

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    project_id = fields.Many2one('project.project', string="Project")

    def show_project_updates(self):
        # def project_update_all_action(self):
        # action = self.env['ir.actions.act_window']._for_xml_id('project.project_update_all_action')
        # action['display_name'] = _("%(name)s's Updates", name=self.project_id.name)
        # return action
        if self.project_id:
            domain = [('project_id', '=', self.project_id.id)]
            if self.start_date:
                domain += [('date', '>=', self.start_date)]
            if self.end_date:
                domain += [('date', '<=', self.end_date)]
            updates = self.env['project.update'].sudo().search(domain)
            updates_all = self.env['project.update'].sudo().search([])

            if updates:
                print(self.project_id.exists(), 'existsssssssssssss')

                action = {
                    'name': 'Project Update',
                    'type': 'ir.actions.act_window',
                    'view_mode': 'kanban,tree,form',
                    'res_model': 'project.update',
                    'context': {'default_project_id': self.project_id.id},
                    'domain': [('id', 'in', updates.ids)],
                    'target': 'current',
                    # 'search_view_id': [self.env.ref('project.project_update_view_search').id]
                }
                return action
            else:
                raise ValidationError('No Updates found')
        else:
            raise UserError("Please choose a project for fetching updates")
