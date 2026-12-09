"""
Страница задания курса английского

Маршрут:
GET /courses/english/modules/<module_id>/lessons/<lesson_id>/tasks/<task_id>/
(name="english:english_task", адрес собирает EnglishTask.get_absolute_url)

Доступ - admin, student

Задание ищется только внутри указанного урока, модуля и курса английского
(у курса есть запись EnglishCourse), и только среди активных заданий (is_active = True)
Если задание не найдено (удалено или в архиве) - метод ._redirect_to_module_or_404():
-модуль существует - переадресация на страницу модуля
-модуля тоже нет - 404

Кто что видит:
-персонал (admin) видит любое активное задание
-студент видит задание, только если может его открыть (EnglishTaskService.can_access):
у задания есть шаги, оно доступно и открыто этому студенту
иначе - переадресация на страницу модуля с сообщением «Це завдання ще не відкрите.»

Что показывается на странице (content_component) - метод ._get_content_component():
-у задания есть шаги - run (прохождение, для персонала и студента)
-персонал, шагов нет - import_csv
-студент, шагов нет - empty
(сейчас студента до этого не допускает can_access, оставлено про запас)

Контекст собирается в два шага - метод .get_context_data():
1) общие данные для всех типов заданий
2) данные по коду типа задания (type.code) - метод ._get_type_context(),
они записываются поверх общих и могут их перекрыть

Общие данные:
-task - задание
-content_component - путь к шаблону компонента
-can_import - показывать ли кнопку «Завантажити» (персонал и шагов нет)
-header_links - хлебные крошки
-can_open_theory - показывать ли кнопку «Допомога» (тип "sentences")
-can_open_answers_history - подключать ли боковую панель предложений (тип "sentences")

Данные по типу задания:
-"words" - WordsTaskContentMixin._get_words_context()
(can_open_words_list, can_edit_words и тексты загрузки)
-"sentences" - SentencesTaskContentMixin._get_sentences_context()
(can_open_answers_list, can_edit_sentences, theory_blocks и тексты загрузки)
-любой другой тип - ExceptTaskContentMixin._get_except_context():
тип ещё не настроен, can_import = False и сообщение об этом вместо загрузки csv

Новый тип задания: свой миксин контекста и строка в словаре ._get_type_context()
"""

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.http import Http404
from django.utils.decorators import method_decorator
from django.views.generic import DetailView

from WorldIT.decorators import required_type
from courses.models import Lesson, Module
from english.models import EnglishTask
from english.services.task import EnglishTaskService
from english.views.task.mixins.task_except import ExceptTaskContentMixin
from english.views.task.mixins.words import WordsTaskContentMixin
from english.views.task.mixins.sentences import SentencesTaskContentMixin


ACCESS_TYPES = ["admin", "student"]
STAFF_TYPES = ["admin"]

@method_decorator(
    required_type(ACCESS_TYPES),
    # предположительно, что в дальнейшем будут и другие методы запроса помимо get
    # если не будет - уберу name="dispatch"
    name="dispatch"
)
class EnglishTaskView(
        DetailView,
        WordsTaskContentMixin,
        SentencesTaskContentMixin,
        ExceptTaskContentMixin
    ):
    
    http_method_names = ["get"]
    template_name = "english/task.html"
    context_object_name = "task"
    
    def get_queryset(self):
        
        return EnglishTask.objects.filter(
            lesson__module__course__english__isnull=False,
            lesson__module_id=self.kwargs["module_id"],
            lesson_id=self.kwargs["lesson_id"],
            is_active=True
        ).select_related("lesson__module__course")
    
    def get(self, request, *args, **kwargs):
        
        try:
            self.object = self.get_object()
        except Http404:
            return self._redirect_to_module_or_404()
        
        if not self._is_staff() and not self._student_can_acess():
            
            messages.info(request, "Це завдання ще не відкрите.")
            
            return redirect(self._get_module_url())
        
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)
    
    def _redirect_to_module_or_404(self):
        """
        В случае, если задание не было найдено, 
        а пользователь попытался попасть на страницу этого задания
        
        Его либо переадресует на страницу модуля (если модуль существует)
        Либо выбросит 404
        """
        
        module_id = self.kwargs["module_id"]
        
        module_exists = Module.objects.filter(
            pk=module_id,
            course__english__isnull=False
        ).exists()
        
        if not module_exists:
            raise Http404
        
        return redirect(
            reverse("english:english_module", args=[module_id])
        )
    
    def _student_can_acess(self) -> bool:
        
        student = self._get_student()
        
        return student is not None and EnglishTaskService(self.object).can_access(student)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        has_steps = EnglishTaskService(self.object).has_steps()
        type_code = self.object.type.code
        
        context.update(
            can_import=self._is_staff() and not has_steps,
            content_component=self._get_content_component(has_steps=has_steps),
            header_links=self._get_header_links(),
            can_open_theory = True if type_code == "sentences" else False,
            can_open_answers_history = True if type_code == "sentences" else False,
        )
        context.update(
            self._get_type_context(has_steps=has_steps)
        )
        
        return context
    
    def _get_module_url(self) -> str:
        return reverse("english:english_module", args=[self.object.lesson.module_id])
    
    def _get_header_links(self) -> list[tuple]:
        
        lesson: Lesson = self.object.lesson
        module: Module = lesson.module
        
        return [
            ("Курси", "all_courses"),
            (module.course.name, reverse("english:all_english_modules", args=[module.course.pk])),
            (
                f"Модуль №{module.order_number +1}", 
                reverse("english:english_module", args=[module.pk])
            ), # вместо module_pk должен быть order_number. Но его, на данный момент, нету в модели Module
            (
                f"Урок №{lesson.order_number +1}",
                self.object.get_absolute_url()
            )
        ]
    
    def _get_type_context(self, has_steps: bool):
        
        context_builders = {
            "words": self._get_words_context,
            "sentences": self._get_sentences_context
        }
        
        builder = context_builders.get(self.object.type.code)
        
        if builder is None:
            builder = self._get_except_context
        
        return builder(has_steps=has_steps) if builder else {}
    
    def _get_content_component(self, has_steps: bool) -> str:
        
        if self._is_staff():
            component = "run" if has_steps else "import_csv"
        else:
            component = "run" if has_steps else "empty"
            
        return f"english/components/task/{component}.html"
    
    def _is_staff(self) -> bool:
        
        account_types = self.request.user.account_types
        
        for staff_type in STAFF_TYPES:
            if staff_type in account_types:
                return True
        
        return False
    
    def _get_student(self):
        return getattr(self.request.user, "profile_student", None)
