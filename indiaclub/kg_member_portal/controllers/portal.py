from typing import re


from odoo import http
from odoo import fields, http, SUPERUSER_ID, _
import binascii
from odoo.exceptions import AccessError, MissingError, ValidationError, UserError
from odoo.fields import Command


from odoo.http import request
from odoo.exceptions import AccessError, MissingError
from odoo.addons.portal.controllers.portal import CustomerPortal,  pager as portal_pager
from odoo.addons.portal.controllers.mail import _message_post_helper
from odoo.addons.payment.controllers.portal import PaymentPortal


# class PortalAccount(CustomerPortal):
class PortalAccount(CustomerPortal):

    @http.route(['/my/invoices/<int:invoice_id>'], type='http', auth="public", website=True)
    def portal_my_invoice_detail(self, invoice_id, access_token=None, report_type=None, download=False, **kw):
        try:
            invoice_sudo = self._document_check_access('account.move', invoice_id, access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            # Replace 'your_custom_report_template' with the name of your custom report template
            return self._show_report(model=invoice_sudo, report_type=report_type, report_ref='tax_invoice.action_report_member_invoice', download=download)

        values = self._invoice_get_page_view_values(invoice_sudo, access_token, **kw)
        return request.render("account.portal_invoice_page", values)

    @http.route(['/my/orders/<int:order_id>'], type='http', auth="public", website=True)
    def portal_order_page(self, order_id, report_type=None, access_token=None, message=False, download=False, **kw):
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=order_sudo, report_type=report_type,
                                     report_ref='sale.action_report_saleorder', download=download)

        if request.env.user.share and access_token:
            # If a public/portal user accesses the order with the access token
            # Log a note on the chatter.
            today = fields.Date.today().isoformat()
            session_obj_date = request.session.get('view_quote_%s' % order_sudo.id)
            if session_obj_date != today:
                # store the date as a string in the session to allow serialization
                request.session['view_quote_%s' % order_sudo.id] = today
                # The "Quotation viewed by customer" log note is an information
                # dedicated to the salesman and shouldn't be translated in the customer/website lgg
                context = {'lang': order_sudo.user_id.partner_id.lang or order_sudo.company_id.partner_id.lang}
                msg = _('Quotation viewed by customer %s', order_sudo.partner_id.name)
                del context
                _message_post_helper(
                    "sale.order",
                    order_sudo.id,
                    message=msg,
                    token=order_sudo.access_token,
                    message_type="notification",
                    subtype_xmlid="mail.mt_note",
                    partner_ids=order_sudo.user_id.sudo().partner_id.ids,
                )

        backend_url = f'/web#model={order_sudo._name}' \
                      f'&id={order_sudo.id}' \
                      f'&action={order_sudo._get_portal_return_action().id}' \
                      f'&view_type=form'
        values = {
            'sale_order': order_sudo,
            'message': message,
            'report_type': 'html',
            'backend_url': backend_url,
            'res_company': order_sudo.company_id,  # Used to display correct company logo
        }

        # Payment values
        if order_sudo._has_to_be_paid(include_draft=True):
            values.update(self._get_payment_values(order_sudo))

        if order_sudo.state in ('draft', 'sent', 'cancel'):
            history_session_key = 'my_quotations_history'
        else:
            history_session_key = 'my_orders_history'

        values = self._get_page_view_values(
            order_sudo, access_token, values, history_session_key, False)
        if order_sudo.renewal_id:
            values['landing_route'] = '/my/renewal/invoice/%s' % (order_sudo.id)

        return request.render('kg_member_portal.sale_order_portal_template_kg', values)


    @http.route(['/my/orders/<int:order_id>/renewal_id'], type='http', auth="public", website=True)
    def portal_order_page_renewal(self, order_id, report_type=None, access_token=None, message=False, download=False, **kw):
        print('vishnuuuuuuuuuuuuuuuuuuuuuu')
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=order_sudo, report_type=report_type, report_ref='sale.action_report_pro_forma_invoice', download=download)

        if request.env.user.share and access_token:
            # If a public/portal user accesses the order with the access token
            # Log a note on the chatter.
            today = fields.Date.today().isoformat()
            session_obj_date = request.session.get('view_quote_%s' % order_sudo.id)
            if session_obj_date != today:
                # store the date as a string in the session to allow serialization
                request.session['view_quote_%s' % order_sudo.id] = today
                # The "Quotation viewed by customer" log note is an information
                # dedicated to the salesman and shouldn't be translated in the customer/website lgg
                context = {'lang': order_sudo.user_id.partner_id.lang or order_sudo.company_id.partner_id.lang}
                msg = _('Quotation viewed by customer %s', order_sudo.partner_id.name)
                del context
                _message_post_helper(
                    "sale.order",
                    order_sudo.id,
                    message=msg,
                    token=order_sudo.access_token,
                    message_type="notification",
                    subtype_xmlid="mail.mt_note",
                    partner_ids=order_sudo.user_id.sudo().partner_id.ids,
                )

        backend_url = f'/web#model={order_sudo._name}'\
                      f'&id={order_sudo.id}'\
                      f'&action={order_sudo._get_portal_return_action().id}'\
                      f'&view_type=form'
        values = {
            'sale_order': order_sudo,
            'message': message,
            'report_type': 'html',
            'backend_url': backend_url,
            'res_company': order_sudo.company_id,  # Used to display correct company logo
        }

        # Payment values
        if order_sudo._has_to_be_paid(include_draft=True):
            values.update(self._get_payment_values(order_sudo))

        if order_sudo.state in ('draft', 'sent', 'cancel'):
            history_session_key = 'my_quotations_history'
        else:
            history_session_key = 'my_orders_history'

        values = self._get_page_view_values(
            order_sudo, access_token, values, history_session_key, False)
        values['renewal']=True

        html = self._show_report(model=order_sudo, report_type='html',
                             report_ref='sale.action_report_pro_forma_invoice', download=download)


        values['pro_forma']=html
        values['landing_route']='/my/renewal/invoice/%s'%(order_sudo.id)
        print(values,'valueeessssssssss')

        return request.render('kg_member_portal.sale_order_portal_template_kg', values)


    @http.route(['/my/renewal/invoice/<int:order_id>'], type='http', auth="public", website=True)
    def portal_payment_page_renewal(self, order_id, **kw):
        sale = request.env['sale.order'].browse(order_id)
        invoice = sale.invoice_ids
        if invoice:
            return request.redirect("/my/invoices/%s"%(invoice.id))
        else:
            return request.redirect('my/orders/%s?access_token=%s'%(order_id,sale.access_token))

    @http.route(['/my/orders/<int:order_id>/accept'], type='json', auth="public", website=True)
    def portal_quote_accept(self, order_id, access_token=None, name=None, signature=None):
        # get from query string if not on json param
        access_token = access_token or request.httprequest.args.get('access_token')
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return {'error': _('Invalid order.')}

        if not order_sudo._has_to_be_signed(include_draft=True):
            return {'error': _('The order is not in a state requiring customer signature.')}
        if not signature:
            return {'error': _('Signature is missing.')}

        try:
            order_sudo.write({
                'signed_by': name,
                'signed_on': fields.Datetime.now(),
                'signature': signature,
            })
            request.env.cr.commit()
        except (TypeError, binascii.Error) as e:
            return {'error': _('Invalid signature data.')}

        if not order_sudo._has_to_be_paid():
            order_sudo.action_confirm()
            order_sudo._send_order_confirmation_mail()

        pdf = request.env['ir.actions.report'].sudo()._render_qweb_pdf('sale.action_report_saleorder', [order_sudo.id])[
            0]

        _message_post_helper(
            'sale.order',
            order_sudo.id,
            _('Order signed by %s', name),
            attachments=[('%s.pdf' % order_sudo.name, pdf)],
            token=access_token,
        )

        query_string = '&message=sign_ok'
        if order_sudo._has_to_be_paid(True):
            query_string += '#allow_payment=yes'
        return {
            'force_refresh': True,
            'redirect_url': order_sudo.get_portal_url(query_string=query_string),
        }

    @http.route('/my/orders/<int:order_id>/transaction', type='json', auth='public')
    def portal_order_transaction(self, order_id, access_token, **kwargs):
        """ Create a draft transaction and return its processing values.

        :param int order_id: The sales order to pay, as a `sale.order` id
        :param str access_token: The access token used to authenticate the request
        :param dict kwargs: Locally unused data passed to `_create_transaction`
        :return: The mandatory values for the processing of the transaction
        :rtype: dict
        :raise: ValidationError if the invoice id or the access token is invalid
        """
        try:
            self._document_check_access('sale.order', order_id, access_token)
        except MissingError as error:
            raise error
        except AccessError:
            raise ValidationError(_("The access token is invalid."))

        kwargs.update({
            'reference_prefix': None,
            'sale_order_id': order_id,
        })
        kwargs.pop('custom_create_values', None)
        sale = request.env['sale.order'].sudo().browse(order_id)

        reference_prefix = sale.name

        transaction = request.env['payment.transaction'].sudo().search([
            '|',
            ('reference', '=', reference_prefix),
            ('reference', 'ilike', reference_prefix + '-'),
            ('state', '!=', 'cancel'),
        ])
        transaction_done = request.env['payment.transaction'].sudo().search([
            '|',
            ('reference', '=', reference_prefix),
            ('reference', 'ilike', reference_prefix + '-'),
            ('state', '=', 'done'),

        ])

        if transaction_done:
            raise UserError('One payment has already been made. ')

        elif transaction:
            for rec in transaction:
                rec.sudo().check_ccavenue_status_check()
                sale.is_portal = True
                if rec.state == 'done':

                    request.env.cr.commit()
                    raise UserError('One payment has already been made.')

                elif rec.state == 'pending':
                    request.env.cr.commit()
                    raise UserError('A payment has already been made and is currently being processed. Please hold on.')
                elif rec.state == 'cancel':
                    tx_sudo = self._create_transaction(
                        custom_create_values={'sale_order_ids': [Command.set([order_id])]}, **kwargs,
                    )
                    return tx_sudo._get_processing_values()
                elif rec.state == 'draft':
                    return rec._get_processing_values()
        else:
            sale.is_portal = True
            tx_sudo = self._create_transaction(
                custom_create_values={'sale_order_ids': [Command.set([order_id])]}, **kwargs,
            )

            return tx_sudo._get_processing_values()
