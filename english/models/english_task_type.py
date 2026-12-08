from django.db import models


class EnglishTaskType(models.Model):
    
    code = models.SlugField(max_length=50, unique=True)
    title = models.CharField(max_length=100, unique=True)
    subtitle = models.CharField(max_length=75)
    icon = models.FileField(
        upload_to="english/task_types/",
        blank=True
    )
    order = models.IntegerField(unique=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"EnglishTaskType: {self.title}"
    
