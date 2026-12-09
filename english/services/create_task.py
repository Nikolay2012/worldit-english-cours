"""
Сервис создания задания курса английского

Вызывается из EnglishTaskCreateEndpoint после проверки данных формой EnglishTaskCreateForm
(модалка «Додати завдання» на странице модуля)

Принимает уже проверенные данные:
-lesson - урок, в который добавляется задание
-task_type - тип задания (EnglishTaskType)
-name - название задания
-block - блок урока: "lesson" (основной урок) или "homework" (домашняя практика)

Что делает:
-создаёт пустое задание без шагов
-ставит его последним в выбранном блоке урока: order = максимальный order в блоке + 1
(в каждом блоке отсчёт свой, первое задание блока получает order = 1)
-в расчёт order попадают и архивные задания (is_active = False),
так как их номера тоже заняты и учитываются ограничением unique_english_task_order_in_block

Доступность:
-задание создаётся доступным (is_available = True, значение по умолчанию модели)
-студент всё равно не откроет его, пока у задания нет шагов (EnglishTaskService.can_access)

Защита от одновременных запросов:
-создание выполняется в транзакции
-урок блокируется через select_for_update до конца транзакции
-второй запрос на тот же урок ждёт завершения первого и получает следующий order,
поэтому два задания не получат одинаковый номер в одном блоке

Возвращает созданное задание (EnglishTask)
"""

from django.db import transaction
from django.db.models.aggregates import Max

from courses.models import Lesson
from english.models.english_task import EnglishTask
from english.models.english_task_type import EnglishTaskType


class CreateTaskService:
    
    def create(
            self, 
            lesson: Lesson, 
            task_type: EnglishTaskType, 
            name: str, 
            block: str
        ):
        
        with transaction.atomic():
            
            lesson = Lesson.objects.select_for_update().get(
                pk=lesson.pk
            )
            
            return EnglishTask.objects.create(
                lesson=lesson,
                type=task_type,
                name=name,
                block=block,
                order=self._get_next_order(lesson, block)
            )
    
    def _get_next_order(
            self, 
            lesson: Lesson, 
            block: str
        ):
        
        last_order = EnglishTask.objects.filter(
            lesson=lesson, 
            block=block
        ).aggregate(
            last_order=Max("order")
        )["last_order"]
        
        return (last_order or 0) + 1
