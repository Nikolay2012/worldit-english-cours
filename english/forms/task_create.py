"""
Форма модалки «Додати завдання» на странице модуля

Используется:
-ModuleView - выводит форму в шаблон (task_create_modal.html), передаёт module
-EnglishTaskCreateEndpoint - проверяет отправленные данные, module не передаёт

Поля:
-type - тип задания (EnglishTaskType):
    -только активные типы (is_active = True), по полю order
    -в форме передаётся по code, а не по id (to_field_name="code")
    -без пустого варианта (empty_label=None)
    -в шаблоне выводится вручную карточками, а не стандартным виджетом
-name - название задания, длина ограничена полем модели (max_length)
-block - блок урока, варианты из EnglishTask.block_choices:
"lesson" («Основний урок», выбран по умолчанию) или "homework" («Домашня практика»)
Варианты перезаписаны вручную, чтобы в списке не было пустого варианта «---------»
-lesson - урок, в который добавляется задание (скрытое поле):
    -заполняется на клиенте по кнопке «Додати завдання» нужного урока
    -только уроки курсов английского (у курса есть запись EnglishCourse)
    -с module - только уроки этого модуля (на странице модуля)
    -без module - любой урок курса английского (в эндпоинте)
    Подставить урок из другого курса нельзя: форма вернёт ошибку поля lesson

Виджеты используют классы модалки загрузки (upload-csv-*),
поэтому на странице модуля подключается upload_csv_modal.css

Форма только проверяет данные, задание она не сохраняет:
order и создание задания - в CreateTaskService
"""

from django import forms

from courses.models import Lesson
from english.models import EnglishTask, EnglishTaskType


class EnglishTaskCreateForm(forms.ModelForm):
    """
    Форма модалки «Додати завдання»
    
    - type: активные типы заданий, передаются по code
    - name: название задания
    - block: блок урока, по умолчанию «Основний урок»
    - lesson: урок, в котором нажата кнопка «Нове завдання», только из текущего модуля
    """
    
    type = forms.ModelChoiceField(
        # типы будут заполнены уже через контекст страницы
        queryset=EnglishTaskType.objects.none(),
        to_field_name="code",
        empty_label=None,
    )

    class Meta:
        model = EnglishTask
        fields = ["type", "name", "block", "lesson"]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "upload-csv-field-input",
                "id": "taskCreateNameInput",
                "placeholder": "Наприклад, Daily routines",
                "autocomplete": "off",
            }),
            "block": forms.Select(attrs={
                "class": "upload-csv-field-input task-create-select",
                "id": "taskCreateBlockSelect",
            }),
            # Спрятанное поле под id урока
            # Его, разуммееется, пользователь не указывает
            # Но оно нужно, чтобы задание было добавлено в тот урок,
            # в контейнере которого находится кнопка по которой и нажал юзер
            "lesson": forms.HiddenInput(attrs={
                "id": "taskCreateLessonInput",
            }),
        }

    def __init__(self, *args, module=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["type"].queryset = EnglishTaskType.objects.filter(
            is_active=True
        ).order_by("order")
        
        self.fields["block"].choices = EnglishTask.block_choices
        
        # Изначально задание будет добавлено в блок урока "Основний урок"
        # потому он и выбран здесь первым (на основе block_choices модели EnglishTask)
        self.fields["block"].initial = "lesson"
        
        lessons = Lesson.objects.filter(
            module__course__english__isnull=False
        )
        
        if module is not None:
            lessons = lessons.filter(module=module)
        
        self.fields["lesson"].queryset = lessons
