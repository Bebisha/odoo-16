from odoo import models, fields, api
from datetime import datetime, timedelta

class HrEmployee(models.Model):
    _inherit = 'hr.employee'
    _description = 'Employee'

    birthday_this_week = fields.Boolean(
        string="Birthday This Week", compute="_compute_birthday_period", store=True
    )
    birthday_this_month = fields.Boolean(
        string="Birthday This Month", compute="_compute_birthday_period", store=True
    )

    # Compute method for this week and this month filter 
    @api.depends('birthday')
    def _compute_birthday_period(self):
        today = datetime.today().date()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        start_of_month = today.replace(day=1)
        end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)

        for employee in self:
            if employee.birthday:
                # Check if birthday falls within this week
                birthday_this_year = employee.birthday.replace(year=today.year)
                employee.birthday_this_week = start_of_week <= birthday_this_year <= end_of_week
                # Check if birthday falls within this month
                employee.birthday_this_month = start_of_month <= birthday_this_year <= end_of_month
            else:
                employee.birthday_this_week = False
                employee.birthday_this_month = False

    @api.model
    def send_birthday_reminders(self):
        today = datetime.today()
        today_month_day = today.strftime('%m-%d')

        # Find employees whose birthdays are today
        birthday_employees = self.search([('birthday', '!=', False)])
        birthday_employees_today = birthday_employees.filtered(
            lambda e: e.birthday.strftime('%m-%d') == today_month_day
        )

        if not birthday_employees_today:
            return  # No birthdays today, no need to send emails

        for birthday_employee in birthday_employees_today:
            # Determine which template to use based on department
            department = birthday_employee.department_id
            if department and department.template:
                if department.template == 'template1':
                    template = self.env.ref('zehntech_activity_and_birthday_reminders.email_template_1')
                elif department.template == 'template2':
                    template = self.env.ref('zehntech_activity_and_birthday_reminders.email_template_2')
                else:
                    template = self.env.ref('zehntech_activity_and_birthday_reminders.email_template_3')
            else:
                # Default to a template if no department template is set
                template = self.env.ref('zehntech_activity_and_birthday_reminders.email_template_1')

            # Update the recipient email and send the customized email
            template.email_to = birthday_employee.work_email
            template.send_mail(birthday_employee.id, force_send=True)

class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

    birthday_this_week = fields.Boolean(readonly=True)
    birthday_this_month = fields.Boolean(readonly=True)