"""
Обработчик шага задания с вопросом и вариантами ответа (kind = "question")

Используется ядром прохождения TaskRunner через реестр StepHandlerRegistry
Сейчас используется в заданиях типа "Слова"

Реализует методы интерфейса StepHandler:
-.get_step_data() - сборка данных шага для клиента
-.check() - проверка ответа пользователя
-.save_answer_details() - запись выбранного варианта в ответ студента (selected_options)
-.get_list_item() - данные слова для списка слов (слово, перевод, картинки)

Сборка шага - метод .get_step_data(step, seed, correct_count):
-Для слова строится план из 6 показов - метод ._get_prompt_plan()
-Какой показ из плана выдать, зависит от количества правильных ответов на это слово:
plan[correct_count % длина плана]
Так каждый правильный ответ переводит студента к следующему виду вопроса
-Без seed (персонал) всегда выдаётся первый показ плана
-Варианты ответа перемешиваются на сервере
-Клиенту уходят только id и текст вариантов, без is_correct

План показов - метод ._get_prompt_plan():
-2 картинки (PROMPT_IMAGES_COUNT) и 4 текстовых показа (PROMPT_TEXT_PLAN: 2 en и 2 uk)
-картинки - только настоящие, не плейсхолдеры, по полю order, не больше 2 -
метод ._get_prompt_images()
-если настоящих картинок меньше 2, недостающие заменяются текстовыми показами
случайного вида (en или uk)
-тексты и картинки перемешиваются, затем картинки расставляются в промежутки между текстами:
    -в одном промежутке не больше одной картинки, поэтому картинки не идут подряд
    -картинки не могут одновременно стоять первой и последней в плане
-случайность план берёт из seed (random.Random(seed)),
TaskRunner передаёт seed = "<id студента>:<id шага>",
поэтому у одного студента план слова не меняется между запросами,
а у разных студентов он разный

Виды показа и варианты ответа - метод ._get_variant_data():
-"image" - вопрос картинкой, варианты en (английские слова)
-"en" - вопрос английским словом, варианты uk (переводы)
-"uk" - вопрос украинским словом (правильный uk вариант), варианты en
-Набор вариантов считается целым, если в нём минимум 2 варианта
и ровно один правильный - метод ._get_options()
-Если для выбранного вида набор не целый,
показ заменяется на вопрос английским словом с вариантами uk

Проверка ответа - метод .check():
-От клиента приходит {"option_id": ...}
-Вариант ищется только среди вариантов этого вопроса (обоих языков) - метод ._get_option()
-Возвращается is_correct выбранного варианта

Список слов - метод .get_list_item():
-step_id, слово, перевод, картинки (order, url, is_placeholder)
-перевод берётся из правильного варианта uk, если его нет - пустая строка
-у картинки без файла url = None

Из ошибок, может подниматься ValidationError:
-у шага нет вопроса (WordQuestion)
-варианты ответа повреждены: не целый ни выбранный набор, ни запасной uk
-option_id не передан или не число
-вариант ответа не принадлежит вопросу этого шага
"""

import random
from itertools import combinations

from english.models.word_answer_option import WordAnswerOption
from english.models.english_task_step import EnglishTaskStep
from english.models.word_question import WordQuestion
from english.models.student_answer import StudentAnswer
from english.services.exceptions import ValidationError
from english.services.step_handlers.base import StepHandler


class QuestionHandler(StepHandler):
    
    PROMPT_IMAGES_COUNT = 2
    PROMPT_TEXT_PLAN = ["en", "en", "uk", "uk"]
    PROMPT_TEXT_KINDS = ["en", "uk"]
    
    # Реализуем super().get_step_data() 
    # (слово «реализуем» здесь лишь условное, имитируем интерфейсы)
    def get_step_data(
            self, 
            step: EnglishTaskStep,
            seed: str | None = None,
            correct_count: int = 0
        ) -> dict:
        
        try:
            question: WordQuestion = step.word_question
        except WordQuestion.DoesNotExist as error:
            raise ValidationError(
                "Питання цього кроку відсутнє"
            ) from error
        
        prompt_plan = self._get_prompt_plan(
            question=question,
            seed=seed
        )
        variant = prompt_plan[
            correct_count % len(prompt_plan)
        ] if seed else prompt_plan[0]
        
        # На случай, еесли варианты ответа битые
        # пример ситации: выпала картинка, но английского правильного варианта нету
        # никто не будет показвать украинские ответы для картинки
        # будет в таком случае в вопросе показано английское слово
        # с украинскими ответами
        # это логично, и не сбавит сложности при повреждении ответов, 
        # и задание можно будет пройти
        data = self._get_variant_data(
            question=question,
            variant=variant
        ) or self._get_variant_data(
            question=question,
            variant=("en", None)
        )
        
        if data is None:
            raise ValidationError(
                "Варіанти відповіді цього кроку пошкоджені або відсутні"
            )
        
        prompt, answer_options = data
        random.shuffle(answer_options)
        
        return {
            "id": step.id,
            "kind": step.kind,
            "prompt": prompt,
            "options": [
                {"id": option.id, "text": option.text}
                for option in answer_options
            ]
        }
    
    def check(self, step: EnglishTaskStep, data: dict) -> bool:
        
        return self._get_option(
            step=step, 
            data=data
        ).is_correct
    
    def save_answer_details(
            self, 
            answer: StudentAnswer, 
            step: EnglishTaskStep, 
            data: dict
        ):
        
        answer.selected_options.set(
            [
                self._get_option(step=step, data=data)
            ]
        )
    
    def get_list_item(self, step: EnglishTaskStep) -> dict:
        
        question: WordQuestion = step.word_question
        translation = ""
        
        for option in question.options.all():
            # потому что берем только правильный переводы
            # иначе в списке слов может отобразиться английское слово в столбце "перевода"
            if option.is_correct and option.language == "uk":
                translation = option.text
                
                break
        
        return {
            "step_id": step.id,
            "text": question.text,
            "translation": translation,
            "images": [
                {
                    "order": image.order,
                    "url": image.image.url if image.image else None,
                    "is_placeholder": image.is_placeholder
                }
                for image in question.images.all()
            ]
        }
    
    def _get_option(
            self, 
            step: EnglishTaskStep, 
            data: dict
        ) -> WordAnswerOption:
        
        try:
            option_id = int(data.get("option_id"))
        except Exception as error:
            raise ValidationError(
                "Некоректний варіант відповіді"
            ) from error
            
        option: WordAnswerOption = step.word_question.options.filter(
            pk=option_id
        ).first()
        
        if option is None:
            raise ValidationError(
                "Варіант відповіді не належить цьому кроку завдання"
            )
            
        return option
    
    def _get_options(
        self, 
        question: WordQuestion, 
        language: str
    ) -> list[WordAnswerOption] |None:
        
        options = [
            option for option in question.options.all()
            if option.language == language
        ]
        
        correct_count = sum(
            1 for option in options if option.is_correct
        )
        
        if len(options) < 2 or correct_count != 1:
            return None
        
        return options
    
    # Сборка плана вопроса для студента
    # В заданиях "Слова" должен быть план вопросов: две картинки, два англ. слова, два укр. слова
    # Чтобы избежать повторов одних и тех же картинок подряд, и сделать прохождение разнообразнее
    # План записывается в формате: 
    # [
    #     ("image", <WordQuestionImage: order=1>),
    #     ("en", None),
    #     ("en", None),
    #     ("uk", None),
    #     ("image", <WordQuestionImage: order=0>),
    #     ("uk", None),
    # ]
    def _get_prompt_plan(
            self, 
            question: WordQuestion,
            seed: str | None
        ) -> dict:
        
        random_number_generator = random.Random(seed)
        images = [
            ("image", image)
            for image in self._get_prompt_images(question=question)
        ]
        
        texts = [
            (kind, None) for kind in self.PROMPT_TEXT_PLAN
        ]
        
        texts += [
            (random_number_generator.choice(self.PROMPT_TEXT_KINDS), None)
            for i in range(self.PROMPT_IMAGES_COUNT - len(images))
        ]
        
        random_number_generator.shuffle(texts)
        random_number_generator.shuffle(images)
        
        # 
        last_gap = len(texts)
        
        gap_variants = [
            gaps
            # combinations возвращает все возможные сочетания, 
            # без вопторов и всегда в одном и том же порядке
            # range(last_gap +1) - диапазон, в котором будут браться числа для комбинаций
            # len(images) - количество чисел в комбинации (для картинок, 
            # на момент написания комментария 01.12.2026 - это 2, 
            # то есть 2 картинки для одной выборки слова)
            for gaps in combinations(range(last_gap + 1), len(images))
            # Картинки не могут быть поставлены на первое и последнее место выборки
            if not (0 in gaps and last_gap in gaps)
        ]
        
        image_gaps = set(
            random_number_generator.choice(gap_variants)
        )
        
        plan = []
        images_iterator = iter(images)
        
        # Щелей на одну больше, чем текстов: перед каждым текстом и одна после последнего
        # Например, 4 текста - 5 щелей: _ t _ t _ t _ t _
        for gap in range(len(texts) +1):
            if gap in image_gaps:
                # Добираем следующую картинку в промежутки между словами uk и en вариантов
                plan.append(
                    next(images_iterator)
                )
            
            if gap < len(texts):
                plan.append(texts[gap])
        
        return plan
    
    def _get_prompt_images(self, question: WordQuestion) -> list:
        
        # Выбираем картинки, 
        # отсортированные в указанном по полю order порядке
        images = sorted(
            (
                image for image in question.images.all()
                if not image.is_placeholder and image.image
            ),
            key=lambda image: image.order
        )
        
        # Отбираем только необходимое количество картинок
        # на момент написания комментария (29.11.2026) - это 2 картинки
        return images[:self.PROMPT_IMAGES_COUNT]
    
    def _get_variant_data(
        self,
        question: WordQuestion,
        variant: tuple
    ) -> tuple[dict, list[WordAnswerOption]] | None:
        
        kind, image = variant
        
        # Если вопрос задан в виде картинки, то запрашиваются ответы на английском
        if kind == "image":
            options = self._get_options(
                question=question, 
                language="en"
            )
            
            if options is None:
                return None
            
            return {
                "kind": "image", 
                "url": image.image.url
            }, options
        
        # Если вопрос задан в виде украинского слова, то запрашиваются ответы на английском
        if kind == "uk":
            uk_options = self._get_options(
                question=question, 
                language="uk"
            )
            
            options = self._get_options(
                question=question, 
                language="en"
            )
            
            if uk_options is None or options is None:
                return None
            
            translation = next(
                option.text for option in uk_options if option.is_correct
            )
            
            return {
                "kind": "text", 
                "text": translation
            }, options
        
        # Если вопрос задан в виде английского слова, то запрашиваются ответы на украинском
        options = self._get_options(
            question=question, 
            language="uk"
        )
        
        if options is None:
            return None
        
        return {
            "kind": "text", 
            "text": question.text
        }, options
