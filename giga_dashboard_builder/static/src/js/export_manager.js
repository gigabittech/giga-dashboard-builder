/** @odoo-module **/
/**
 * ExportManager — Handles PDF, PNG, and dashboard-level export.
 * Libraries (html2canvas, jsPDF) are loaded lazily on first use.
 */

export class ExportManager {

    async exportPDF(dashboardEl, filename = 'dashboard') {
        const [html2canvas, { jsPDF }] = await Promise.all([
            this._loadHtml2Canvas(),
            this._loadJsPDF(),
        ]);

        try {
            const canvas = await html2canvas(dashboardEl, {
                scale: 2,
                useCORS: true,
                logging: false,
                backgroundColor: getComputedStyle(document.documentElement)
                    .getPropertyValue('--giga-bg').trim() || '#F1F5F9',
                ignoreElements: el =>
                    el.classList.contains('giga-widget__resize') ||
                    el.classList.contains('giga-widget__actions'),
            });

            const imgData = canvas.toDataURL('image/png', 1.0);
            const pw = canvas.width;
            const ph = canvas.height;

            // Landscape A4 at 2x scaling
            const pdf = new jsPDF({
                orientation: pw > ph ? 'landscape' : 'portrait',
                unit: 'px',
                format: [pw / 2, ph / 2],
            });
            pdf.addImage(imgData, 'PNG', 0, 0, pw / 2, ph / 2);
            pdf.save(`${filename}.pdf`);
            return true;
        } catch (e) {
            console.error('PDF export failed:', e);
            return false;
        }
    }

    async exportPNG(dashboardEl, filename = 'dashboard') {
        const html2canvas = await this._loadHtml2Canvas();
        try {
            const canvas = await html2canvas(dashboardEl, {
                scale: 2,
                useCORS: true,
                logging: false,
                ignoreElements: el =>
                    el.classList.contains('giga-widget__resize') ||
                    el.classList.contains('giga-widget__actions'),
            });
            const link = document.createElement('a');
            link.download = `${filename}.png`;
            link.href = canvas.toDataURL('image/png', 1.0);
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            return true;
        } catch (e) {
            console.error('PNG export failed:', e);
            return false;
        }
    }

    exportWidgetCSV(tableData, filename = 'widget_data') {
        if (!tableData?.columns || !tableData?.rows) return;
        const cols = tableData.columns;
        const header = cols.map(c => `"${c.label}"`).join(',');
        const lines = tableData.rows.map(row =>
            cols.map(c => {
                const val = row[c.key] ?? '';
                return `"${String(val).replace(/"/g, '""')}"`;
            }).join(',')
        );
        const csv  = [header, ...lines].join('\n');
        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
        const url  = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href     = url;
        link.download = `${filename}.csv`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    }

    // =========================================================================
    // Lazy Library Loaders
    // =========================================================================

    _loadHtml2Canvas() {
        if (window.html2canvas) return Promise.resolve(window.html2canvas);
        return new Promise((resolve, reject) => {
            const script = document.createElement('script');
            script.src = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';
            script.onload  = () => resolve(window.html2canvas);
            script.onerror = reject;
            document.head.appendChild(script);
        });
    }

    _loadJsPDF() {
        if (window.jspdf) return Promise.resolve(window.jspdf);
        return new Promise((resolve, reject) => {
            const script = document.createElement('script');
            script.src = 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js';
            script.onload  = () => resolve(window.jspdf);
            script.onerror = reject;
            document.head.appendChild(script);
        });
    }
}
