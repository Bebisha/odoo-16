import base64
import io

from dateutil.relativedelta import relativedelta
import calendar as cal
from odoo import http
from odoo.http import request
from odoo.tools.safe_eval import pytz
from odoo.addons.portal.controllers import portal
from odoo.addons.portal.controllers.portal import pager as portal_pager
from babel.dates import format_datetime, format_date, format_time
from odoo.tools.misc import babel_locale_parse, get_lang
from datetime import datetime, date
import io
import zipfile
from odoo import http
from odoo.http import request
import mimetypes

def _formated_weekdays(locale):
    """ Return the weekdays' name for the current locale
        from Mon to Sun.
        :param locale: locale
    """
    formated_days = [
        format_date(date(2021, 3, day), 'EEE', locale=locale)
        for day in range(1, 8)
    ]
    # Get the first weekday based on the lang used on the website
    first_weekday_index = babel_locale_parse(locale).first_week_day
    # Reorder the list of days to match with the first weekday
    formated_days = list(formated_days[first_weekday_index:] + formated_days)[:7]
    return formated_days


class CustomerPortal(portal.CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        SupplierAudit = request.env['supplier.audit']
        if 'audit_count' in counters:
            values['audit_count'] = SupplierAudit.sudo().search_count([])
            # values['audit_count'] = SupplierAudit.search_count([('partner_id', '=', request.env.user.partner_id.id)])
        CapaReport = request.env['audit.checklist.line']
        if 'capa_count' in counters:
            values['capa_count'] = CapaReport.sudo().search_count(
                [('meet_requirement', 'not in', ['A', False]), ('item', '!=', False),
                 ('checklist_id.state', '!=', 'canceled')])
        return values

    def _render_portal_audit(self, template, page, date_begin, date_end, sortby, filterby, domain, searchbar_filters,
                             default_filter, url, history, page_name, key):
        values = self._prepare_portal_layout_values()
        SupplierAudit = request.env['supplier.audit']
        partner = request.env.user.partner_id

        # count for pager
        count = SupplierAudit.sudo().search_count([])
        # count = SupplierAudit.search_count([('partner_id', '=', partner.id)])

        # make pager
        pager = portal_pager(
            url=url,
            url_args={},
            total=count,
            page=page,
            step=self._items_per_page
        )

        # search the purchase orders to display, according to the pager data
        domain = []
        # domain = [('partner_id', '=', partner.id)]
        orders = SupplierAudit.sudo().search(
            domain,
            limit=self._items_per_page,
            offset=pager['offset']
        )
        request.session[history] = orders.ids[:100]

        values.update({
            'date': date_begin,
            key: orders,
            'page_name': page_name,
            'pager': pager,
            'sortby': sortby,
            'default_url': url,
        })
        return request.render(template, values)

    @http.route(['/audit/audit', '/audit/audit/page/<int:page>'], type='http', auth="user", website=True)
    def portal_audit_report_templ(self, page=1, date_begin=None, date_end=None, sortby=None, filterby=None, **kw):
        return self._render_portal_audit(
            "kg_supplier_audit.portal_audit_template",
            page, date_begin, date_end, sortby, filterby,
            [],
            {},
            'all',
            "/audit/audit",
            '',
            'audit',
            'audit'
        )

    @http.route(['/audit/capa'], type='http', auth="user", website=True)
    def portal_capa_report_templt(self, **kw):
        access_token = kw.get('access_token')
        audit = request.env['supplier.audit'].sudo().search([('access_token', '=', access_token)])
        values = {'capa': audit.checklist_line_ids,
                  'audit': audit.name,
                  'audit_id': audit.id,
                  'capa_line_status': audit.capa_line_status,
                  'supplier_id': audit.supplier_id.id,
                  'logged_partner': request.env.user.partner_id.id}
        return request.render('kg_supplier_audit.portal_customer_capa_template', values)

    @http.route(['/audit/capa/supplier'], type='http', auth="public", website=True)
    def portal_capa_report_templ(self, **kw):
        access_token = kw.get('access_token')
        audit = request.env['supplier.audit'].sudo().search([('access_token', '=', access_token)])
        if audit.technical_review:
            capa_line_ids = audit.capa_line_ids.filtered(lambda x: x.technical_status != 'Approved')
        else:
            capa_line_ids = audit.capa_line_ids.filtered(lambda x: x.capa_status != 'Approved')
        values = {'capa': capa_line_ids,
                  'audit': audit.name,
                  'audit_id': audit.id,
                  'state': audit.state,
                  'supplier_id': audit.supplier_id.id,
                  'logged_partner': request.env.user.partner_id.id}
        return request.render('kg_supplier_audit.portal_supplier_capa_template', values)

    @http.route('/download_documents', type='http', auth="public", website=True)
    def download_many2many_values(self, **kw):
        capa_line = request.env['audit.checklist.line'].sudo().browse(int(kw.get('capa')))
        zip_data = io.BytesIO()
        with zipfile.ZipFile(zip_data, 'w') as zipf:
            for document in capa_line.document_ids:
                supplier_doc = base64.b64decode(document.datas)  # Decode base64 data
                zipf.writestr(document.name, supplier_doc)  # Write decoded data to zip
        zip_data.seek(0)
        headers = [('Content-Type', 'application/zip'),
                   ('Content-Disposition', 'attachment; filename=' + capa_line.item + '-evidence_doc.zip')]
        return request.make_response(zip_data.getvalue(), headers=headers)

    @http.route(['/popup/save'], type='http', auth="public", website=True)
    def popup_save(self, **kw):
        print("KW", kw)

    @http.route(['/capa/status/approval'], type='json', auth="public", website=True)
    def capa_status_approval(self, **kw):
        audit_obj = request.env['supplier.audit'].sudo().browse(int(kw.get('audit_id')))
        audit_obj.capa_line_ids.write({'capa_status': 'Approved'})
        return True

    @http.route(['/audit/final/submit'], type='json', auth="public", website=True)
    def audit_final_submit(self, **kw):
        audit_obj = request.env['supplier.audit'].sudo().browse(int(kw.get('audit_id')))
        audit_obj.write({'state': 'supplier_submitted'})
        checklist_obj = request.env['audit.checklist'].sudo().search([('audit_id', '=', audit_obj.id), ('state', '!=', 'canceled')], limit=1)
        audit_notification_activity = request.env.ref(
            'kg_supplier_audit.audit_capa_report_submitted')
        activity_1 = checklist_obj.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_notification_activity)
        activity_1.unlink()

        audit_scheduled_activity = request.env.ref(
            'kg_supplier_audit.audit_scheduled')
        scheduled_activity = checklist_obj.activity_ids.filtered(
            lambda l: l.activity_type_id == audit_scheduled_activity)
        scheduled_activity.unlink()

        checklist_obj.activity_schedule('kg_supplier_audit.audit_capa_report_submitted', user_id=audit_obj.assessor_id.id,
                                        note=f'The supplier has submitted CAPA report of Audit({audit_obj.name}).')

        email_values = {
            'email_to': audit_obj.assessor_id.email,
            'email_from': request.env.user.email_formatted,
            'author_id': request.env.user.partner_id.id,
        }
        mail_template = request.env.ref('kg_supplier_audit.report_capa_mail_template')
        mail_template.sudo().send_mail(audit_obj.id, force_send=True, email_values=email_values)
        return True

    @http.route(['/doc/upload'], type='json', auth="public", website=True)
    def doc_upload(self, **kw):
        att_ids = []
        for att in kw.get('values'):
            # supplier_doc = att['supplier_doc']
            # if isinstance(supplier_doc, str):
            #     supplier_doc = supplier_doc.encode('utf-8')  # Convert string to bytes
            attachment = request.env['ir.attachment'].sudo().create({
                'name': att['doc_name'],
                'type': 'binary',
                'res_model': 'audit.checklist.line',
                'datas': att['supplier_doc'],
                'mimetype': att['doc_type'],
            })
            att_ids.append(attachment.id)
        values = {'document_ids': [(6, 0, att_ids)]}
        capa_line = request.env['audit.checklist.line'].sudo().browse(int(kw.get('capa_line_id')))
        capa_line.write(values)
        return True

    @http.route(['/val/upload'], type='json', auth="public", website=True)
    def submit_capa_line(self, **kw):
        capa_line_id = kw.get('capa_line_id')
        values = {'root_cause': kw.get('root_cause'),
                      'corrective_action': kw.get('corrective_action'),
                      'responsibility': kw.get('responsibility'),
                      'date_implementation': kw.get('date_implementation')
                      }
        capa_line = request.env['audit.checklist.line'].sudo().browse(int(capa_line_id))
        capa_line.write(values)
        return True

    @http.route(['/audit/supplier'], type='http', auth="public", website=True)
    def portal_supplier_portal(self, **kw):
        access_token = kw.get('access_token')
        supplier = request.env['res.partner'].sudo().search([('access_token', '=', access_token)])
        audits = request.env['supplier.audit'].sudo().search([('supplier_id', '=', supplier.id)])
        values = {'audit': audits}
        return request.render('kg_supplier_audit.portal_supplier_audit_template', values)

    def _get_audit_slots(self, timezone, filter_users=None, reference_date=None):
        if not reference_date:
            reference_date = datetime.utcnow()

        requested_tz = pytz.timezone(timezone)

        last_day = requested_tz.fromutc(reference_date + relativedelta(days=30))
        nb_slots_previous_months = 0

        today = requested_tz.fromutc(reference_date)
        start = today
        locale = babel_locale_parse(get_lang(request.env).code)
        month_dates_calendar = cal.Calendar(locale.first_week_day).monthdatescalendar
        months = []
        while (start.year, start.month) <= (last_day.year, last_day.month):
            nb_slots_next_months = 0
            has_availabilities = False
            dates = month_dates_calendar(start.year, start.month)
            for week_index, week in enumerate(dates):
                for day_index, day in enumerate(week):
                    mute_cls = weekend_cls = today_cls = None
                    today_slots = []
                    if day.weekday() in (locale.weekend_start, locale.weekend_end):
                        weekend_cls = 'o_weekend'
                    if day == today.date() and day.month == today.month:
                        today_cls = 'o_today'
                    if day.month != start.month:
                        mute_cls = 'text-muted o_mute_day'

                    today_slots = sorted(today_slots, key=lambda d: d['datetime'])
                    dates[week_index][day_index] = {
                        'day': day,
                        'slots': today_slots,
                        'mute_cls': mute_cls,
                        'weekend_cls': weekend_cls,
                        'today_cls': today_cls
                    }

                    has_availabilities = has_availabilities or bool(today_slots)

            months.append({
                'id': len(months),
                'month': format_datetime(start, 'MMMM Y', locale=get_lang(request.env).code),
                'month_only': format_datetime(start, 'MMMM', locale=get_lang(request.env).code),
                'weeks': dates,
                'start': start.date(),
                'nb_slots_previous_months': nb_slots_previous_months,
                'nb_slots_next_months': nb_slots_next_months,
            })
            nb_slots_previous_months = nb_slots_next_months
            start = start + relativedelta(months=1)
        return months

    @http.route(['/view/audit/schedule'], type='http', auth="user", website=True, sitemap=True)
    def view_audit_schedule(self, **post):
        formated_days = _formated_weekdays(get_lang(request.env).code)

        slots = self._get_audit_slots(request.env.user.tz or pytz.utc, filter_users=None)
        month_first_available = next((month['id'] for month in slots), False)
        month_before_update = post.get('month_before_update')
        month_kept_from_update = next((month['id'] for month in slots if month['month'] == month_before_update),
                                      False) if month_before_update else False
        return request.render('kg_supplier_audit.view_audit_calendar_form', {
            'formated_days': formated_days,
            'slots': slots,
            'month_first_available': month_first_available,
            'month_kept_from_update': month_kept_from_update,
        })

