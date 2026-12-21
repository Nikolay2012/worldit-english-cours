from django import forms
from django.core.validators import FileExtensionValidator
from django.db.models import Prefetch

from english.models.theory import Theory
from english.models.theory_image import TheoryImage
from english.forms.theory_create import MultipleImageInput, MultipleImageField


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
    
    class Meta:
        model = Theory
        fields = ["title", "text"] # "order"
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
            "order": forms.HiddenInput(
                attrs={"class": "theory-edit-order"}
            ),
        }
        
    def clean_deleted_images(self) -> list[int]:
        
        value = self.cleaned_data["deleted_images"]
        
        if not value:
            return []
        
        try:
            return [
                int(image_id) for image_id in value.split(",")
            ]
        except ValueError:
            raise forms.ValidationError("Некоректний список видалених зображень")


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
            task=task
        ).prefetch_related(
            Prefetch("images", queryset=TheoryImage.objects.order_by("order"))
        ), # .order_by("order")
        prefix="theory",
    )
