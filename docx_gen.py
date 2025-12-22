import io
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from database.db import School_class

def create_schedule_docx(classes: list[School_class]):
    doc = Document()

    # Устанавливаем альбомную ориентацию, если классов много
    section = doc.sections[0]
    new_width, new_height = section.page_height, section.page_width
    section.page_width = new_width
    section.page_height = new_height

    # Заголовок
    title = doc.add_heading('Расписание занятий МОБУ "Лицей"', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Определяем размеры таблицы:
    # Строк: 9 (Заголовок + 8 уроков)
    # Столбцов: len(classes) + 1 (Колонка "Урок" + по колонке на каждый класс)
    num_rows = 9
    num_cols = len(classes) + 1
    
    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.style = 'Table Grid'

    # 1. ЗАПОЛНЯЕМ ШАПКУ (Первая строка - Названия классов)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Урок' # Левый верхний угол
    
    for i, sc_class in enumerate(classes):
        hdr_cells[i + 1].text = str(sc_class.name)

    # Список полей модели для удобного перебора в цикле
    lesson_attributes = [
        "first_lesson", "second_lesson", "third_lesson", "fourth_lesson",
        "fifth_lesson", "sixth_lesson", "seventh_lesson", "eighth_lesson"
    ]

    # 2. ЗАПОЛНЯЕМ СТРОКИ УРОКОВ (с 1 по 8)
    for lesson_idx in range(8):
        row_cells = table.rows[lesson_idx + 1].cells
        
        # Первая ячейка в строке - номер урока
        row_cells[0].text = str(lesson_idx + 1)
        
        # Заполняем уроки для каждого класса в этой строке
        attr_name = lesson_attributes[lesson_idx]
        for class_idx, sc_class in enumerate(classes):
            # Получаем значение урока по имени атрибута
            lesson_name = getattr(sc_class, attr_name)
            row_cells[class_idx + 1].text = str(lesson_name) if lesson_name else ""

    # 3. СТИЛИЗАЦИЯ (Жирный шрифт для шапки и первой колонки)
    for i, row in enumerate(table.rows):
        for j, cell in enumerate(row.cells):
            # Делаем жирным первую строку и первую колонку
            if i == 0 or j == 0:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.bold = True
            
            # Выравнивание текста по центру
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Сохранение в буфер
    file_stream = io.BytesIO()
    doc.save(file_stream)
    file_stream.seek(0)
    
    return file_stream