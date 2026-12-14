"""
Импортёр задания типа "Слова" из csv файла

Наследует BaseEnglishTaskImporter, откуда берёт получение пустого задания,
чтение файла и парсинг csv по рядкам

Наследуется WordStepService, который использует отсюда
создание шага (._create_word_step()), сбор списка слов (._get_words_list())
и константы (ANSWER_OPTIONS_COUNT, PLACEHOLDER_IMAGE)

Здесь находится всё, что свойственно только заданию "Слова":
-Столбцы csv (COLUMNS, REQUIRED_COLUMNS) и проверка одного ряда - метод ._parse_row()
-Проверки всего файла
-Скачивание изображений по ссылкам из csv - через ImageDownloader
-Создание категорий слов - метод ._get_or_create_categories()
-Создание шагов задания, вопросов, вариантов ответа и изображений - метод ._create_word_step()
-Сбор списка слов по категориям для клиента - метод ._get_words_list()

Столбцы csv (COLUMNS), по порядку:
-word - слово англійською (обязательный)
-translation - переклад (обязательный)
-category - категория слова (обязательный), приводится к нижнему регистру
-image_1, image_2 - ссылки на изображения (необязательные)
Первый ряд файла - заголовки, он пропускается

Проверка одного ряда - метод ._parse_row():
-ряд не пустой (пустой ряд в середине файла - ошибка, а не пропуск)
-в ряду ровно 5 столбцов
-обязательные столбцы заполнены
-пробелы по краям ячеек убираются

Проверки файла (до скачивания изображений):
-в файле минимум 6 (ANSWER_OPTIONS_COUNT) разных переводов
-слово не повторяется в файле (без учёта регистра)
-в файле минимум 6 (ANSWER_OPTIONS_COUNT) разных слов
Так на каждый набор вариантов хватает 5 неправильных

Категории - метод ._get_or_create_categories():
-категории общие для всех заданий и ищутся по названию
-категория, которой ещё нет, создаётся

У каждого вопроса создаются два набора вариантов ответа (WordAnswerOption.language) -
метод ._create_answer_options():
-uk - правильный перевод и 5 случайных переводов других слов файла
-en - правильное слово и 5 случайных других слов файла
uk показывается, когда вопрос задан текстом, en - когда картинкой
Порядок вариантов в наборе перемешивается на сервере при создании
и сохраняется в поле order

Изображения - метод ._create_question_images():
-скачиваются все сразу до транзакции, чтобы не держать её открытой во время сетевых запросов
-у каждого слова 2 изображения (order 0 и 1)
-если картинку не удалось скачать или ссылки нет - записывается плейсхолдер (is_placeholder = True)
-исходная ссылка сохраняется в source_url
-файл сохраняется под именем "<слово>_<order>.png"

Запись в БД - внутри одной транзакции,
чтобы задание не осталось записанным частично
Шаги получают order по порядку рядов файла, начиная с 0

Возвращает список слов задания по категориям (._get_words_list()):
[{"category": "...", "words": [{"step_id", "category", "question", "translation", "options", "images"}]}]
-категории идут в порядке первого появления в шагах
-перевод слова - правильный вариант uk
-варианты ответа отдаются вместе с языком (language)
-у изображения без файла отдаётся ссылка на плейсхолдер

Из ошибок, может подниматься ValidationError (ошибка в ряду, повтор слова,
не хватает разных слов или переводов),
а также ошибки базового импортёра
"""

import random

from django.core.files.uploadedfile import UploadedFile
from django.db.models import Prefetch
from django.templatetags.static import static
from django.db import transaction

from english.models.word_answer_option import WordAnswerOption
from english.models.english_task import EnglishTask
from english.models.english_task_step import EnglishTaskStep
from english.models.word_question import WordQuestion
from english.models.word_question_image import WordQuestionImage
from english.models.word_category import WordCategory
from english.services.exceptions import ValidationError
from english.services.task_importers.base import BaseEnglishTaskImporter
from english.services.image_downloader import ImageDownloader


class WordImporter(BaseEnglishTaskImporter):
    def __init__(self):
        
        # Указываем свои "местные" названия столбцов
        # Таким образом заменяем стандартные столбцы из самого csv файла в которых, 
        # например может быть BOM-метка, которая приведет к поднятию лишних исключений при парсинге
        self.COLUMNS = ["word", "translation", "category", "image_1", "image_2"]
        
        # Обязательные столбцы, без которых создание шагов и вопросов невозможно в принципе
        self.REQUIRED_COLUMNS = ["word", "translation", "category"]
        
        # Количество вариантов ответа в задании типа "Слова"
        # Взято из дизайн-проекта
        self.ANSWER_OPTIONS_COUNT = 6
        
        self.PLACEHOLDER_IMAGE = "english/questions_placeholder/question_placeholder.png"
    
    def import_file(
            self, 
            task_id: int, 
            file: UploadedFile,
            extra_files: dict | None = None
        ) -> list[dict[str, str]]:
        
        task, rows = super().import_file(
            task_id=task_id,
            file=file
        )
        
        # Переводы уникальные (set())
        all_translations = set()
        
        for row in rows:
            all_translations.add(row["translation"])
        
        if len(all_translations) < self.ANSWER_OPTIONS_COUNT:
            raise ValidationError(f"У файлі має бути щонайменше {self.ANSWER_OPTIONS_COUNT} різних перекладів")
        
        all_words = set()
        
        for row in rows:
            word_key = row["word"].lower()
            
            if word_key in all_words:
                raise ValidationError(
                    f"Слово «{word_key}» повторюється у файлі"
                )
            
            all_words.add(word_key)
        
        all_words = {row["word"] for row in rows}
        
        if len(all_words) < self.ANSWER_OPTIONS_COUNT:
            raise ValidationError(
                f"У файлі має бути щонайменше {self.ANSWER_OPTIONS_COUNT} різних слів"
            )
        
        # Изображения
        urls = {}
        
        for order, row in enumerate(rows):
            urls[(order, 0)] = row["image_1"]
            urls[(order, 1)] = row["image_2"]
        
        images_data = ImageDownloader().download_images(
            urls=urls
        )
        
        # Последующие действия с записью данных задания выполняем внутри транзакции
        # По разным причинам, если не удалось, например, 
        # записать один из вопросов задания - тогда вся запись задания некорректна
        # По понятным причинам это решение лучше чем оставлять частично записанное задание
        with transaction.atomic():
            # Категории
            categories = self._get_or_create_categories(task=task, rows=rows)
            
            # Создание шагов, вопросов, изображений вопросов и вариантов ответа
            for order, row in enumerate(rows):
                self._create_word_step(
                    task=task,
                    order=order,
                    row=row,
                    category=categories[row["category"]],
                    all_words=all_words,
                    all_translations=all_translations,
                    image_files=(
                        images_data[(order, 0)], # зображення 1
                        images_data[(order, 1)] # Та зображення 2 соответственно
                    )
                )
        
        return self._get_words_list(task=task)
    
    def _get_words_list(self, task: EnglishTask) -> list[dict]:
        """
        Метод, возвращающий все данные необходимые 
        клиенту после парсинга csv со словами
        """
        
        steps = task.steps.select_related(
            "category", 
            "word_question"
        ).prefetch_related(
            Prefetch("word_question__options", queryset=WordAnswerOption.objects.order_by("order")),
            Prefetch("word_question__images", queryset=WordQuestionImage.objects.order_by("order"))
        ).order_by("order")
        
        # категории групп, на в дизайне: «Диеслова», «Займенники», «Именники» и др.
        categories_groups = {}
        
        for step in steps:
            category_name = step.category.name
            
            if category_name not in categories_groups.keys():
                categories_groups[category_name] = []
            
            categories_groups[category_name].append(
                self._serialize_word(step=step)
            )
        
        result = []
        
        for category_name, words in categories_groups.items():
            result.append({
                "category": category_name,
                "words": words
            })
        
        return result
    
    def _serialize_word(self, step: EnglishTaskStep) -> dict:
        
        question = step.word_question
        options = list(question.options.all())
        correct = next(
            (option for option in options if option.is_correct and option.language == "uk"), 
            None
        )

        return {
            "step_id": step.id,
            "category": step.category.name,
            "question": {
                "id": question.id,
                "text": question.text
            },
            "translation": correct.text if correct else "",
            "options": [self._serialize_option(option) for option in options],
            "images": [self._serialize_image(image) for image in question.images.all()],
        }
    
    def _serialize_option(self, option: WordAnswerOption) -> dict:
        return {
            "id": option.id,
            "text": option.text,
            "language": option.language,
            "is_correct": option.is_correct,
            "order": option.order,
        }

    def _serialize_image(self, image: WordQuestionImage) -> dict:
        return {
            "id": image.id,
            "order": image.order,
            "url": image.image.url if image.image else static(self.PLACEHOLDER_IMAGE),
            "is_placeholder": image.is_placeholder,
            "source_url": image.source_url,
        }
    
    def _create_word_step(
            self,
            task: EnglishTask,
            order: int,
            row: dict[str, str],
            category: WordCategory,
            all_words: set[str],
            all_translations: set[str],
            image_files: tuple
        ):
        """
        Метод создания шага задания, и всех связанных записей:
        -Вопроса (модель WordQuestion) - здесь, в этом методе
        -Варианта ответа (WordAnswerOption) - метод ._create_answer_options()
        -Изображения (WordQuestionImage) - метод ._create_question_images()
        """
        
        step = EnglishTaskStep.objects.create(
            task=task,
            kind="question",
            order=order,
            category=category
        )
        
        question = WordQuestion.objects.create(
            step=step,
            text=row["word"]
        )
        
        self._create_answer_options(
            question=question,
            correct=row["translation"],
            all_options=all_translations,
            language="uk"
        )
        self._create_answer_options(
            question=question,
            correct=row["word"],
            all_options=all_words,
            language="en"
        )
        
        self._create_question_images(
            question=question,
            row=row,
            image_files=image_files
        )
    
    def _create_answer_options(
            self,
            question: WordQuestion,
            correct: str,
            language: str,
            all_options: set[str]
        ):
        
        # {correct} - специально оборачиваем правильный вариант ответа в множество
        # для возможности удаления правильного варианта ответа из выборки
        wrong_options = list(all_options - {correct})
        
        wrong_options_after_sample = random.sample(
            wrong_options,
            self.ANSWER_OPTIONS_COUNT -1 # -1 - один правильный ответ, оставшиеся 5 - неправильные
        )
        
        
        options = [
            (correct, True)
        ]
        
        for text in wrong_options_after_sample:
            options.append(
                (text, False)
            )
        
        # Сервер перемешивает неправильный варианты ответа
        # Именно сервер, чтобы нельзя было корректировать порядок вопросов
        # путём вмешательства в работу JS клиента со стороны пользователя
        random.shuffle(options)
        
        WordAnswerOption.objects.bulk_create([
            WordAnswerOption(
                question=question,
                is_correct=is_correct,
                text=text,
                language=language,
                order=option_order
            ) for option_order, (text, is_correct) in enumerate(options)
        ])
    
    def _create_question_images(
            self,
            question: WordQuestion,
            row: dict[str, str],
            image_files: tuple
        ):
        
        for img_index, file in enumerate(image_files):
            # Отдельно запишем файла
            # с еще одной проверкой
            question_image = WordQuestionImage(
                source_url=row[f"image_{img_index +1}"],
                order=img_index,
                is_placeholder=True if file is None else False,
                question=question,
            )
            
            if file is not None:
                question_image.image.save(
                    f"{question.text}_{img_index}.png",
                    file,
                    # Отдельно сохраним через save
                    # всю инфу сразу
                    save=False
                )
            
            question_image.save()
    
    def _parse_row(
            self, 
            row: list[str], 
            line_num: int
        ) -> dict[str, str]:
        """
        Парс конкретного ряда вынесен в отдельный метод,
        по причине нахождения здесь свойственных только рядок проверок
        
        line_num передан для удобного вывода ряда, 
        на котором csv.reader находится при выводе ошибки
        
        Из ошибок, может подниматься ValidationError
        """
        
        # Пустой ли ряд
        if not any(cell.strip() for cell in row):
            raise ValidationError(f"Рядок {line_num}: порожній рядок")
        
        # Ряды должны быть одной длины
        # В противном случае zip() не запишет часть информации
        # Это приведет к поднятию лишних исключений уже при работе заданий
        if len(row) != len(self.COLUMNS):
            raise ValidationError(f"Рядок {line_num}: рядок має бути довжини {len(self.COLUMNS)}")
        
        data = {}
        
        for column, cell in zip(self.COLUMNS, row):
            data[column] = cell.strip()
        
        for column in self.REQUIRED_COLUMNS:
            # Проверяем, заполнена ли клетка в ряду
            # Если даже одна клетка не заполнена - весь csv не принимается
            if not data[column]:
                raise ValidationError(f"Рядок {line_num}: не заповнене поле «{column}»")
        
        data["category"] = data["category"].lower()
        
        return data
    
    def _get_or_create_categories(
        self, 
        task: EnglishTask,
        rows: list[dict[str, str]]
    ) -> dict[str, WordCategory]:
        
        categories_names = list(
            dict.fromkeys(row["category"] for row in rows)
        )
        
        categories = {}
        
        for order, name in enumerate(categories_names):
            category, _ = WordCategory.objects.get_or_create(
                task=task,
                name=name,
                defaults={"order": order}
            )
            categories[name] = category
            
        return categories
