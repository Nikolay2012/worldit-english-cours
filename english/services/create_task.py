"""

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
        
        print(lesson, task_type, name, block)
        
        with transaction.atomic():
            
            lesson = Lesson.objects.select_for_update().get(
                pk=lesson.pk
            )
            
            return EnglishTask.objects.create(
                lesson=lesson,
                type=task_type,
                name=name,
                block=block,
                order=self._get_next_order(lesson, block),
                is_available=False,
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
