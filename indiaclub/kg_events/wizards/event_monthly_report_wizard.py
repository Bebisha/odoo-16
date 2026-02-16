import base64
import math
from datetime import date, datetime

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from collections import defaultdict


class EventMonthlyReportWizard(models.TransientModel):
    _name = 'event.monthly.report.wizard'
    _description = 'Event Monthly Report Wizard'

    start_date = fields.Date(string="Start Date", default=fields.Date.today())
    end_date = fields.Date(string="End Date", default=fields.Date.today())
    company_id = fields.Many2one(comodel_name='res.company', default=lambda self: self.env.user.company_id,
                                 string='Company')
    hall_ids = fields.Many2many('event.halls', string='Hall')
    detailed_report = fields.Boolean(string='Detailed Report')

    def default_get(self, fields):
        res = super(EventMonthlyReportWizard, self).default_get(fields)
        halls = self.env['event.halls'].search([])
        res['hall_ids'] = [(6, 0, halls.ids)]
        return res

    def event_monthly_report_button(self):
        """ Function to print the events monthly report """
        if self.start_date > date.today():
            raise ValidationError(_('No records found'))

        Event = self.env['event.event']
        data = {
            'start_date': self.start_date.strftime('%d/%m/%Y'),
            'end_date': self.end_date.strftime('%d/%m/%Y'),
        }

        details = []
        combined_events = set()  # To avoid duplicates in individual halls

        # ----- MULTI-HALL EVENTS -----
        selected_hall_ids = set(self.hall_ids.ids)

        multi_hall_groups = defaultdict(list)
        multi_hall_events = Event.search([
            ('hall_id', '!=', False),
            ('stage_id.name', '=', 'Ended'),
            ('date_begin', '>=', self.start_date),
            ('date_end', '<=', self.end_date),
        ]).filtered(lambda e: len(e.hall_id) > 1)

        for ev in multi_hall_events:
            event_hall_ids = set(ev.hall_id.ids)

            # ✅ Only include if ALL halls of the event are selected in wizard
            if not event_hall_ids.issubset(selected_hall_ids):
                continue

            invoice_names = ", ".join(
                ev.invoice_ids.filtered(lambda inv: inv.move_type == 'out_invoice').mapped('name')
            )

            if not ev.invoice_id:
                continue

            hall_names = [h.name for h in ev.hall_id]
            hall_codes = list(set(h.hall_code for h in ev.hall_id))
            combined_hall_name = " & ".join(hall_names)
            combined_hall_code = " & ".join(hall_codes)

            pax = ev.pax_no or 0
            if ev.invoice_id:
                line = next(
                    (l for l in ev.invoice_id.invoice_line_ids if l.account_id.code != '21100055'),
                    None
                )
                if line:
                    today = datetime(2025, 8, 22, 00,00,00)
                    line_date = line.create_date if line.create_date else today

                    if line_date < today:
                        rate = line.price_subtotal / (line.quantity if line.quantity else 1.0)
                    else:
                        rate = line.price_unit
                    total = line.price_subtotal
                else:
                    rate = 0.0
                    total = 0.0
            else:
                rate = 0.0
                total = 0.0

            multi_hall_groups[(combined_hall_name, combined_hall_code)].append({
                'fp_number': ev.event_sequence,
                'client_name': ev.client,
                'membership_no': ev.partner_id.membership_no,
                'event_date': ev.date_begin.strftime("%d-%m-%Y"),
                'invoice_no': ev.invoice_id.name,
                'pax': pax,
                'rate': rate,
                'total': round(total,2),
            })
            combined_events.add(ev.id)

        # Add grouped multi-hall events to details
        for (name, code), events in multi_hall_groups.items():
            subtotal_rate = sum(e['rate'] for e in events)
            subtotal_total = sum(e['total'] for e in events)
            details.append({
                'hall_name': name,
                'hall_code': code,
                'events': events,
                'subtotal_rate': subtotal_rate,
                'subtotal_total': round(subtotal_total,2),
            })

        # ----- SINGLE HALL EVENTS -----
        for hall in self.hall_ids:
            events = Event.search([
                ('hall_id', '=', hall.id),
                ('stage_id.name', '=', 'Ended'),
                ('date_begin', '>=', self.start_date),
                ('date_end', '<=', self.end_date),
            ]).filtered(lambda e: len(e.hall_id) == 1 and e.id not in combined_events)

            event_lines = []
            for ev in events:
                invoice_names = ", ".join(
                    ev.invoice_ids.filtered(lambda inv: inv.move_type == 'out_invoice').mapped('name')
                )

                # Skip if no invoice
                if not ev.invoice_id:
                    continue

                pax = ev.pax_no or 0
                if ev.invoice_id:
                    line = next(
                        (l for l in ev.invoice_id.invoice_line_ids if l.account_id.code != '21100055'),
                        None
                    )
                    if line:
                        today = datetime(2025, 8, 22, 00,00,00)
                        line_date = line.create_date if line.create_date else today

                        if line_date < today:
                            rate = line.price_subtotal / (line.quantity if line.quantity else 1.0)
                        else:
                            rate = line.price_unit
                        total = line.price_subtotal
                    else:
                        rate = 0.0
                        total = 0.0
                else:
                    rate = 0.0
                    total = 0.0

                event_lines.append({
                    'fp_number': ev.event_sequence,
                    'client_name': ev.client,
                    'membership_no': ev.partner_id.membership_no,
                    'event_date': ev.date_begin.strftime("%d-%m-%Y"),
                    'invoice_no': ev.invoice_id.name,
                    'pax': pax,
                    'rate': rate,
                    'total': round(total,2),
                })

            if event_lines:
                subtotal_rate = sum(e['rate'] for e in event_lines)
                subtotal_total = sum(e['total'] for e in event_lines)
                details.append({
                    'hall_name': hall.name,
                    'hall_code': hall.hall_code,
                    'events': event_lines,
                    'subtotal_rate': subtotal_rate,
                    'subtotal_total': round(subtotal_total,2),
                })
        data['details'] = details

        return {
            'type': 'ir.actions.report',
            'name': 'Events Monthly Report',
            'report_name': 'kg_events.events_monthly_report_template',
            'report_type': 'qweb-pdf',
            'paperformat_id': self.env.ref('kg_events.paperformat_event_monthly_report_id').id,
            'data': data,
        }
