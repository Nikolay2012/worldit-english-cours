"""
Форма модалки «Додати теорію» (режим «Створити нову»)
и поле для загрузки нескольких картинок

TheoryCreateForm нужна только для отрисовки полей модалки:
-данные из неё на сервер не отправляются
-JS (theory_create_modal.js) переносит их в карточку редактора,
сохраняются они вместе с остальными блоками через TheoryBlockForm (theory_edit.py)

Поля:
-title, text - из модели Theory
-images - картинки

Поле text скрыто: текст вводится в редакторе (contenteditable),
из поля шаблон берёт подпись, подсказку и плейсхолдер

id полей заданы вручную, по ним поля находит JS

MultipleImageField, MultipleImageInput - загрузка нескольких картинок одним полем
(стандартный ImageField принимает только один файл)
Используются и в TheoryBlockForm:
-каждый файл проверяется отдельно, как в обычном ImageField
-результат - всегда список, без файлов - пустой
"""

from django import forms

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
        widget=MultipleImageInput(attrs={
            "class": "file-input",
            "id": "theoryCreateImagesInput",
            "accept": ".png, .jpg, .jpeg",
        }),
    )
    
    class Meta:
        model = Theory
        fields = ["title", "text"]
        labels = {
            "title": "Назва",
            "text": "Текст",
        }
        help_texts = {
            "text": "В тексті блоку теорії можна виокремити певну частину тексту за допомогою клавіш Ctrl+B (для macOS - Command+B)",
        }
        widgets = {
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
