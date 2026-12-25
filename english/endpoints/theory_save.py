"""
Сохранение блоков теории задания

Маршрут:
POST tasks/<task_id>/theory/
(name="english:api:api_save_theory")

Доступ - admin

Принимает все изменения режима редактирования теории одним запросом:
-изменение, создание и удаление блоков
-прикрепление существующих блоков
-порядок блоков и задания, к которым они прикреплены
-новые и удалённые картинки

Данные приходят обычной отправкой формы (multipart/form-data),
проверяет их набор форм TheoryBlockFormSet (get_theory_formset)

Ответ - всегда переадресация на страницу задания,
обновлённые блоки подтягиваются уже из её контекста
Исключение - задание не найдено: 404

Ошибки передаются через messages, при любой из них не сохраняется ничего:
-ошибка в полях формы - метод ._get_formset_error()
-ошибка сервиса (NotFoundError, ValidationError) - текст из error.message

Методы:
-._get_changes(formset) - переводит формы в данные для TheoryEditService.save():
    -blocks - блоки, которые остаются в задании
    -deleted_ids - id блоков, отмеченных на удаление
    (новый блок, удалённый ещё до сохранения, никуда не попадает)
-._get_formset_error(formset) - текст первой ошибки, с номером блока,
если его порядок известен: «Блок 2: ...»

Как различаются блоки в blocks:
-id указан - блок уже есть в этом задании
-attached_id указан - существующий блок, который прикрепляется к заданию
-оба None - новый блок

id берётся из cleaned_data["id"], а не из form.instance.pk:
у блока из чужого задания form.instance пустой,
и вместо ошибки он сохранился бы как новый
"""

from django.contrib import messages
from django.forms import BaseModelFormSet
from django.http import Http404, HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.utils.decorators import method_decorator
from django.views import View

from WorldIT.decorators import required_type
from english.forms.theory_edit import get_theory_formset
from english.services.exceptions import NotFoundError, ValidationError
from english.services.theory_edit import TheoryEditService


@method_decorator(
    required_type(["admin"]),
    name="dispatch"
)
class TheorySaveEndpoint(View):
    http_method_names = ["post"]
    
    def post(
            self,
            request: HttpRequest,
            task_id: int
        ) -> HttpResponseRedirect:
        
        try:
            service = TheoryEditService(task_id=task_id)
        except NotFoundError:
            raise Http404
        
        task_url = service.task.get_absolute_url()
        
        formset = get_theory_formset(
            task=service.task,
            data=request.POST,
            files=request.FILES
        )
        
        if not formset.is_valid():
            messages.error(request, self._get_formset_error(formset=formset))
            return redirect(task_url)
        
        blocks, deleted_ids = self._get_changes(formset=formset)
        
        try:
            service.save(
                blocks=blocks,
                deleted_ids=deleted_ids
            )
            
        except (NotFoundError, ValidationError) as error:
            messages.error(request, error.message)
        
        return redirect(task_url)
    
    def _get_changes(
            self, 
            formset: BaseModelFormSet
        ) -> tuple[list[dict], list[int]]:
        
        blocks = []
        deleted_ids = []
        
        for form in formset.forms:
            data = form.cleaned_data
            
            if not data:
                continue
            
            theory = data.get("id")
            theory_id = theory.pk if theory else None
            
            if data.get("DELETE"):
                
                if theory_id is not None:
                    deleted_ids.append(theory_id)
                
                continue
            
            blocks.append({
                "id": theory_id,
                "attached_id": data.get("attached_id") if theory_id is None else None,
                "title": data["title"],
                "text": data["text"],
                "order": data["order"],
                "images": [image for image in data.get("images") or [] if image],
                "deleted_image_ids": data.get("deleted_images") or [],
                "task_ids": {task.pk for task in data.get("tasks") or []}
            })
        
        return blocks, deleted_ids
    
    def _get_formset_error(self, formset: BaseModelFormSet) -> str:
        
        non_form_errors = formset.non_form_errors()
        
        if non_form_errors:
            return non_form_errors[0]
        
        for form in formset.forms:
            if not form.errors or form.cleaned_data.get("DELETE"):
                continue
            
            error = next(iter(form.errors.values()))[0]
            order = str(form["order"].value())
            
            if order.isdigit():
                return f"Блок {int(order) + 1}: {error}"
            
            return error
        
        return "Не вдалося зберегти теорію"
