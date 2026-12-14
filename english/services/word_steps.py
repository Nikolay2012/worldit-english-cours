"""
Сервис создания, редактирования и удаления слов в задании типа "Слова"

Используется эндпоинтами:
-WordEndpoint - сохранение одного слова в модалке списка слов (после импорта CSV)
-WordsBatchEndpoint - сохранение всех изменений из боковой панели «Список слів»
-эндпоинт удаления слова (api_delete_word) - удаление слова из модалки списка слов

Доступ к эндпоинтам - admin

Наследует WordImporter, откуда берёт создание шага со всеми записями,
сбор списка слов для клиента и константы (ANSWER_OPTIONS_COUNT, PLACEHOLDER_IMAGE)
Собственные константы:
-MAX_IMAGE_SIZE - максимальный размер картинки, 2 МБ
-IMAGE_EXTENSIONS - допустимые форматы картинок: .png, .jpg, .jpeg
-IMAGES_COUNT - картинок у одного слова, 2

Задание ищется только среди заданий курса английского с типом "words" (type.code) -
метод ._get_task()

У каждого слова два набора вариантов ответа (WordAnswerOption.language):
-uk - переводы, показываются, когда вопрос задан текстом (словом)
-en - английские слова, показываются, когда вопрос задан картинкой
В каждом наборе один правильный вариант и 5 неправильных,
взятых из других слов и переводов этого же задания

Картинки - метод ._parse_images():
-приходят файлами image_0 и image_1 (номер - order картинки)
-проверяются: формат, размер, и что файл действительно картинка (Pillow) -
метод ._validate_image()
-удаление картинки при редактировании - поле remove_image_<order> = "1" -
метод ._parse_removed_images()

Категория ищется по названию без учёта регистра - метод ._get_category()
Категории общие для всех заданий, сервис их не создаёт

Создание слова - метод .create():
-Проверяет задание, категорию, слово, перевод и картинки
-Проверяет, что такого слова и такого перевода нет у других слов задания
(без учёта регистра)
-Проверяет, что в задании хватает других слов и переводов
для неправильных вариантов ответа (по 5 на каждый набор)
-Создаёт новый шаг в конце задания (order = максимальный order + 1, первый шаг - 0),
вместе с WordQuestion, WordQuestionImage и обоими наборами WordAnswerOption (uk и en)
-Если картинка не передана, она записывается как плейсхолдер

Редактирование слова - метод .update():
-Проверяет задание, шаг в этом задании, слово, перевод и картинки
-Проверяет, что такого слова и такого перевода нет у других слов задания
(кроме самого слова)
-Проверяет, что у слова есть правильный вариант перевода (uk)
-Обновляет текст вопроса
-Заменяет или удаляет картинки по их номеру (order),
удалённая картинка становится плейсхолдером
-Если перевод изменился, обновляет правильный uk вариант слова
и неправильные uk варианты со старым переводом в других шагах задания
-Если слово изменилось, обновляет правильный en вариант слова
и неправильные en варианты со старым словом в других шагах задания

Удаление слова - метод .delete():
-Удаляет шаг - метод ._delete_step():
    -проверяет, что шаг есть в этом задании
    -собирает файлы картинок слова (кроме плейсхолдеров)
    -сбрасывает current_step у студентов, которым это слово сейчас показано
    -удаляет шаг: WordQuestion, WordQuestionImage, WordAnswerOption
    и ответы студентов удаляются каскадом
-Не даёт удалить последнее слово задания - метод ._validate_has_steps()
-Пересчитывает прогресс студентов по оставшимся ответам -
EnglishProgressService.recalculate_task_progress()
-Всё выполняется в одной транзакции

Сохранение пачки изменений - метод .save_batch():
-Получает изменения JSON-строкой (поле changes) и файлы картинок
-Каждое изменение - {"key", "mode", "step_id", "category", "word", "translation", "removed_images"}:
    -mode "create" - новое слово, вызывается .create()
    -mode "edit" - редактирование, вызывается .update() по step_id
    -mode "delete" - удаление слова, вызывается ._delete_step() по step_id
    -step_id обязателен и должен быть числом для "edit" и "delete"
-Картинки изменения приходят как image_<key>_<order>
-После всех изменений проверяет, что в задании осталось хотя бы одно слово:
удалить все слова пачкой нельзя - для этого «Видалити список»
-Если в пачке есть удаление - прогресс студентов задания пересчитывается
-Всё выполняется в одной транзакции: если хоть одно изменение не прошло проверку,
не сохраняется ни одно
-В тексте ошибки проверки при создании и редактировании указывается слово,
на котором она возникла

Файлы картинок (заменённые, удалённые и картинки удалённых слов)
удаляются из media только после успешной транзакции (transaction.on_commit)
В .save_batch() - после успешного сохранения всей пачки

Что возвращают методы:
-.create(), .update(), .delete() - полный список слов задания по категориям
-.save_batch() - ничего (клиент после сохранения перезагружает страницу)

Из ошибок, могут подниматься:
-NotFoundError - задание, шаг или категория не найдены
-ValidationError:
    -пустое слово или перевод
    -неверный формат, размер или повреждённая картинка
    -повторяющееся слово или перевод
    -не хватает слов или переводов для вариантов ответа
    -повреждённые варианты ответа слова (нет правильного uk варианта)
    -некорректные данные изменений, неизвестный mode или некорректный id слова (в .save_batch())
    -попытка удалить все слова задания (в .delete() и .save_batch())
"""

import io
import json

from PIL import Image
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.db.models import Max

from english.models.word_answer_option import WordAnswerOption
from english.models.english_task import EnglishTask
from english.models.english_task_step import EnglishTaskStep
from english.models.word_question import WordQuestion
from english.models.word_category import WordCategory
from english.services.exceptions import NotFoundError, ValidationError
from english.services.task_importers.word import WordImporter
from english.models.word_question_image import WordQuestionImage
from english.models.student_progress import StudentProgress
from english.services.progress import EnglishProgressService


class WordStepService(WordImporter):
    def __init__(self):
        super().__init__()
        
        # Макс размер изображения 2 МБ
        self.MAX_IMAGE_SIZE = 2 * 1024 * 1024
        
        # Форматы указываем в кортеже
        # Ибо endswith не принимает список []
        self.IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")
        
        # Всего две картинки (WordQuestionImage) для одного вопроса
        self.IMAGES_COUNT = 2
    
    def create(self, task_id: int, data, files) -> list[dict]:
        
        task = self._get_task(task_id=task_id)
        category = self._get_category(task=task, name=data.get("category", ""))
        word, translation = self._parse_word(data=data)
        
        images = self._parse_images(files=files)
        
        self._validate_unique_translation(
            task=task, 
            translation=translation
        )
        
        self._validate_unique_word(
            task=task,
            word=word
        )
        
        all_words = self._get_task_words(task=task)
        all_words.add(word)
        
        if len(all_words - {word}) < self.ANSWER_OPTIONS_COUNT -1: # отнимаем правильній ответ
            raise ValidationError(
                f"У завданні має бути щонайменше {self.ANSWER_OPTIONS_COUNT -1} інших слів"
            )
        
        # К уже имеющимся переводам добавляем новый
        all_translations = self._get_task_translations(task=task)
        all_translations.add(translation)
        
        if len(all_translations - {translation}) < self.ANSWER_OPTIONS_COUNT - 1:
            raise ValidationError(
                f"У завданні має бути щонайменше {self.ANSWER_OPTIONS_COUNT - 1} інших перекладів"
            )
        
        # Получаем порядковый номер последнего шага
        max_order = task.steps.aggregate(Max("order"))["order__max"]
        # Создаём порядковый номер для нового шага
        # Если шагов не было - то 0
        # Если были, то к полученному выше max_order прибавляем 1
        order = 0 if max_order is None else max_order + 1
        
        with transaction.atomic():
            # Внутри транзакции запускаем создание EnglishTaskStep
            # Метод ._create_word_step() унаследован из WordImporter
            # А в самом же методе ._create_word_step(), 
            # выполняется создание группы записей моделей WordQuestion, WordQuestionImage, WordAnswerOption
            # По этому внутри транзакции
            self._create_word_step(
                task=task,
                order=order,
                row={
                    "word": word,
                    "translation": translation,
                    "image_1": "",
                    "image_2": ""
                },
                category=category,
                all_words=all_words,
                all_translations=all_translations,
                image_files=(images.get(0), images.get(1))
            )
        
        # Возвращаем полный список слов задания
        # Ипользуется метод ._get_words_list(), 
        # который создан в родительском WordImporter
        return self._get_words_list(task=task)
    
    def update(
            self, 
            task_id: int, 
            step_id: int, 
            data, 
            files
        ) -> list[dict]:
        
        task = self._get_task(task_id=task_id)
        step = self._get_step(task=task, step_id=step_id)
        word, translation = self._parse_word(data=data)
        
        images = self._parse_images(files=files)
        
        # Номера удаленніх изображений
        removed_orders = self._parse_removed_images(data=data)
        
        self._validate_unique_translation(
            task=task, 
            translation=translation, 
            exclude_step=step
        )
        self._validate_unique_word(
            task=task, 
            word=word, 
            exclude_step=step
        )
        
        question: WordQuestion = step.word_question
        correct_answer_option: WordAnswerOption | None = question.options.filter(
            is_correct=True,
            language="uk"
        ).first()
        
        if correct_answer_option is None:
            raise ValidationError(
                "Варіанти відповіді цього слова пошкоджені або відсутні"
            )
        
        old_translation = correct_answer_option.text
        old_word = question.text
        
        old_image_files = []
        
        with transaction.atomic():
            question.text = word
            question.save()
            
            for question_image in question.images.all():
                question_image_order = question_image.order
                
                if question_image_order in images.keys():
                    if question_image.image:
                        old_image_files.append(
                            question_image.image.name
                        )
                    
                    question_image.image.save(
                        f"{question.text}_{question_image_order}.png",
                        images[question_image_order],
                        save=False # сохраним всё вместе ниже
                    )
                    question_image.is_placeholder = False
                    question_image.source_url = ""
                    question_image.save()
                    
                elif question_image_order in removed_orders:
                    if question_image.image:
                        old_image_files.append(
                            question_image.image.name
                        )
                    
                    question_image.image = None
                    question_image.is_placeholder = True
                    question_image.source_url = ""
                    question_image.save()
            
            # Не записываем совпадающий перевод
            if translation != old_translation:
                # Важный кусок обнволения, потому немного контекста:
                # На каждый WordQuestion создаётся 6 WordAnswerOption-ов
                # В этих WordAnswerOption's может быть перевод, который был обновлен
                # В задании, где обновленный перевод является правильным ответом, 
                # он будет с is_correct=True
                # Прямо тут, этот правильный перевод и обновляется
                correct_answer_option.text = translation
                correct_answer_option.save()
                
                # Но этот перевод есть и в других шагах заданий (EnglishTaskStep), 
                # где он является одним из 6-ти WordAnswerOption-ов
                # И там этот перевод нужно тоже обновить
                # Но в других заданиях, этот перевод уже будет одним из НЕправильных ответов
                # Именно по этому, в фильтре указан is_correct=False
                WordAnswerOption.objects.filter(
                    question__step__task=task,
                    is_correct=False,
                    language="uk",
                    text=old_translation
                ).update(text=translation)
            
            if word != old_word:
                question.options.filter(
                    is_correct=True,
                    language="en"
                ).update(text=word)
                
                WordAnswerOption.objects.filter(
                    question__step__task=task,
                    language="en",
                    is_correct=False,
                    text=old_word
                ).update(text=word)
            
            # Удаляем старые файлы из медиа
            transaction.on_commit(
                lambda: self._delete_files(old_image_files)
            )
        
        # Возвращаем полный список слов задания
        # Ипользуется метод ._get_words_list(), 
        # который создан в родительском WordImporter
        return self._get_words_list(task=task)
    
    def _get_task(self, task_id: int) -> EnglishTask:
        
        task = EnglishTask.objects.filter(
            pk=task_id,
            type__code="words",
            lesson__module__course__english__isnull=False
        ).first()
        
        if task is None:
            raise NotFoundError("Завдання не знайдено")
        
        return task
    
    def _get_step(
            self, 
            task: EnglishTask, 
            step_id: int
        ) -> EnglishTaskStep:
        
        step = EnglishTaskStep.objects.filter(
            pk=step_id,
            task=task
        ).select_related("word_question").first()
        
        if step is None:
            raise NotFoundError("Слово не знайдено в цьому завданні")
        
        return step
    
    def _get_category(self, task:EnglishTask, name: str) -> WordCategory:
        
        category = WordCategory.objects.filter(
            task=task,
            name=name.strip().lower()
        ).first()
        
        if category is None:
            raise NotFoundError("Категорію не знайдено")
        
        return category
    
    def _parse_word(self, data) -> tuple[str, str]:
        
        word = data.get("word", "").strip()
        translation = data.get("translation", "").strip()
        
        if not word:
            raise ValidationError("Слово не може бути порожнім")
        
        if not translation:
            raise ValidationError("Переклад не може бути порожнім")
        
        return word, translation
    
    def _parse_images(self, files) -> dict[int, UploadedFile]:
        
        images = {}
        
        for order in range(self.IMAGES_COUNT):
            file = files.get(f"image_{order}")
            
            if file is None:
                continue
            
            self._validate_image(file=file, order=order)
            images[order] = file
        
        return images
    
    def _parse_removed_images(self, data) -> set[int]:
        
        removed_orders = set()
        
        for order in range(self.IMAGES_COUNT):
            if data.get(f"remove_image_{order}") == "1":
                removed_orders.add(order)
        
        return removed_orders
    
    def _validate_image(self, file: UploadedFile, order: int):
        
        image_number = order + 1
        
        if not file.name.lower().endswith(self.IMAGE_EXTENSIONS):
            raise ValidationError(
                f"Зображення {image_number} повинно мати формат .png, .jpg або .jpeg"
            )
        
        if file.size > self.MAX_IMAGE_SIZE:
            raise ValidationError(
                f"Розмір зображення {image_number} має бути до 2 МБ"
            )
        
        try:
            # Проверка на то, что сказанные байты являются изображением
            # через pil удобнее
            # Если возникнет ошибка, нижележащее исключение 
            # сообщит об єтом
            Image.open(io.BytesIO(file.read())).verify()
        except Exception as error:
            raise ValidationError(f"Зображення {image_number} пошкоджено") from error
        
        # После работы pillow, возвращаем курсор в начало файла
        file.seek(0)
    
    def _validate_unique_translation(
            self,
            task: EnglishTask,
            translation: str,
            exclude_step: EnglishTaskStep | None = None
        ):
        
        options = WordAnswerOption.objects.filter(
            question__step__task=task,
            is_correct=True,
            text__iexact=translation,
            language="uk"
        )
        
        if exclude_step is not None:
            options = options.exclude(question__step=exclude_step)
            
        if options.exists():
            raise ValidationError("Такий переклад вже є в іншого слова")
    
    def _validate_unique_word(
            self,
            task: EnglishTask,
            word: str,
            exclude_step: EnglishTaskStep | None = None
        ):
        
        questions = WordQuestion.objects.filter(
            step__task=task,
            text__iexact=word
        )
        
        if exclude_step is not None:
            questions = questions.exclude(
                step=exclude_step)
            
        if questions.exists():
            raise ValidationError(
                "Таке слово вже є в цьому завданні")
    
    def _get_task_words(self, task: EnglishTask):
        
        return set(
            WordQuestion.objects.filter(step__task=task).values_list("text", flat=True)
        )
    
    def _get_task_translations(self, task: EnglishTask) -> set[str]:
        
        return set(
            WordAnswerOption.objects.filter(
                question__step__task=task,
                language="uk",
                is_correct=True
            ).values_list("text", flat=True)
        )
    
    # Удаляем с медиа
    def _delete_files(self, names: list[str]):
        
        for name in names:
            default_storage.delete(name)
    
    def save_batch(
            self, 
            task_id: int, 
            changes_json: str, 
            files
        ):
        
        try:
            changes = json.loads(changes_json)
        except (TypeError, json.JSONDecodeError) as error:
            raise ValidationError("Некоректні дані змін") from error
        
        if not isinstance(changes, list) or not changes:
            raise ValidationError("Некоректні дані змін")
        
        task = self._get_task(task_id=task_id)
        has_deletes = False
        
        with transaction.atomic():
            for change in changes:
                
                if not isinstance(change, dict):
                    raise ValidationError("Некоректні дані змін")
                
                key = change.get("key")
                
                if change.get("mode") == "delete":
                    if type(change.get("step_id")) != int:
                        raise ValidationError("Некоректний id слова")
                    
                    self._delete_step(
                        task=task,
                        step_id=change["step_id"]
                    )
                    has_deletes = True
                    continue
                
                data = {
                    "word": change.get("word", ""),
                    "translation": change.get("translation", ""),
                    "category": change.get("category") or ""
                }
                
                for order in change.get("removed_images", []):
                    data[f"remove_image_{order}"] = "1"
                
                item_files = {}
                
                for order in range(self.IMAGES_COUNT):
                    file = files.get(f"image_{key}_{order}")
                    
                    if file is not None:
                        item_files[f"image_{order}"] = file
                
                try:
                    if change.get("mode") == "create":
                        self.create(
                            task_id=task_id, 
                            data=data, 
                            files=item_files
                        )
                    elif change.get("mode") == "edit":
                        if type(change.get("step_id")) != int:
                            raise ValidationError("Некоректний id слова")
                        
                        self.update(
                            task_id=task_id,
                            step_id=change.get("step_id"),
                            data=data,
                            files=item_files
                        )
                    else:
                        raise ValidationError(
                            "Невідомий тип зміни"
                        )
                except ValidationError as error:
                    raise ValidationError(
                        f"«{data['word']}»: {error.message}"
                    ) from error
            
            self._validate_has_steps(task=task)
            
            if has_deletes:
                EnglishProgressService.recalculate_task_progress(task=task)
    
    def delete(self, task_id: int, step_id: int) -> list[dict]:
        
        task = self._get_task(task_id=task_id)
        with transaction.atomic():
            self._delete_step(task=task, step_id=step_id)
            self._validate_has_steps(task=task)
            
            EnglishProgressService.recalculate_task_progress(task=task)
        
        return self._get_words_list(task=task)
    
    def _delete_step(self, task: EnglishTask, step_id: int):
        
        step = self._get_step(task=task, step_id=step_id)
        
        image_names = list(
            WordQuestionImage.objects.filter(
                question__step=step,
                is_placeholder=False
            ).exclude(
                image=""
            ).values_list("image", flat=True)
        )
        
        StudentProgress.objects.filter(
            current_step=step
        ).update(current_step=None)
        
        step.delete()
        
        # закрытие транзакции из метода delete
        transaction.on_commit(
            lambda: self._delete_files(image_names)
        )
    
    def _validate_has_steps(self, task: EnglishTask):
        
        if not task.steps.exists():
            raise ValidationError(
                "Не можна видалити всі слова. Скористайтеся «Видалити список»"
            )
