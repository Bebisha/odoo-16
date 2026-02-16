from odoo import  models,fields,api,_


class InternalTransferWizard(models.TransientModel):
    _name = 'internal.transfer.wizard'
    _description = 'Request Type Wizard'

    source_location_id = fields.Many2one('stock.location',
                                         string='Source Location',
                                         help='Source location of requisition.')
    destination_location_id = fields.Many2one('stock.location',
                                              string="Destination Location",
                                              help='Destination location of requisition.')

    internal_transfer_id =fields.Many2one('material.request' , string='Internal Transfer Id')


    def create_internal_transfer(self):
        order_line = []
        if self.internal_transfer_id.request_type == 'internal_transfer':
            for line in self.internal_transfer_id.order_line_ids:
                int_transfer = (0, 0, {
                        'name': line.product_id.name,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.quantity,
                        'location_id': self.source_location_id.id,
                        'location_dest_id': self.destination_location_id.id,

                })
                order_line.append(int_transfer)
            print('order_line-------------', order_line)
            x = self.env['stock.picking'].create({
                'location_id': self.source_location_id.id,
                'location_dest_id': self.destination_location_id.id,
                # 'picking_type_id': self.internal_picking_id.id,
                'move_ids_without_package': order_line,
                'picking_type_id': self.env.ref('stock.picking_type_internal').id,
            })
            print('xxxxxxxx--------------------', x)

            self.internal_transfer_id.state = 'internal_transfer'


