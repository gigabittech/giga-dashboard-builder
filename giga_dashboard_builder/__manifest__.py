# -*- coding: utf-8 -*-
{
    'name': 'Giga Dashboard Builder',
    'version': '19.0.1.0.0',
    'category': 'Productivity',
    'summary': 'Beautiful drag-and-drop KPI dashboards for any Odoo module',
    'description': """
Giga Dashboard Builder
======================
Beautiful drag-and-drop KPI dashboards for any Odoo module.
8 chart types, pre-built templates, date filters, and export —
at 1/4 the price of alternatives.

Key Features:
- 8 chart types: Bar, Line, Pie, Doughnut, Area, Counter, KPI Card, Data Table
- Drag-and-drop layout editor with resize support
- 5 pre-built dashboard templates (Sales, CRM, Inventory, Accounting, HR)
- Global date range filters with 11 presets + custom range
- Per-widget date override (unique feature)
- Conditional KPI color formatting (unique feature)
- PDF, PNG, and CSV export
- Fullscreen presentation mode with auto-cycle
- Widget creation wizard — first widget in under 60 seconds
- Cross-module dashboards from any Odoo model
- Multi-company support
- Works on Community and Enterprise
    """,
    'author': 'Gigaverse',
    'website': 'https://gigaverse.io',
    'license': 'OPL-1',
    'price': 149.00,
    'currency': 'USD',
    'support': 'support@gigaverse.io',

    'depends': ['base', 'web', 'mail', 'base_setup', 'sale', 'crm', 'stock', 'stock_account', 'account', 'hr', 'hr_holidays'],

    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/dashboard_views.xml',
        'views/dashboard_canvas_action.xml',
        'views/menu.xml',
        'views/widget_wizard_views.xml',
        'views/settings_views.xml',
        'data/template_sales.xml',
        'data/template_crm.xml',
        'data/template_inventory.xml',
        'data/template_accounting.xml',
        'data/template_hr.xml',
    ],

    'demo': [
        'data/demo_data.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'giga_dashboard_builder/static/src/lib/chart.min.js',
            'giga_dashboard_builder/static/src/css/dashboard.css',
            'giga_dashboard_builder/static/src/css/widget_types.css',
            'giga_dashboard_builder/static/src/css/wizard.css',
            'giga_dashboard_builder/static/src/css/animations.css',
            'giga_dashboard_builder/static/src/js/dashboard_store.js',
            'giga_dashboard_builder/static/src/js/drag_drop_grid.js',
            'giga_dashboard_builder/static/src/js/date_filter.js',
            'giga_dashboard_builder/static/src/js/chart_library.js',
            'giga_dashboard_builder/static/src/js/counter_widget.js',
            'giga_dashboard_builder/static/src/js/data_table_widget.js',
            'giga_dashboard_builder/static/src/js/widget_renderer.js',
            'giga_dashboard_builder/static/src/js/widget_wizard.js',
            'giga_dashboard_builder/static/src/js/export_manager.js',
            'giga_dashboard_builder/static/src/js/fullscreen_manager.js',
            'giga_dashboard_builder/static/src/js/dashboard_canvas.js',
            'giga_dashboard_builder/static/src/xml/dashboard_canvas.xml',
            'giga_dashboard_builder/static/src/xml/widget_templates.xml',
            'giga_dashboard_builder/static/src/xml/wizard_templates.xml',
            'giga_dashboard_builder/static/src/xml/date_filter.xml',
        ],
    },

    'images': ['static/description/banner.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
}
