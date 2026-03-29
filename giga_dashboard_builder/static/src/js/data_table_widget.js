/** @odoo-module **/
/**
 * GigaDataTableWidget — Sortable, paginated data table OWL component.
 * Supports CSV export of visible data.
 */

import { Component, useState } from "@odoo/owl";

export class GigaDataTableWidget extends Component {
    static template = 'giga_dashboard.DataTableWidget';
    static props = {
        data: { type: [Object, null] },
        widgetId: { type: Number },
    };

    setup() {
        this.state = useState({
            sortCol: null,
            sortDir: 'asc',
            page: 0,
            perPage: 10,
        });
    }

    get columns() {
        return this.props.data?.columns || [];
    }

    get rows() {
        let rows = [...(this.props.data?.rows || [])];
        // Sort
        if (this.state.sortCol) {
            rows.sort((a, b) => {
                const av = a[this.state.sortCol] ?? '';
                const bv = b[this.state.sortCol] ?? '';
                const cmp = av < bv ? -1 : av > bv ? 1 : 0;
                return this.state.sortDir === 'asc' ? cmp : -cmp;
            });
        }
        // Paginate
        const start = this.state.page * this.state.perPage;
        return rows.slice(start, start + this.state.perPage);
    }

    get totalRows() { return this.props.data?.rows?.length || 0; }
    get pageCount() { return Math.ceil(this.totalRows / this.state.perPage); }

    get pageLabel() {
        const start = this.state.page * this.state.perPage + 1;
        const end   = Math.min(start + this.state.perPage - 1, this.totalRows);
        return `${start}–${end} of ${this.totalRows}`;
    }

    sortBy(colKey) {
        if (this.state.sortCol === colKey) {
            this.state.sortDir = this.state.sortDir === 'asc' ? 'desc' : 'asc';
        } else {
            this.state.sortCol = colKey;
            this.state.sortDir = 'asc';
        }
        this.state.page = 0;
    }

    prevPage() { if (this.state.page > 0) this.state.page--; }
    nextPage() { if (this.state.page < this.pageCount - 1) this.state.page++; }

    sortIcon(colKey) {
        if (this.state.sortCol !== colKey) return 'fa-sort';
        return this.state.sortDir === 'asc' ? 'fa-sort-asc' : 'fa-sort-desc';
    }

    formatCell(value, colType) {
        if (value === '' || value === null || value === undefined) return '—';
        if (colType === 'float' || colType === 'monetary') {
            const n = parseFloat(value);
            return isNaN(n) ? value : n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        }
        if (colType === 'integer') {
            const n = parseInt(value);
            return isNaN(n) ? value : n.toLocaleString();
        }
        return String(value);
    }

    exportCSV() {
        const cols = this.columns;
        const allRows = this.props.data?.rows || [];
        const header = cols.map(c => `"${c.label}"`).join(',');
        const lines = allRows.map(row =>
            cols.map(c => {
                const val = row[c.key] ?? '';
                return `"${String(val).replace(/"/g, '""')}"`;
            }).join(',')
        );
        const csv = [header, ...lines].join('\n');
        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
        const url  = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href     = url;
        link.download = `widget_${this.props.widgetId}.csv`;
        link.click();
        URL.revokeObjectURL(url);
    }
}
