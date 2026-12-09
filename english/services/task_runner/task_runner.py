"""
Ядро прохождения задания - TaskRunner

Используется эндпоинтами:
-NextStepEndpoint - следующий шаг (.get_next_step())
-AnswerEndpoint - ответ на шаг (.answer())
-WordsProgressEndpoint - панель «Список слів» (.get_words_progress())
-SentencesProgressEndpoint - панель «Список речень» / «Історія відповідей» (.get_sentences_progress())

Логика по типу задания вынесена в миксины:
-WordsTaskRunnerMixin - «Слова»: выбор слова из выборки по 6, список слов с прогрессом
-SentencesTaskRunnerMixin - «Речення»: выбор предложения без правильного ответа,
список предложений для панели
Общие методы для миксинов - в TaskRunnerBase (заглушки)

Создание - TaskRunner(task_id, user):
-task - активное задание (is_active = True) курса английского
(у курса есть запись EnglishCourse) - метод ._get_task()
-student - профиль студента пользователя (у персонала None)
-STAFF_TYPES = ["admin"] - типы персонала, у которых прогресс не записывается - метод ._is_staff()

Следующий шаг - метод .get_next_step(after_step_id):
-Персонал - метод ._get_staff_next_step():
    -без after_step_id - первый шаг по order
    -с after_step_id - следующий по order после него
    -процент - доля шагов до текущего - метод ._get_staff_progress(),
    если следующего шага нет - 100% и задание пройдено
-Студент - метод ._get_student_next_step():
    -метод выбора по коду типа задания (словарь next_step_methods)
    -"words" - ._get_student_words_next_step()
    -"sentences" - ._get_student_sentences_next_step()
    -для другого типа - ValidationError
-Данные шага собирает обработчик по виду шага (StepHandlerRegistry) - метод ._get_step_data():
    -персоналу - без seed, обработчик выдаёт шаг в базовом виде
    -студенту - seed = "<id студента>:<id шага>" и количество его правильных ответов на шаг
    (по ним QuestionHandler выбирает вид вопроса из плана)
-Возвращает {"step": {...} или None, "progress": {"percent", "is_completed"}}
step = None - задание пройдено

Ответ на шаг - метод .answer(step_id, data):
-Шаг ищется только среди шагов этого задания - метод ._get_task_step()
-Персонал - метод ._staff_answer():
    -только проверка обработчиком шага, без записи в БД
    -процент - доля шагов до текущего включительно
-Студент - метод ._student_answer():
    -проверка ответа обработчиком шага (.check())
    -в транзакции с блокировкой записи прогресса (select_for_update):
        -запись прогресса должна существовать, а шаг - совпадать с StudentProgress.current_step
        (защита от повторного ответа и ответа на устаревший шаг)
        -StudentAnswer и подробности ответа (.save_answer_details())
        -пересчёт прогресса - метод ._update_progress_record()
-Возвращает {"is_correct", "progress": {"percent", "is_completed"}}

Пересчёт прогресса студента - метод ._update_progress_record():
-answered_count - все ответы студента в задании
-correct_count - правильные ответы по шагам, по каждому шагу не больше required -
метод ._get_correct_by_step()
-required - правильных ответов на шаг по коду типа задания
(EnglishProgressService: "words" - 6, "sentences" - 1, остальные - 1)
-current_step сбрасывается в None
-задание завершено (status = "completed", completed_at), если correct_count >= шаги × required

Процент студента - метод ._get_student_progress():
-считает EnglishProgressService.get_task_percent() с учётом кода типа задания
-is_completed - есть шаги и статус "completed"

Запись прогресса студента (StudentProgress) создаётся при первом запросе шага
со статусом "in_progress" - метод ._get_progress_record()

Шаги задания загружаются по order вместе с данными «Слів»
(вопрос, категория, варианты ответа, картинки) - метод ._get_steps()

Из ошибок, могут подниматься:
-NotFoundError - задание не найдено или неактивно, шаг не найден в задании
-ValidationError - тип задания без прохождения, неактуальный шаг
(повторный ответ или нет записи прогресса), некорректный ответ (из обработчика шага)
"""

from django.db import transaction
from django.db.models import QuerySet
from django.db.models.aggregates import Count
from django.utils import timezone

from django.conf import settings
from english.models.english_task import EnglishTask
from english.models.english_task_step import EnglishTaskStep
from english.models.student_answer import StudentAnswer
from english.models.student_progress import StudentProgress
from english.services.exceptions import NotFoundError, ValidationError
from english.services.progress import EnglishProgressService
from english.services.step_handlers.registry import StepHandlerRegistry
from english.services.task_runner.mixins.words import WordsTaskRunnerMixin
from english.services.task_runner.mixins.sentences import SentencesTaskRunnerMixin
from users.models import CustomUser


class TaskRunner(
        WordsTaskRunnerMixin,
        SentencesTaskRunnerMixin
    ):
    
    def __init__(self, task_id: int, user: CustomUser):
        
        self.user = user
        self.task = self._get_task(task_id=task_id)
        self.student = getattr(self.user, "profile_student", None)
        
        #  типы персонала (админ)
        # отдельно вынесены, по причине отличной от студента логики записи прогресса 
        # (прогресс у них отсутствует)
        self.STAFF_TYPES = ["admin"]
    
    def get_next_step(
            self, 
            after_step_id: int | None = None
        ) -> dict:
        
        if self._is_staff():
            step, progress = self._get_staff_next_step(
                after_step_id=after_step_id)
        else:
            step, progress = self._get_student_next_step()
        
        return {
            "step": self._get_step_data(step=step) if step else None,
            "progress": progress
        }
    
    def answer(self, step_id: int, data: dict) -> dict:
        
        if self._is_staff():
            return self._staff_answer(
                step_id=step_id,
                data=data
            )
        else:
            return self._student_answer(
                step_id=step_id,
                data=data
            )
    
    def _staff_answer(self, step_id: int, data: dict) -> dict:
        
        steps = self._get_steps()
        step = self._get_task_step(
            steps=steps,
            step_id=step_id
        )
        
        handler = StepHandlerRegistry().get_handler(
            kind=step.kind
        )
        
        total_steps_count = steps.count()
        completed_steps_count = steps.filter(order__lte=step.order).count()
        
        return {
            "is_correct": handler.check(step=step, data=data),
            "progress": {
                "percent": round(completed_steps_count / total_steps_count * 100),
                "is_completed": completed_steps_count == total_steps_count
            }
        }
    
    def _student_answer(self, step_id: int, data: dict) -> dict:
        
        steps = self._get_steps()
        step = self._get_task_step(
            steps=steps,
            step_id=step_id
        )
        
        handler = StepHandlerRegistry().get_handler(
            kind=step.kind
        )
        
        is_correct = handler.check(step=step, data=data)
        steps_count = steps.count()
        
        with transaction.atomic():
            try:
                progress = StudentProgress.objects.select_for_update().get(
                    student=self.student,
                    task=self.task
                )
            except StudentProgress.DoesNotExist as error:
                raise ValidationError(
                    "Цей крок вже неактуальний, оновіть сторінку"
                ) from error
            
            # Часть защиты от повторного ответа
            # То есть: если студент ответил и попытался отправить 
            # еще один запрос ответа (пока ответ обрабатывается), 
            # то сервер не обработает повторный запрос
            if progress.current_step_id != step.id:
                raise ValidationError(
                    "Цей крок вже неактуальний, оновіть сторінку"
                )
            
            answer = StudentAnswer.objects.create(
                student=self.student,
                step=step,
                is_correct=is_correct
            )
            
            handler.save_answer_details(
                answer=answer,
                step=step,
                data=data
            )
            
            self._update_progress_record(
                progress=progress,
                steps_count=steps_count
            )
        
        return {
            "is_correct": is_correct,
            "progress": self._get_student_progress(
                steps_count=steps_count,
                progress=progress
            )
        }
    
    def _update_progress_record(
        self,
        progress: StudentProgress,
        steps_count: int
    ):
        
        correct_by_step = self._get_correct_by_step()
        
        progress.answered_count = StudentAnswer.objects.filter(
            student=self.student,
            step__task=self.task
        ).count()
        
        required = self._get_required_correct_answers()
        correct_count = 0
        
        for correct in correct_by_step.values():
            correct_count += min(correct, required)
        
        progress.correct_count = correct_count
        # Часть защиты от повторного ответа на вопрос, во время обработки ответа
        # То есть: студент нажал на ответ и полетел запрос на сервер,
        # кнопка то блокируется, но отправить повторный запрос можно через Network.
        # Если повторный запрос будет отправлен, то записи не произойдет потому что к этому моменту
        # progress.currect_step будет установлен как None
        progress.current_step = None
        
        # Если количество правильных ответов студента более или равно максимальному 
        # количеству правильных (steps_count * required)
        # То задание считается завершенным и в записи прогресса указываются соответствующие данные
        if correct_count >= steps_count * required:
            progress.status = "completed"
            progress.completed_at = timezone.now()
        
        progress.save()
    
    def _get_staff_next_step(
            self, 
            after_step_id: int | None
        ) -> tuple:
        
        steps: QuerySet[EnglishTaskStep] = self._get_steps()
        
        if after_step_id is None:
            step = steps.first()
        else:
            after_step: EnglishTaskStep = steps.filter(pk=after_step_id).first()
            
            if after_step is None:
                raise NotFoundError(
                    "Крок не знайдено в цьому завданні"
                )
            
            step = steps.filter(order__gt=after_step.order).first()
        
        return step, self._get_staff_progress(
            steps=steps,
            step=step
        )
    
    def _get_student_next_step(self) -> tuple:
        
        next_step_methods = {
            "words": self._get_student_words_next_step,
            "sentences": self._get_student_sentences_next_step,
        }
        
        method = next_step_methods.get(self.task.type.code)
        
        if method is None:
            raise ValidationError("Для цього типу завдання проходження не підтримується")
        
        return method()
    
    def _get_required_correct_answers(self) -> int:
        
        return EnglishProgressService.get_required_correct_answers(
            self.task.type.code
        )
    
    def _get_last_answered_step_id(self) -> int | None:
        
        return StudentAnswer.objects.filter(
            student=self.student,
            step__task=self.task
        ).order_by(
            "-id"
        ).values_list(
            "step_id", flat=True
        ).first()
    
    def _get_staff_progress(
            self, 
            steps: QuerySet[EnglishTaskStep], 
            step: EnglishTaskStep | None
        ) -> dict:
        
        # Если следующего шага нету, то задание пройдено
        # соответстенно 100%
        if step is None:
            return {
                "percent": 100,
                "is_completed": True
            }
        
        # В случае же, если следующий шаг есть
        # Определяем общее количестве шагов, и сколько было пройдено
        # Отталкиваясь от этого получаем процент прохождения задания
        total_steps_count = steps.count()
        completed_steps_count = steps.filter(order__lt=step.order).count()
        
        return {
            "percent": round(completed_steps_count / total_steps_count * 100),
            "is_completed": False
        }
    
    def _get_student_progress(
            self, 
            steps_count: int, 
            progress: StudentProgress
        ) -> dict:
        
        percent = EnglishProgressService(
            student=self.student
        ).get_task_percent(
            steps_count=steps_count,
            correct_count=progress.correct_count,
            task_type=self.task.type.code
        )
        
        return {
            "percent": percent,
            "is_completed": steps_count > 0 and progress.status == "completed"
        }
    
    def _get_progress_record(self) -> StudentProgress:
        
        progress, _ = StudentProgress.objects.get_or_create(
            student=self.student,
            task=self.task,
            defaults={"status": "in_progress"}
        )
        
        return progress
    
    def _get_steps(self):
        
        return self.task.steps.select_related(
            "word_question",
            "category" # для words progress (там прогресс по словам разделен на категории)
        ).prefetch_related(
            "word_question__options",
            "word_question__images"
        ).order_by("order")
    
    def _get_step_data(self, step: EnglishTaskStep) -> dict:
        
        handler = StepHandlerRegistry().get_handler(
            kind=step.kind
        )
        
        # Для админа/модератора не используется повтор слов
        # нету записи прогресса у них, от того нету смысла запускать более сложный алгоритм, 
        # как у студента
        if self._is_staff():
            return handler.get_step_data(step=step)
        
        return handler.get_step_data(
            step=step,
            seed=f"{self.student.id}:{step.id}",
            correct_count=self._get_correct_by_step().get(step.id, 0)
        )
    
    def _is_staff(self) -> bool:
        
        account_types = self.user.account_types
        
        for staff_type in self.STAFF_TYPES:
            if staff_type in account_types:
                return True
            
        return False
    
    def _get_task(self, task_id: int) -> EnglishTask:
        
        task = EnglishTask.objects.filter(
            pk=task_id,
            lesson__module__course__english__isnull=False,
            is_active=True
        ).first()
        
        if task is None:
            raise NotFoundError("Завдання не знайдено")
        
        return task
    
    def _get_task_step(
            self, 
            steps: QuerySet[EnglishTaskStep], 
            step_id: int
        ) -> EnglishTaskStep:
        
        step = steps.filter(pk=step_id).first()
        
        if step is None:
            raise NotFoundError("Крок не знайдено в цьому завданні")
        
        return step
    
    def _get_correct_by_step(self) -> dict[int, int]:
        
        # Получаем и сразу группируем правильные ответы студента в задании
        return dict(
            StudentAnswer.objects.filter(
                student=self.student,
                step__task=self.task,
                is_correct=True
            # Указываем, по какому полю будем группировать
            ).values(
                "step_id"
            # Для каждой группы считаем количество правильных ответов
            # Например: Шаг 12 - 3 правильных ответа. 
            # После values_list это будет запиано так: ((12, 3), (..., ...), (..., ...), ...)
            ).annotate(
                correct=Count("id")
            # Возвращаем результат кортежеами, без лишних полей
            ).values_list(
                "step_id", "correct"
            )
        )
