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
