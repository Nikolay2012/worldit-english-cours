"""
Базовый обработчик шага задания

Задаёт общий интерфейс для всех видов шагов:
каждый вид шага (вопрос, предложение и т.д.) наследует этот класс
и реализует методы по-своему

Методы интерфейса:
-.get_step_data(step, seed, correct_count) - собрать данные шага для отправки клиенту
    -seed - строка для детерминированной случайности, TaskRunner передаёт "<id студента>:<id шага>",
    для персонала - None
    -correct_count - сколько правильных ответов студент уже дал на этот шаг
    Обработчик может не использовать seed и correct_count, если ему они не нужны
-.check(step, data) - проверить ответ пользователя, вернуть True или False
-.save_answer_details(answer, step, data) - записать подробности ответа студента
в StudentAnswer (вызывается после .check(), данные уже проверены)
-.get_list_item(step) - данные шага для боковой панели на странице задания
(«Список слів», «Список речень» / «Історія відповідей»)

Если наследник не реализовал метод,
при вызове поднимется NotImplementedError

Ядро прохождения TaskRunner работает только с этим интерфейсом
и не знает, какой именно обработчик перед ним
Конкретный обработчик выбирается в StepHandlerRegistry по виду шага (kind)

Реализации:
-QuestionHandler - шаг с вопросом и вариантами ответа (kind = "question")
-SentenceHandler - шаг с предложением «Скласти» или «Доповнити» (kind = "sentence")

Новый вид шага: наследник этого класса со всеми четырьмя методами
и строка в StepHandlerRegistry
"""

from english.models.english_task_step import EnglishTaskStep
from english.models.student_answer import StudentAnswer


class StepHandler:
    
    # Метод получения данных шага, если угодно «сериализации»
    # Реализуется QuestioHandler, SentencesHandler и прочими
    def get_step_data(
            self, 
            step: EnglishTaskStep,
            seed: str | None = None,
            correct_count: int = 0
        ) -> dict:
        
        raise NotImplementedError
    
    # Метод анализа предоставленного пользователем (админом/студентом/ментором) ответа
    # Реализуется QuestioHandler, SentencesHandler и прочими
    def check(self, step: EnglishTaskStep, data: dict) -> bool:
        raise NotImplementedError
    
    # Метод записи данных ответа студента, 
    # а именно - с какими WordAnswerOption's связан StudentAnswer
    def save_answer_details(
            self, 
            answer: StudentAnswer, 
            step: EnglishTaskStep, 
            data: dict
        ):
        
        raise NotImplementedError
    
    # Метод получения данных элемента задания
    # К примеру - в QuestionHandler получается пара: слово - перевод
    # Используется при отображение прогресса в задании
    def get_list_item(self, step: EnglishTaskStep) -> dict:
        raise NotImplementedError
