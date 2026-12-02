from django.db import models


class Sentence(models.Model):
    
    variant_choices = (
        ("build", "Скласти"),
        ("fill", "Доповнити"),
    )
    
    step = models.OneToOneField(
        "english.EnglishTaskStep",
        on_delete=models.CASCADE,
        related_name="sentence"
    )
    prompt = models.TextField()
    answer = models.TextField()
    template = models.TextField(blank=True, default="")
    variant = models.CharField(
        max_length=10,
        choices=variant_choices,
        default="build"
    )
    
    @property
    def is_fill(self):
        return True if self.variant == "fill" else False
    
    def __str__(self):
        return f"<Sentence: {self.prompt}>"
