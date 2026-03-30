# -*- coding: utf-8 -*-
import json
import logging
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessError, ValidationError

_logger = logging.getLogger(__name__)


class GigaDashboardController(http.Controller):
    """JSON-RPC endpoints for the Giga Dashboard Builder frontend."""

    # =========================================================================
    # Widget Data
    # =========================================================================

    @http.route(
        '/giga_dashboard/widget_data',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_widget_data(self, widget_id, date_from=None, date_to=None, **kwargs):
        """
        Fetch rendered data for a single widget.
        Called per-widget from the OWL canvas on mount and on date filter change.
        """
        try:
            widget = request.env['giga.dashboard.widget'].browse(int(widget_id))
            if not widget.exists():
                return {'error': 'not_found', 'message': 'Widget not found', 'widget_id': widget_id}
            return widget.get_widget_data(date_from=date_from, date_to=date_to)
        except AccessError as e:
            return {'error': 'access_denied', 'message': str(e), 'widget_id': widget_id}
        except Exception as e:
            _logger.error('widget_data error for widget %s: %s', widget_id, e, exc_info=True)
            return {'error': 'server_error', 'message': str(e), 'widget_id': widget_id}

    @http.route(
        '/giga_dashboard/batch_widget_data',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_batch_widget_data(self, widget_ids, date_from=None, date_to=None, **kwargs):
        """
        Fetch data for multiple widgets in a single HTTP call.
        Called on dashboard load to minimise round-trips.
        Returns dict keyed by widget_id.
        """
        results = {}
        for wid in widget_ids:
            try:
                widget = request.env['giga.dashboard.widget'].browse(int(wid))
                if widget.exists():
                    results[str(wid)] = widget.get_widget_data(
                        date_from=date_from, date_to=date_to
                    )
                else:
                    results[str(wid)] = {'error': 'not_found', 'widget_id': wid}
            except Exception as e:
                results[str(wid)] = {'error': 'server_error', 'message': str(e)}
        return results

    # =========================================================================
    # Dashboard Layout
    # =========================================================================

    @http.route(
        '/giga_dashboard/save_layout',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def save_layout(self, dashboard_id, layout_json, **kwargs):
        """
        Persist the drag-drop grid layout.
        Called debounced from the frontend (2s after last change).
        """
        try:
            dashboard = request.env['giga.dashboard'].browse(int(dashboard_id))
            if not dashboard.exists():
                return {'success': False, 'error': 'Dashboard not found'}
            dashboard.save_layout(layout_json)
            return {'success': True}
        except AccessError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            _logger.error('save_layout error: %s', e, exc_info=True)
            return {'success': False, 'error': str(e)}

    @http.route(
        '/giga_dashboard/load_dashboard',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def load_dashboard(self, dashboard_id, **kwargs):
        """
        Load all dashboard data (widgets + layout) in one call.
        Called by the OWL canvas on initial mount.
        """
        try:
            dashboard = request.env['giga.dashboard'].browse(int(dashboard_id))
            if not dashboard.exists():
                return {'error': 'not_found'}

            widgets_data = []
            for widget in dashboard.widget_ids:
                widgets_data.append({
                    'id': widget.id,
                    'name': widget.name,
                    'widget_type': widget.widget_type,
                    'color_scheme': widget.color_scheme,
                    'icon': widget.icon,
                    'notes': widget.notes or '',
                    'override_date_filter': widget.override_date_filter,
                    'date_filter_preset': widget.date_filter_preset,
                    'use_thresholds': widget.use_thresholds,
                    'threshold_good': widget.threshold_good,
                    'threshold_warning': widget.threshold_warning,
                    'model_name': widget.model_name,
                    'model_label': widget.model_id.name if widget.model_id else '',
                    'show_trend': widget.show_trend,
                    'limit': widget.limit,
                })

            return {
                'id': dashboard.id,
                'name': dashboard.name,
                'is_template': dashboard.is_template,
                'layout': dashboard.get_layout_data(),
                'widgets': widgets_data,
                'share_type': dashboard.share_type,
            }
        except AccessError as e:
            return {'error': 'access_denied', 'message': str(e)}
        except Exception as e:
            _logger.error('load_dashboard error: %s', e, exc_info=True)
            return {'error': 'server_error', 'message': str(e)}

    # =========================================================================
    # Model & Field Discovery (for Widget Wizard)
    # =========================================================================

    @http.route(
        '/giga_dashboard/available_models',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_available_models(self, search='', **kwargs):
        """Return Odoo models the current user has read access to."""
        return request.env['giga.dashboard.widget'].get_available_models(search=search)

    @http.route(
        '/giga_dashboard/model_fields',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_model_fields(self, model_name, field_types=None, **kwargs):
        """Return fields of the given model, optionally filtered by ttype."""
        return request.env['giga.dashboard.widget'].get_model_fields(
            model_name=model_name,
            field_types=field_types,
        )

    # =========================================================================
    # Dashboard List (for Fullscreen Cycle)
    # =========================================================================

    @http.route(
        '/giga_dashboard/my_dashboards',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_my_dashboards(self, **kwargs):
        """Return all dashboards accessible to the current user."""
        dashboards = request.env['giga.dashboard'].get_accessible_dashboards()
        return [
            {
                'id': d.id,
                'name': d.name,
                'is_template': d.is_template,
                'is_default': d.is_default,
                'widget_count': d.widget_count,
                'share_type': d.share_type,
                'color': d.color,
                'tag_names': [t.name for t in d.tag_ids],
            }
            for d in dashboards
        ]

    # =========================================================================
    # Widget CRUD (from canvas)
    # =========================================================================

    @http.route(
        '/giga_dashboard/create_widget',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def create_widget(self, dashboard_id, widget_vals, **kwargs):
        """Create a new widget from the wizard and return its ID + initial position."""
        try:
            dashboard = request.env['giga.dashboard'].browse(int(dashboard_id))
            if not dashboard.exists():
                return {'error': 'Dashboard not found'}
            if dashboard.is_template:
                return {'error': 'Cannot add widgets to a template. Duplicate it first.'}

            widget_vals['dashboard_id'] = dashboard.id
            widget = request.env['giga.dashboard.widget'].create(widget_vals)
            return {'success': True, 'widget_id': widget.id}
        except Exception as e:
            _logger.error('create_widget error: %s', e, exc_info=True)
            return {'error': str(e)}

    @http.route(
        '/giga_dashboard/delete_widget',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def delete_widget(self, widget_id, **kwargs):
        """Delete a widget from the dashboard."""
        try:
            widget = request.env['giga.dashboard.widget'].browse(int(widget_id))
            if widget.exists():
                widget.unlink()
            return {'success': True}
        except Exception as e:
            return {'error': str(e)}

    @http.route(
        '/giga_dashboard/update_widget',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def update_widget(self, widget_id, widget_vals, **kwargs):
        """Update widget settings (called from widget settings panel)."""
        try:
            widget = request.env['giga.dashboard.widget'].browse(int(widget_id))
            if not widget.exists():
                return {'error': 'Widget not found'}
            # Remove protected fields
            safe_vals = {
                k: v for k, v in widget_vals.items()
                if k not in ('id', 'dashboard_id', 'create_uid', 'write_uid')
            }
            widget.write(safe_vals)
            return {'success': True}
        except Exception as e:
            return {'error': str(e)}

    @http.route(
        '/giga_dashboard/duplicate_widget',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def duplicate_widget(self, widget_id, **kwargs):
        """Duplicate a widget within the same dashboard."""
        try:
            widget = request.env['giga.dashboard.widget'].browse(int(widget_id))
            if not widget.exists():
                return {'error': 'Widget not found'}
            new_widget = widget.copy({'name': widget.name + ' (Copy)'})
            return {'success': True, 'widget_id': new_widget.id}
        except Exception as e:
            return {'error': str(e)}

    # =========================================================================
    # Settings
    # =========================================================================

    @http.route(
        '/giga_dashboard/settings',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
    )
    def get_settings(self, **kwargs):
        """Return relevant config parameters for the frontend."""
        ICP = request.env['ir.config_parameter'].sudo()
        return {
            'default_limit': int(ICP.get_param('giga_dashboard_builder.default_limit', 10)),
            'enable_export': ICP.get_param('giga_dashboard_builder.enable_export', 'True') == 'True',
            'enable_fullscreen': ICP.get_param('giga_dashboard_builder.enable_fullscreen', 'True') == 'True',
            'auto_refresh': int(ICP.get_param('giga_dashboard_builder.auto_refresh', 0)),
        }
