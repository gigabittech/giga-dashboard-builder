# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    giga_dashboard_default_limit = fields.Integer(
        string='Default Widget Data Limit',
        default=10,
        config_parameter='giga_dashboard_builder.default_limit',
        help='Default number of data points to show per widget.',
    )
    giga_dashboard_enable_export = fields.Boolean(
        string='Enable Export Features',
        default=True,
        config_parameter='giga_dashboard_builder.enable_export',
        help='Allow users to export dashboards as PDF/PNG and widget data as CSV.',
    )
    giga_dashboard_enable_fullscreen = fields.Boolean(
        string='Enable Fullscreen Mode',
        default=True,
        config_parameter='giga_dashboard_builder.enable_fullscreen',
        help='Allow users to view dashboards in fullscreen presentation mode.',
    )
    giga_dashboard_auto_refresh = fields.Integer(
        string='Auto-Refresh Interval (seconds)',
        default=0,
        config_parameter='giga_dashboard_builder.auto_refresh',
        help='Set to 0 to disable. Otherwise, widgets refresh every N seconds.',
    )
