"""
Страница списка модулей курса английского

Маршрут:
GET /courses/english/<course_id>/modules/ (name="english:all_english_modules")
GET /courses/english/<course_id>/modules/?page=2 - пагинация

Доступ - student, manager, admin
(нужен ли доступ для manager - уточнить у команды)

Курс ищется по course_id только среди курсов английского
(у курса есть запись EnglishCourse) - метод .get_queryset()

Что показывает страница:
-модули курса, по 10 на странице (paginate_by)
-модули идут по order_number, при одинаковом номере - по id
-у студента у каждого модуля - процент его прохождения

Если курс не найден или не английский, или номер страницы больше,
чем страниц всего, будет 404

Прогресс студента - метод ._attach_modules_progress():
-считается в EnglishProgressService(student, course_id) по всем заданиям курса
-процент модуля - среднее процентов его заданий (округление вниз)
-прикрепляется к модулям текущей страницы временным атрибутом
module.progress_percent (не поле модели, в БД не сохраняется)
-модуль без заданий с шагами или без прогресса - 0%
-персоналу и пользователям без профиля студента прогресс не прикрепляется

Что передаётся в шаблон english/all_modules.html:
-modules - модули текущей страницы (у студента - с progress_percent)
-page_obj - текущая страница (номер, соседние страницы)
-paginator - вся выборка (сколько всего страниц)
-is_paginated - больше ли одной страницы
-course - курс английского (название в заголовке)
-header_links - хлебные крошки
-is_staff - персонал (admin)
"""

from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.conf import settings
from django.views.generic import ListView
from django.urls import reverse

from WorldIT.decorators import required_type
from courses.models import Course, Module
from english.services.progress import EnglishProgressService


# Нужен ли доступ для "manager"?
@method_decorator(
    required_type(["student", "manager", "admin"]),
    name="get"
)
class AllModulesView(ListView):
    
    model = Module
    template_name = "english/all_modules.html"
    context_object_name = "modules"
    http_method_names = ["get"]
    paginate_by = 10
    
    def get_queryset(self):
        self.course = get_object_or_404(
            Course,
            pk=self.kwargs["course_id"],
            english__isnull=False
        )
        
        return Module.objects.filter(
            course=self.course
        ).order_by("order_number", "id")
    
    def get_context_data(self, **kwargs):
        
        context = super().get_context_data(**kwargs)
        
        context["course"] = self.course
        context["header_links"] = [
            ("Курси", "all_courses"),
            (self.course.name, reverse("english:all_english_modules", args=[self.course.pk]))
        ]
        context["is_staff"] = self._is_staff()
        
        self._attach_modules_progress(modules=context["modules"])
        
        return context
    
    def _attach_modules_progress(self, modules):
        
        student = self._get_student()
        
        if student is None:
            return
        
        progress_service = EnglishProgressService(
            student=student,
            course_id=self.course.pk
        )
        modules_percents = progress_service.get_modules_percents()
        
        # Прикрепляем прогресс студента по модулю ко временному атрибуту progress_percent
        # Атрибут progress_percent используется в шаблоне
        for module in modules:
            module.progress_percent = modules_percents.get(module.id, 0)
        
        return progress_service.get_course_percent()
    
    def _is_staff(self) -> bool:
            
            account_types = self.request.user.account_types
            
            for staff_type in ["admin"]:
                if staff_type in account_types:
                    return True
            
            return False
    
    def _get_student(self):
        return getattr(
            self.request.user, 
            "profile_student", 
            None
        )
