"""
Export service for generating PDF and Excel reports.
"""
import io
from datetime import date
from typing import List, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


class ExportService:
    """Service for exporting data to various formats."""
    
    @staticmethod
    def export_weekly_report_to_pdf(report_data: Dict[str, Any]) -> bytes:
        """Export weekly report to PDF."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5*inch, bottomMargin=0.5*inch)
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=10,
            spaceBefore=15,
        )
        body_style = styles['BodyText']
        
        elements = []
        
        # Title
        elements.append(Paragraph(report_data.get('title', 'Weekly Report'), title_style))
        elements.append(Spacer(1, 12))
        
        # Time Statistics
        elements.append(Paragraph('Work Time Distribution', heading_style))
        time_stats = report_data.get('auto_content', {}).get('time_stats', {})
        if time_stats:
            elements.append(Paragraph(f"Total Hours: {time_stats.get('total_hours', 0)}h", body_style))
            
            by_project = time_stats.get('by_project', {})
            if by_project:
                table_data = [['Project', 'Hours']]
                for project, hours in by_project.items():
                    table_data.append([project, f"{hours}h"])
                
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ]))
                elements.append(table)
        
        elements.append(Spacer(1, 12))
        
        # Completed Items
        elements.append(Paragraph('Completed', heading_style))
        completed = report_data.get('auto_content', {}).get('completed', [])
        for item in completed:
            elements.append(Paragraph(f"• {item.get('content', '')}", body_style))
        
        elements.append(Spacer(1, 12))
        
        # In Progress
        elements.append(Paragraph('In Progress', heading_style))
        in_progress = report_data.get('auto_content', {}).get('in_progress', [])
        for item in in_progress:
            elements.append(Paragraph(f"• {item.get('content', '')}", body_style))
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer.getvalue()
    
    @staticmethod
    def export_daily_logs_to_excel(logs: List[Dict[str, Any]], start_date: date, end_date: date) -> bytes:
        """Export daily logs to Excel."""
        wb = Workbook()
        ws = wb.active
        ws.title = "Daily Logs"
        
        # Styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Headers
        headers = ['Date', 'Content', 'Project', 'Status', 'Hours', 'Output', 'Tags']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = border
        
        # Data
        for row, log in enumerate(logs, 2):
            ws.cell(row=row, column=1, value=str(log.get('log_date', ''))).border = border
            ws.cell(row=row, column=2, value=log.get('content', '')).border = border
            ws.cell(row=row, column=3, value=log.get('project_name', '')).border = border
            ws.cell(row=row, column=4, value=log.get('status', '')).border = border
            ws.cell(row=row, column=5, value=log.get('time_spent', '')).border = border
            ws.cell(row=row, column=6, value=log.get('output', '')).border = border
            ws.cell(row=row, column=7, value=', '.join(log.get('tags', []))).border = border
        
        # Adjust column widths
        column_widths = [12, 50, 20, 12, 8, 30, 20]
        for col, width in enumerate(column_widths, 1):
            ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width
        
        # Save to buffer
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()
    
    @staticmethod
    def export_time_stats_to_excel(stats: Dict[str, Any], period: str) -> bytes:
        """Export time statistics to Excel."""
        wb = Workbook()
        
        # Summary sheet
        ws_summary = wb.active
        ws_summary.title = "Summary"
        
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        
        ws_summary.cell(row=1, column=1, value="Period").font = header_font
        ws_summary.cell(row=1, column=1).fill = header_fill
        ws_summary.cell(row=1, column=2, value=period)
        
        ws_summary.cell(row=2, column=1, value="Total Hours").font = header_font
        ws_summary.cell(row=2, column=1).fill = header_fill
        ws_summary.cell(row=2, column=2, value=stats.get('total_hours', 0))
        
        # By Project sheet
        ws_project = wb.create_sheet("By Project")
        ws_project.cell(row=1, column=1, value="Project").font = header_font
        ws_project.cell(row=1, column=1).fill = header_fill
        ws_project.cell(row=1, column=2, value="Hours").font = header_font
        ws_project.cell(row=1, column=2).fill = header_fill
        
        by_project = stats.get('by_project', {})
        for row, (project, hours) in enumerate(by_project.items(), 2):
            ws_project.cell(row=row, column=1, value=project)
            ws_project.cell(row=row, column=2, value=hours)
        
        # By Tag sheet
        ws_tag = wb.create_sheet("By Tag")
        ws_tag.cell(row=1, column=1, value="Tag").font = header_font
        ws_tag.cell(row=1, column=1).fill = header_fill
        ws_tag.cell(row=1, column=2, value="Hours").font = header_font
        ws_tag.cell(row=1, column=2).fill = header_fill
        
        by_tag = stats.get('by_tag', {})
        for row, (tag, hours) in enumerate(by_tag.items(), 2):
            ws_tag.cell(row=row, column=1, value=tag)
            ws_tag.cell(row=row, column=2, value=hours)
        
        # Save to buffer
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()


export_service = ExportService()

