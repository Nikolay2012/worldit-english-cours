from django.db import models


class WordCategory(models.Model):
    
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    task = models.ForeignKey(
        "english.EnglishTask",
        related_name="word_categories",
        on_delete=models.CASCADE
    )
    
    class Meta:
        ordering = ["order"]
        constraints = [
            # Назва категорії унікальна в межах одного завдання
            models.UniqueConstraint(
                fields=["task", "name"],
                name="unique_word_category_name_in_task"
            )
        ]
