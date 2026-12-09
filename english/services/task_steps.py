"""
Сервис удаления всего списка задания (слов или речень)

Используется эндпоинтом TaskStepsEndpoint,
когда в модалке списка нажимают «Видалити список» и подтверждают удаление

Использование:
TaskStepsService(task_id).delete_all()

Задание ищется сразу при создании сервиса (в __init__) - метод ._get_task()
Учитываются только задания курсов английского (у курса есть запись EnglishCourse),
поэтому NotFoundError может подняться ещё до вызова .delete_all()

Что делает метод .delete_all():
-Собирает имена файлов картинок задания до удаления записей
(после удаления записей WordQuestionImage узнать имена файлов уже нельзя)
-Удаляет все шаги задания,
вместе с ними (через CASCADE) удаляются:
    -у "Слова" - WordQuestion, WordQuestionImage и WordAnswerOption
    -у "Речення" - Sentence и SentenceToken
    -у обоих типов - ответы студентов (StudentAnswer) по этим шагам
-Удаляет данные, привязанные к самому заданию, а не к шагам - метод ._delete_type_data():
    -у "Слова" - категории слов (WordCategory) - метод ._delete_word_categories()
    -у "Речення" - варианты слов (SentenceWordVariant) - метод ._delete_sentence_word_variants()
    -у остальных типов - ничего
-После успешной транзакции удаляет файлы картинок из media - метод ._delete_files()

Удаление шагов и данных задания выполняется в одной транзакции:
если что-то не удалилось, задание остаётся как было
Файлы удаляются через transaction.on_commit:
если транзакция откатится, картинки останутся на месте

Не удаляются:
-записи прогресса студентов (StudentProgress) - они привязаны к заданию, а не к шагам

После удаления задание становится пустым,
и в него снова можно загрузить csv
Категории слов при следующей загрузке создаются заново по данным csv

Новый тип задания со своими данными на уровне задания
добавляется одной строкой в словарь методов ._delete_type_data()

Из ошибок, может подниматься:
-NotFoundError - задание не найдено или не из курса английского
"""

from django.core.files.storage import default_storage
from django.db import transaction

from english.models.english_task import EnglishTask
from english.models.word_question_image import WordQuestionImage
from english.services.exceptions import NotFoundError


class TaskStepsService:
    def __init__(self, task_id: int):
        self.task = self._get_task(task_id=task_id)
    
    def delete_all(self):
        
        # Имена файлов собираем ДО удаления,
        # после delete() записей WordQuestionImage уже не будет
        image_names = list(
            WordQuestionImage.objects.filter(
                question__step__task=self.task
            ).exclude(
                image__isnull=True
            ).exclude(
                image=""
            ).values_list("image", flat=True)
        )
        
        with transaction.atomic():
            self.task.steps.all().delete()
            self._delete_type_data()
            
            # Файлы удаляются только после успешного коммита
            # Если транзакция откатится, картинки останутся на месте
            transaction.on_commit(
                lambda: self._delete_files(image_names)
            )
            
    def _delete_files(self, image_names: list[str]):
        for name in image_names:
            default_storage.delete(name)
    
    def _get_task(self, task_id: int) -> EnglishTask:
        task = EnglishTask.objects.filter(
            pk=task_id,
            lesson__module__course__english__isnull=False
        ).first()
        
        if task is None:
            raise NotFoundError("Завдання не знайдено")
        
        return task
    
    # Метод, определяющий методы с дополнительной логикой удаления в конкретных типах заданий
    # К примеру: для задания 'предложения', помимо шагов задания, нужно удалять записи SentenceWordVariant,
    # в то время как для задания 'слова' этого делать не нужно
    def _delete_type_data(self):
        
        delete_methods = {
            "sentences": self._delete_sentence_word_variants
        }
        
        method = delete_methods.get(self.task.type.code)
        
        if method is not None:
            return method()
    
    def _delete_sentence_word_variants(self):
        
        self.task.word_variants.all().delete()
