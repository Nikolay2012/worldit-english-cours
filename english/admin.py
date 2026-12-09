from django.contrib import admin
from english.models import *

# Register your models here.
admin.site.register([
    WordAnswerOption,
    EnglishTaskStep,
    EnglishTask,
    OpenEnglishTask,
    WordQuestion,
    ReadingText,
    SentenceToken,
    Sentence,
    StudentAnswer,
    StudentProgress,
    Theory,
    Video,
    WordCategory,
    WordQuestionImage,
    SentenceWordVariant,
    TheoryImage,
    EnglishCourse,
    EnglishTaskType
])