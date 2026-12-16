import os

from django.db import models


class TheoryImage(models.Model):
    
    theory = models.ForeignKey(
        "english.Theory",
        related_name="images",
        on_delete=models.CASCADE
    )
    
    image = models.ImageField(
        upload_to="english/theory/",
        blank=True
    )
    
    order = models.IntegerField(
        default=0
    )
    
    @property
    def file_name(self) -> str:
        return os.path.basename(
            self.image.name
        )
    
    def __str__(self):
        return f"<Theory image: {self.theory.title}>"
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["theory", "order"],
                name="unique_english_theory_image_order_in_theory"
            )
        ]
