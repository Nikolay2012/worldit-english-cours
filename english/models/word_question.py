from django.db import models


class WordQuestion(models.Model):
    
    step = models.OneToOneField(
        "english.EnglishTaskStep",
        on_delete=models.CASCADE,
        related_name="word_question"
    )
    
    text = models.CharField(max_length=255, blank=True)
    
    def __str__(self):
        return f"<WordQuestion: {self.step.order}>"
