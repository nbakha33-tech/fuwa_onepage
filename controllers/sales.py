from odoo import http

class FuwaSalesController(http.Controller):
    @http.route('/fuwa/api/ping', type='json', auth='user')
    def ping(self):
        return {'status': 'ok', 'owner': 'Bao Long'}
