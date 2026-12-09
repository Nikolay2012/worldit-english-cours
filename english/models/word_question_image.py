from django.db import models


class WordQuestionImage(models.Model):
    
    image = models.ImageField(
        upload_to="english/words/questions/",
        null=True,
        blank=True
    )
    
    source_url = models.CharField(max_length=500, blank=True)
    
    order = models.IntegerField()
    
    is_placeholder = models.BooleanField(default=False)
    
    question = models.ForeignKey(
        "english.WordQuestion",
        on_delete=models.CASCADE,
        related_name="images"
    )
    
    def __str__(self):
        return f"<WordQuestionImage: {self.question} - {self.order}>"
    
    class Meta:
        constraints = [
            # Порядок зображення має бути унікальним в одному питанні
            models.UniqueConstraint(
                fields=["question", "order"],
                name="unique_english_question_image_order_question"
            )
        ]