"""

"""

from django import forms
from django.core.validators import FileExtensionValidator
from django.db.models import F, Prefetch

from english.models.theory import Theory
from english.models.theory_image import TheoryImage
from english.forms.theory_create import MultipleImageInput, MultipleImageField
from english.services.theory import TheoryService


class TheoryTasksField(forms.ModelMultipleChoiceField):
    
    current_task_id = None
    
    def label_from_instance(self, task) -> str:
        
        # Подписываем текущее задание 
        # (на странице которого производится редактирование блоков теории)
        if task.pk == self.current_task_id:
            return f"{task.name} (поточне завдання)"
        
        return task.name


class TheoryBlockForm(forms.ModelForm):
    
    images = MultipleImageField(
        required=False,
        validators=[FileExtensionValidator(("png", "jpg", "jpeg"))],
        widget=MultipleImageInput(attrs={
            "class": "file-input",
            "accept": ".png, .jpg, .jpeg",
        }),
    )
    
    deleted_images = forms.CharField(
        required=False,
        widget=forms.HiddenInput(attrs={
            "class": "theory-edit-deleted-images",
        }),
    )
    
    order = forms.IntegerField(
        min_value=0,
        widget=forms.HiddenInput(attrs={
            "class": "theory-edit-order",
        }),
    )
    
    attached_id = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput(attrs={
            "class": "theory-edit-attached-id",
        }),
    )
    
    tasks = TheoryTasksField(
        queryset=None,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "class": "theory-edit-tasks",
        }),
    )
    
    class Meta:
        model = Theory
        fields = ["title", "text"]
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "upload-csv-field-input theory-edit-title",
                "placeholder": "Назва блоку теорії",
                "autocomplete": "off",
            }),
            "text": forms.Textarea(attrs={
                "class": "theory-edit-text-input",
                "hidden": True,
            }),
        }
    
    def __init__(self, *args, task, lesson_tasks, **kwargs):
        super().__init__(*args, **kwargs)
        
        tasks_field = self.fields["tasks"]
        tasks_field.queryset = lesson_tasks
        tasks_field.current_task_id = task.pk
        
        if self.instance.pk is None:
            tasks_field.initial = [task.pk]
            return
        
        self.fields["order"].initial = getattr(
            self.instance, 
            "task_order", 
            None
        )
        
        tasks_field.initial = [
            linked_task.pk for linked_task in self.instance.task.all()
        ]
    
    def clean_deleted_images(self) -> list[int]:
        
        value = self.cleaned_data["deleted_images"]
        
        if not value:
            return []
        
        try:
            return [
                int(image_id) for image_id in value.split(",")
            ]
        except ValueError:
            raise forms.ValidationError(
                "Некоректний список видалених зображень")


TheoryBlockFormSet = forms.modelformset_factory(
    Theory,
    form=TheoryBlockForm,
    extra=0,
    can_delete=True,
)


def get_theory_formset(
        task, 
        data=None, 
        files=None
    ):
    
    # собираем queryset для сета форм
    # вместе с блоками теории подтягиваем и их картинки 
    # т. к. картинки зависят от блока теории, и отображаются на клиенте совместно
    return TheoryBlockFormSet(
        data,
        files,
        queryset=Theory.objects.filter(
            theory_links__task=task
        ).annotate(
            task_order=F("theory_links__order")
        ).prefetch_related(
            Prefetch("images", queryset=TheoryImage.objects.order_by("order")),
            "task"
        ).order_by("task_order"),
        prefix="theory",
        form_kwargs={
            "task": task,
            "lesson_tasks": TheoryService(task=task).get_lesson_tasks(),
        },
    )
