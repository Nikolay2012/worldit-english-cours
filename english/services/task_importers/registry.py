"""
Реестр импортёров заданий из csv

Выбирает импортёр по коду типа задания (EnglishTask.type.code)
Используется эндпоинтом TaskImportEndpoint

Использование:
TaskImportersRegistry().get_task_importer(task_id).import_file(task_id, file, extra_files)

Подключённые импортёры (TASK_IMPORTERS):
-"words" - WordImporter
-"sentences" - SentenceImporter

Что делает метод .get_task_importer():
-Получает код типа задания по task_id одним запросом
(только задания курсов английского: у курса есть запись EnglishCourse)
-Находит класс импортёра для этого кода в TASK_IMPORTERS
-Возвращает новый объект импортёра

Сам реестр ничего не импортирует и не проверяет задание на пустоту:
это делает импортёр в .import_file()

Чтобы добавить импорт для нового типа задания,
достаточно добавить его импортёр в TASK_IMPORTERS по коду типа (EnglishTaskType.code)
Для типа без импортёра на странице задания показывается,
что тип ещё не настроен (ExceptTaskContentMixin)

Из ошибок, могут подниматься:
-NotFoundError - задание не найдено или не из курса английского
-ValidationError - для типа задания нет импортёра
"""

from english.models.english_task import EnglishTask
from english.services.exceptions import NotFoundError, ValidationError
from english.services.task_importers.base import BaseEnglishTaskImporter
from english.services.task_importers.sentence import SentenceImporter
from english.services.task_importers.word import WordImporter


class TaskImportersRegistry:
    def __init__(self):
        
        self.TASK_IMPORTERS = {
            "words": WordImporter,
            "sentences": SentenceImporter
        }
    
    def get_task_importer(
            self, 
            task_id: int
        ) -> BaseEnglishTaskImporter:
        
        task_type = EnglishTask.objects.filter(
            pk=task_id,
            lesson__module__course__english__isnull=False
        ).values_list("type__code", flat=True).first()
        
        if task_type is None:
            raise NotFoundError("Завдання не знайдено")
        
        importer_class = self.TASK_IMPORTERS.get(task_type)
        
        if importer_class is None:
            raise ValidationError(
                "Для цього типу завдання імпорт не підтримується"
            )
        
        return importer_class()
