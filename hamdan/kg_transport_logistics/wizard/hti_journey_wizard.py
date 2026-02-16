from odoo import models, fields, _, api
from odoo.exceptions import ValidationError


class HtiJourneyWizard(models.TransientModel):
    _name = "hti.journey.wizard"

    from_date = fields.Date('From Date', required=True)
    to_date = fields.Date('To Date', required=True)
    customer_id = fields.Many2one('res.partner', 'Customer')

    def print_hti_journey_report(self):
        query = """
                select hti_journey.date,
                hti_journey.hti_seq as indent,
                hti_journey.state as status,
                hti_journey.grand_total as ind_total,
                hti_journey.description as desc,
                res_partner.name as activity,
                enquiry_transport.enq_seq as request,
                transport_quotation.total_amount as req_total
                from hti_journey
                inner join enquiry_transport on hti_journey.enquiry_id = enquiry_transport.id
                inner join transport_quotation on hti_journey.transport_quotation_id = transport_quotation.id
                inner join res_partner on hti_journey.partner_id = res_partner.id
                """
        if self.customer_id:
            query += """ where hti_journey.partner_id = %d """ % self.customer_id.id

        if self.from_date and self.to_date:
            query += """ and hti_journey.date > '%s' """ % self.from_date
            query += """ and hti_journey.date < '%s' """ % self.to_date

        if self.from_date and self.to_date:
            if self.from_date > self.to_date:
                raise ValidationError(_("Start Date must be less than End Date!"))
        #
        self.env.cr.execute(query)
        query_result = self.env.cr.dictfetchall()
        data = {
            'form': self.read()[0],
            'query': query_result
        }
        return self.env.ref('kg_transport_logistics.action_hti_journey_pdf_report').report_action(self,
                                                                                                  data=data)

