"""

"""

from django import forms
from django.core.validators import FileExtensionValidator

from english.models.english_task import EnglishTask
from english.models.theory import Theory


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleImageField(forms.ImageField):
    
    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            "widget", 
            MultipleImageInput()
        )
        
        super().__init__(*args, **kwargs)
    
    def clean(self, data, initial=None):
        
        if not data:
            
            if self.required:
                raise forms.ValidationError(
                    self.error_messages["required"], 
                    code="required"
                )
            
            return []
        
        files = data if isinstance(data, (list, tuple)) else [data]
        
        return [
            # Проверка каждого файла через clean родительского ImageField
            super(MultipleImageField, self).clean(file, initial) for file in files
        ]


class TheoryCreateForm(forms.ModelForm):
    
    images = MultipleImageField(
        label="Зображення",
        required=False,
        validators=[FileExtensionValidator([".png", ".jpg", ".jpeg"])],
        widget=MultipleImageInput(attrs={
            "class": "file-input",
            "id": "theoryCreateImagesInput",
            "accept": ".png, .jpg, .jpeg",
        }),
    )
    
    class Meta:
        model = Theory
        fields = ["task", "title", "text"]
        labels = {
            "title": "Назва",
            "text": "Текст",
        }
        help_texts = {
            "text": "В тексті блоку теорії можна виокремити певну частину тексту за допомогою клавіш Ctrl+B (для macOS - Command+B)",
        }
        widgets = {
            "task": forms.HiddenInput(attrs={
                "id": "theoryCreateTaskInput",
            }),
            "title": forms.TextInput(attrs={
                "class": "upload-csv-field-input",
                "id": "theoryCreateTitleInput",
                "placeholder": "Введіть назву блоку теорії",
                "autocomplete": "off",
            }),
            "text": forms.Textarea(attrs={
                "id": "theoryCreateTextInput",
                "placeholder": "Текст блоку теорії",
                "hidden": True,
            }),
        }
        
    def __init__(self, task=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["task"].queryset = EnglishTask.objects.filter(
            lesson__module__course__english__isnull=False,
            is_active=True
        )
        
        if task is not None:
            # указываем стандартное значение поля с задание на task.pk
            # это поле юзер не заполняет, оно уже готовое, идёт с остальными данными формы
            self.fields["task"].initial = task.pk
