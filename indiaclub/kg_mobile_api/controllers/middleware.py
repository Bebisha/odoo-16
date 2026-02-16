from datetime import datetime, timedelta
from odoo import http
from odoo.http import request, Controller


class Home(Controller):

    @http.route('/', type='http', auth="none")
    def index(self, s_action=None, db=None, **kw):
        allowed_timeout_minutes = 15  # Replace with your allowed timeout in minutes.
        allowed_timeout = timedelta(minutes=allowed_timeout_minutes)

        last_activity_time = request.session.get('last_activity_time')
        if last_activity_time:
            last_activity_time = datetime.strptime(last_activity_time, '%Y-%m-%d %H:%M:%S')
            time_elapsed = datetime.now() - last_activity_time
            if time_elapsed > allowed_timeout:
                # Set a warning message to be displayed to the user.
                request.session[
                    'warning_message'] = 'Your session has timed out due to inactivity. Please log in again.'

                # Log out the user's session.
                request.session.logout()

        # Update the last_activity_time with the current time for each request.
        request.session['last_activity_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Continue processing the request.
        return super(Home, self).index(**kw)
