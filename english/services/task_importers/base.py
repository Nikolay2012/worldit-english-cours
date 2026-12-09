"""
Базовый импортёр заданий курса английского из csv файла

Здесь находится общая часть импорта, одинаковая для всех типов заданий:
-Получение задания и проверка, что оно существует и ещё пустое - метод ._get_empty_task()
-Чтение файла и проверка его формата, размера и кодировки - метод ._read_text()
-Парсинг csv по рядкам - метод ._parse_csv()

Конкретный импортёр (WordImporter для "Слова", SentenceImporter для "Речення")
наследует этот класс и сам указывает:
-свои столбцы (COLUMNS, REQUIRED_COLUMNS)
-проверку и разбор одного ряда - метод ._parse_row(row, line)
-запись шагов задания в БД
Какой импортёр нужен заданию, определяет реестр импортёров по type.code задания

Использование (из конкретного импортёра):
task, rows = super().import_file(task_id, file, extra_files)
-task - задание (EnglishTask)
-rows - список разобранных рядков (то, что вернул ._parse_row() для каждого ряда)
-extra_files - дополнительные файлы импорта (например, «Слова для речень» у "Речення"),
базовый класс их не обрабатывает, только передаёт дальше

Задание - метод ._get_empty_task():
-ищется только среди заданий курсов английского (у курса есть запись EnglishCourse)
-в задании ещё не должно быть шагов: загрузить csv повторно можно только после «Видалити список»

Файл - метод ._read_text():
-расширение .csv
-размер больше 0 и не больше MAX_CSV_SIZE (1 МБ)
-кодировка UTF-8, BOM-метка в начале файла (её добавляет Excel) убирается

Парсинг - метод ._parse_csv():
-первый ряд - заголовки, он пропускается
(названия столбцов берутся из COLUMNS конкретного импортёра, а не из файла)
-каждый следующий ряд разбирается методом ._parse_row() с номером ряда в файле,
чтобы в ошибке можно было указать, в каком ряду проблема
-в файле должен быть хотя бы один ряд, кроме заголовков

Из ошибок, могут подниматься:
-NotFoundError - задание не найдено или не из курса английского
-ConflictError - в задании уже есть шаги
-ValidationError - не .csv, неверный размер, не UTF-8, пустой файл,
повреждённый csv или ошибки в рядах (из ._parse_row())
"""

import csv
import io

from django.core.files.uploadedfile import UploadedFile

from django.conf import settings
from english.models.english_task import EnglishTask
from english.services.exceptions import NotFoundError, ConflictError, ValidationError

class BaseEnglishTaskImporter:
    # Макс. поддерживаемый размер csv - мегабайт
    # во избежание загрузки больших файлов, которые, очевидно, 
    # таблицами для курса английского являтся не будут
    MAX_CSV_SIZE = 1 * 1024 * 1024
    
    def import_file(
            self, 
            task_id: int, 
            file: UploadedFile,
            extra_files: dict | None = None
        ) -> list[dict[str, str]]:
        
        task = self._get_empty_task(task_id=task_id)
        rows = self._parse_csv(file=file)
        
        return (task, rows)
    
    # Получение задания, 
    # в том числе проверка на то, существует ли оно
    def _get_empty_task(self, task_id: int) -> EnglishTask:
        
        # Задание
        task: EnglishTask = EnglishTask.objects.filter(
            pk=task_id,
            lesson__module__course__english__isnull=False
        ).first()
        
        if task is None:
            raise NotFoundError("Завдання не вказане в жодному уроці")
        
        if task.steps.exists():
            raise ConflictError("Завдання вже має завантажені кроки")
        
        return task
    
    def _parse_csv(self, file: UploadedFile) -> list[dict[str, str]]:
        """
        Ключевой метод, выполняющий парсинг csv со словами
        
        Может поднимать (raise) ValidationError (импортированный из english/services/exceptions.py),
        при возникновении ошибок с чтением файла или при невалидном контенте файла
        """
        
        text = self._read_text(file=file)
        
        reader = csv.reader(text)
        
        try:
            # Пропускает заголовки
            # Будут указаны собственные на основе self.COLUMNS
            next(reader)
        except StopIteration:
            raise ValidationError("Файл порожній")
        
        # Отбираем и парсим все рядки csv, 
        # в соответствии с дальнейшим форматом записи в БД
        rows = []
        
        try:
            for row in reader:
                # по причине передачи reader.line_num, указал в самом методе - .parse_row()
                rows.append(
                    self._parse_row(row, reader.line_num)
                )
        except csv.Error as error:
            raise ValidationError(f"Рядок {reader.line_num}: пошкоджений CSV") from error
        
        if not rows:
            raise ValidationError("У файлі немає жодного слова")
        
        return rows
    
    
    def _read_text(self, file: UploadedFile) -> io.StringIO:
        """
        Метод, возвращающий строку для работы csv.reader
        csv.reader не в состоянии работать с байтами, 
        потому необходимо давать ему на входе рядок
        """
        
        if not file.name.lower().endswith(".csv"):
            raise ValidationError("Очікується файл формату .csv")
        
        if file.size == 0 or file.size > self.MAX_CSV_SIZE:
            raise ValidationError("Некоректний розмір файлу")
        
        try:
            # В кодировке добавляем «-sig», для удаления BOM-метки
            # Да бы после парсинга,
            # метка не представляла угрозы для валидности полученных данных
            # Стоить отметить, что в обычном UTF-8 метка BOM не встречается. 
            # Ведь она свойственна для других кодировок, например - UTF-16
            # Но Excel, при импорте, она указывается даже в UTF-8
            return io.StringIO(file.read().decode("utf-8-sig"))
        except UnicodeDecodeError as error:
            raise ValidationError("Файл має бути у кодуванні UTF-8") from error
