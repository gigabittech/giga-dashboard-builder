# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class GigaDashboardTag(models.Model):
    _name = 'giga.dashboard.tag'
    _description = 'Dashboard Tag'
    _order = 'name'

    name = fields.Char(string='Tag Name', required=True, translate=True)
    color = fields.Integer(string='Color Index', default=0)
    dashboard_count = fields.Integer(
        string='Dashboards',
        compute='_compute_dashboard_count'
    )

    _sql_constraints = [
        ('name_uniq', 'unique(name)', 'Tag name must be unique.')
    ]

    def _compute_dashboard_count(self):
        for tag in self:
            tag.dashboard_count = self.env['giga.dashboard'].search_count(
                [('tag_ids', 'in', tag.id)]
            )
