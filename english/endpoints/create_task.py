"""
Эндпоинт создания задания курса английского

Маршрут:
POST, name="english:api:api_create_task"
Адрес указан в action формы модалки «Додати завдання» (task_create_modal.html)

Доступ - admin

Используется модалкой «Додати завдання» на странице модуля:
форма отправляется обычным POST (без JS-запроса),
после обработки страница модуля перезагружается редиректом

Данные формы (EnglishTaskCreateForm):
-type - код типа задания (EnglishTaskType.code), только активные типы
-name - название задания
-block - блок урока: "lesson" (основной урок) или "homework" (домашняя практика)
-lesson - id урока (скрытое поле, заполняется по кнопке «Додати завдання» нужного урока),
только уроки курсов английского

Порядок обработки - метод .post():
-Проверяет данные формой EnglishTaskCreateForm
-Данные неверные - сообщение об ошибке, задание не создаётся
-Данные верные - задание создаётся через CreateTaskService.create()
(пустое, последним в выбранном блоке урока), сообщение об успехе
-В обоих случаях - редирект обратно

Куда возвращает - метод ._get_back_url():
-на страницу, с которой отправлена форма (заголовок Referer),
если её адрес на этом же сайте (url_has_allowed_host_and_scheme)
-иначе - на страницу всех курсов (all_courses)

Ответ - всегда редирект (Post/Redirect/Get), чтобы обновление страницы
не отправило форму повторно

Сообщения (django.contrib.messages):
-"Завдання створено" - при успехе
-"Не вдалося створити завдання" - при ошибке в данных формы
Показываются на странице, куда ведёт редирект, если её шаблон выводит messages
"""

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.decorators import method_decorator
from WorldIT.decorators import required_type
from django.views import View
from english.services.create_task import CreateTaskService

from english.forms import EnglishTaskCreateForm


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class EnglishTaskCreateEndpoint(View):
    http_method_names = ["post"]
    
    def post(self, request):
        
        form = EnglishTaskCreateForm(request.POST)
        
        if not form.is_valid():
            messages.error(
                request=request, 
                message="Не вдалося створити завдання"
            )
            
            return redirect(
                self._get_back_url(request=request)
            )
        
        CreateTaskService().create(
            lesson=form.cleaned_data['lesson'],
            task_type=form.cleaned_data['type'],
            name=form.cleaned_data['name'],
            block=form.cleaned_data['block']
        )
        
        messages.success(request, "Завдання створено")
        
        return redirect(self._get_back_url(request))
    
    def _get_back_url(self, request):
        url = request.META.get("HTTP_REFERER")
        
        if url and url_has_allowed_host_and_scheme(
            url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return url
        
        return reverse("all_courses")
