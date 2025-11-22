"""
Utilities to export and import techniques in Excel
"""
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from django.http import HttpResponse
from django.contrib import messages
from .models import Technique
import io


def export_techniques_to_excel():
    """Export all techniques to a formatted Excel file"""
    # Obtener datos
    techniques = Technique.objects.all()
    
    # Crear DataFrame
    data = []
    for tech in techniques:
        data.append({
            'tech_id': tech.tech_id,
            'technique': tech.technique,
            'category': tech.category,
            'stage': tech.stage,
            'duration_hr': tech.duration_hr,
            'setup_hr': tech.setup_hr,
            'hotcell': tech.hotcell,
            'notes': tech.notes
        })
    
    df = pd.DataFrame(data)
    
    # Crear archivo Excel en memoria
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Hoja principal con datos
        df.to_excel(writer, sheet_name='Techniques', index=False)
        
        # Hoja con plantilla y ejemplos
        template_data = [
            ['tech_id', 'technique', 'category', 'stage', 'duration_hr', 'setup_hr', 'hotcell', 'notes'],
            ['example_1', 'Example Technique 1', 'Mechanical', '1. Initial Handling', 2.5, 0.5, True, 'Example description'],
            ['example_2', 'Example Technique 2', 'Microstructural', '2. Analysis', 1.0, 0.25, False, 'Another description'],
        ]
        
        template_df = pd.DataFrame(template_data[1:], columns=template_data[0])
        template_df.to_excel(writer, sheet_name='Template', index=False)
        
        # Sheet with valid categories and stages
        categories = ['Mechanical', 'Microstructural', 'Chemical', 'Initial', 'Metallography', 'Machining', 'Handling', 'Logistics']
        stages = ['1. Initial Handling', '2. Sectioning', '3. Metallographic Preparation', '4. Mechanical Testing', '5. Microstructural Analysis', '6. Closure and Management']
        
        valid_data = {
            'Valid Categories': categories,
            'Valid Stages': stages + [''] * (len(categories) - len(stages))
        }
        valid_df = pd.DataFrame(valid_data)
        valid_df.to_excel(writer, sheet_name='Valid Values', index=False)
        
        # Aplicar formato usando openpyxl directamente
        workbook = writer.book
        format_excel_file(workbook)
    
    output.seek(0)
    return output.getvalue()


def format_excel_file(workbook):
    """Aplica formato profesional al archivo Excel"""
    # Estilos
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Format techniques worksheet
    if 'Techniques' in workbook.sheetnames:
        ws = workbook['Techniques']
        
        # Formatear encabezados
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Aplicar bordes a todas las celdas con datos
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
            for cell in row:
                cell.border = border
                if cell.row > 1:  # No encabezados
                    cell.alignment = Alignment(vertical='top', wrap_text=True)
        
        # Ajustar ancho de columnas
        column_widths = {
            'A': 15,  # tech_id
            'B': 40,  # technique
            'C': 15,  # category
            'D': 25,  # stage
            'E': 12,  # duration_hr
            'F': 10,  # setup_hr
            'G': 10,  # hotcell
            'H': 50   # notes
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width


def import_techniques_from_excel(file):
    """Import techniques from an Excel file"""
    try:
        # Leer archivo Excel
        df = pd.read_excel(file, sheet_name='Techniques')
        
        # Validar columnas requeridas
        required_columns = ['tech_id', 'technique', 'category', 'stage', 'duration_hr', 'setup_hr', 'hotcell']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise ValueError(f"Faltan columnas requeridas: {missing_columns}")
        
        # Procesar datos
        created_count = 0
        updated_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Validar datos
                if pd.isna(row['tech_id']) or pd.isna(row['technique']):
                    errors.append(f"Fila {index + 2}: tech_id y technique son obligatorios")
                    continue
                
                # Convertir hotcell a booleano
                hotcell = bool(row['hotcell']) if not pd.isna(row['hotcell']) else False
                
                # Create or update technique
                technique, created = Technique.objects.get_or_create(
                    tech_id=str(row['tech_id']).strip(),
                    defaults={
                        'technique': str(row['technique']).strip(),
                        'category': str(row['category']).strip() if not pd.isna(row['category']) else 'Initial',
                        'stage': str(row['stage']).strip() if not pd.isna(row['stage']) else '1. Manejo inicial',
                        'duration_hr': float(row['duration_hr']) if not pd.isna(row['duration_hr']) else 1.0,
                        'setup_hr': float(row['setup_hr']) if not pd.isna(row['setup_hr']) else 0.0,
                        'hotcell': hotcell,
                        'notes': str(row['notes']).strip() if not pd.isna(row['notes']) else ''
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update existing technique
                    technique.technique = str(row['technique']).strip()
                    technique.category = str(row['category']).strip() if not pd.isna(row['category']) else technique.category
                    technique.stage = str(row['stage']).strip() if not pd.isna(row['stage']) else technique.stage
                    technique.duration_hr = float(row['duration_hr']) if not pd.isna(row['duration_hr']) else technique.duration_hr
                    technique.setup_hr = float(row['setup_hr']) if not pd.isna(row['setup_hr']) else technique.setup_hr
                    technique.hotcell = hotcell
                    technique.notes = str(row['notes']).strip() if not pd.isna(row['notes']) else technique.notes
                    technique.save()
                    updated_count += 1
                    
            except Exception as e:
                errors.append(f"Fila {index + 2}: {str(e)}")
        
        return {
            'success': True,
            'created': created_count,
            'updated': updated_count,
            'errors': errors
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'created': 0,
            'updated': 0,
            'errors': []
        }


def create_excel_response(data, filename):
    """Crea una respuesta HTTP con archivo Excel"""
    response = HttpResponse(
        data,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
