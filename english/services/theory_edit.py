"""
Сохранение теории задания: создание, изменение, удаление
и прикрепление блоков, их картинки и порядок
Чтением занимается TheoryService (services/theory.py)

Содержимое блока (title, text, картинки) общее для всех заданий,
порядок в каждом задании свой (TaskTheory.order)
Поэтому правка блока видна во всех его заданиях, а перестановка - только в текущем

TheoryEditService(task_id) - задание ищется среди заданий курсов английского,
не найдено - NotFoundError

.save(blocks, deleted_ids)
blocks - блоки, которые остаются в задании:
-id - блок уже есть в задании
-attached_id - существующий блок, который прикрепляется к заданию
(оба None - новый блок)
-title, text
-order - нужен только для сортировки, итоговый порядок сервис выставляет сам: 0, 1, 2...
-images - новые картинки
-deleted_image_ids - id удаляемых картинок
-task_ids - задания урока, к которым прикреплён блок
deleted_ids - id блоков, которые убираются из задания

Порядок сохранения (одна транзакция, при любой ошибке не меняется ничего):
1) блокировка заданий урока и блоков теории - ._lock_tasks(), ._lock_theories()
2) открепление удалённых блоков - ._unlink_blocks()
3) сдвиг порядка оставшихся - ._shift_orders()
4) прикрепление существующих - ._attach_blocks()
5) изменение блоков - ._update_blocks()
6) создание новых - ._create_block()
7) связи с другими заданиями урока - ._sync_task_links()
8) после коммита - удаление файлов картинок из media

Удаление блока:
-убирается только связь с текущим заданием
-если связей больше не осталось, удаляется и сам блок с картинками

Прикрепление существующего блока:
-доступны только блоки того же курса, иначе NotFoundError
-один блок указан в запросе дважды - ValidationError

Связи с другими заданиями (._sync_task_links()):
-меняются только в пределах урока, задания других уроков не затрагиваются
-в другом задании блок добавляется в конец
-текущее задание здесь не участвует: убрать из него блок можно только удалением

Зачем сдвигать порядок (._shift_orders()):
порядок уникален в пределах задания, и при перестановке двух блоков
новое значение одного совпало бы со старым значением другого
Поэтому сначала все значения уводятся выше итоговых

Зачем блокировки:
-задания - прикрепление меняет порядок и в соседних заданиях урока
-блоки - один и тот же блок могут сохранять одновременно из разных уроков
Записи блокируются в порядке pk, чтобы два запроса не заблокировали друг друга
"""

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import F, Max, Q, QuerySet

from english.models.english_task import EnglishTask
from english.models.task_theory import TaskTheory
from english.models.theory import Theory
from english.models.theory_image import TheoryImage
from english.services.exceptions import NotFoundError, ValidationError
from english.services.theory import TheoryService


class TheoryEditService:
    
    def __init__(self, task_id: int):
        self.task = self._get_task(task_id=task_id)
    
    def save(
            self,
            blocks: list[dict],
            deleted_ids: list[int]
        ):
        
        # сортируем пришедшие блоки теории по order
        ordered_blocks = sorted(
            blocks, 
            key=lambda block: block["order"]
        )
        
        # Отбираем измененные блоки и созданные
        existing_blocks = [
            (order, block)
            for order, block in enumerate(ordered_blocks)
            if block["id"] is not None
        ]
        
        new_blocks = [
            (order, block)
            for order, block in enumerate(ordered_blocks)
            if block["id"] is None and block["attached_id"] is None
        ]
        
        attached_blocks = [
            (order, block)
            for order, block in enumerate(ordered_blocks)
            if block["attached_id"] is not None
        ]
        
        theory_ids = [
            block["id"] for _, block in existing_blocks
        ]
        theory_ids += [block["attached_id"] for _, block in attached_blocks]
        
        if len(theory_ids) != len(set(theory_ids)):
            raise ValidationError("Один і той самий блок теорії додано двічі")
        
        lesson_task_ids = self._get_lesson_task_ids()
        
        with transaction.atomic():
            self._lock_tasks(task_ids=lesson_task_ids)
            self._lock_theories(theory_ids=theory_ids + deleted_ids)
            
            # Получаем картинки TheoryImage, чтобы не оставлять их в медиа сервера
            file_names = self._unlink_blocks(
                theory_ids=deleted_ids)
            
            self._shift_orders(
                blocks_count=len(ordered_blocks))
            
            existing_blocks += self._attach_blocks(
                blocks=attached_blocks)
            
            file_names += self._update_blocks(
                blocks=existing_blocks)
            
            theory_ids_by_order = {
                order: block["id"] for order, block in existing_blocks
            }
            
            for order, block in new_blocks:
                theory_ids_by_order[order] = self._create_block(block=block, order=order).pk
            
            self._sync_task_links(
                blocks=[
                    (theory_ids_by_order[order], block["task_ids"])
                    for order, block in enumerate(ordered_blocks)
                ],
                lesson_task_ids=lesson_task_ids
            )
            
            transaction.on_commit(
                lambda: self._delete_files(file_names=file_names)
            )
    
    def _create_block(self, block: dict, order: int) -> Theory:
        
        theory = Theory.objects.create(
            title=block["title"],
            text=block["text"]
        )
        
        TaskTheory.objects.create(
            task=self.task,
            theory=theory,
            order=order
        )
        
        self._create_images(
            theory=theory, 
            images=block["images"]
        )
        
        return theory
    
    def _attach_blocks(
            self,
            blocks: list[tuple[int, dict]]
        ) -> list[tuple[int, dict]]:
        
        if not blocks:
            return []
        
        attached_ids = {block["attached_id"] for _, block in blocks}
        
        available_ids = set(
            TheoryService(task=self.task).get_course_theories().filter(
                pk__in=attached_ids
            ).values_list("pk", flat=True)
        )
        
        if attached_ids - available_ids:
            raise NotFoundError("Блок теорії не знайдено")
        
        linked_ids = set(
            TaskTheory.objects.filter(
                task=self.task,
                theory_id__in=attached_ids
            ).values_list("theory_id", flat=True)
        )
        
        TaskTheory.objects.bulk_create([
            TaskTheory(
                task=self.task,
                theory_id=block["attached_id"],
                order=order
            ) for order, block in blocks
            if block["attached_id"] not in linked_ids
        ])
        
        return [
            (order, {**block, "id": block["attached_id"]})
            for order, block in blocks
        ]
    
    def _update_blocks(
            self, 
            blocks: list[tuple[int, dict]]
        ) -> list[str]:
        
        links = {
            link.theory_id: link
            for link in TaskTheory.objects.filter(
                task=self.task,
                theory_id__in=[block["id"] for _, block in blocks]
            ).select_related("theory")
        }
        
        theories = []
        file_names = []
        
        for order, block in blocks:
            link = links.get(block["id"])
            
            if link is None:
                raise NotFoundError("Блок теорії не знайдено")
            
            link.order = order
            
            theory = link.theory
            theory.title = block["title"]
            theory.text = block["text"]
            theories.append(theory)
            
            file_names += self._delete_images(
                theory=theory,
                image_ids=block["deleted_image_ids"]
            )
            
            self._create_images(
                theory=theory, 
                images=block["images"])
        
        TaskTheory.objects.bulk_update(links.values(), ["order"])
        Theory.objects.bulk_update(theories, ["title", "text"])
        
        return file_names
    
    def _unlink_blocks(self, theory_ids: list[int]) -> list[str]:
        
        TaskTheory.objects.filter(
            task=self.task,
            theory_id__in=theory_ids
        ).delete()
        
        orphans = Theory.objects.filter(
            pk__in=theory_ids,
            theory_links__isnull=True
        )
        
        file_names = self._get_file_names(
            images=TheoryImage.objects.filter(theory__in=orphans)
        )
        
        orphans.delete()
        
        return file_names
    
    def _shift_orders(self, blocks_count: int):
        
        links = TaskTheory.objects.filter(task=self.task)
        
        last_order = links.aggregate(
            last_order=Max("order")
        )["last_order"]
        
        if last_order is None:
            return
        
        links.update(
            order=F("order") + last_order + 1 + blocks_count
        )
    
    def _sync_task_links(
            self,
            blocks: list[tuple[int, set[int]]],
            lesson_task_ids: set[int]
        ):
        
        other_task_ids = lesson_task_ids - {self.task.pk}
        
        desired = [
            (theory_id, task_id)
            for theory_id, task_ids in blocks
            for task_id in sorted(task_ids & other_task_ids)
        ]
        
        existing = set(
            TaskTheory.objects.filter(
                theory_id__in=[theory_id for theory_id, _ in blocks],
                task_id__in=other_task_ids
            ).values_list("theory_id", "task_id")
        )
        
        removed = existing - set(desired)
        
        if removed:
            query = Q()
            
            for theory_id, task_id in removed:
                query |= Q(theory_id=theory_id, task_id=task_id)
            
            TaskTheory.objects.filter(query).delete()
        
        added = [link for link in desired if link not in existing]
        
        if not added:
            return
        
        next_orders = self._get_next_orders(
            task_ids={task_id for _, task_id in added}
        )
        
        new_links = []
        
        for theory_id, task_id in added:
            new_links.append(TaskTheory(
                task_id=task_id,
                theory_id=theory_id,
                order=next_orders[task_id]
            ))
            
            next_orders[task_id] += 1
        
        TaskTheory.objects.bulk_create(new_links)
    
    def _get_next_orders(self, task_ids: set[int]) -> dict[int, int]:
        
        last_orders = dict(
            TaskTheory.objects.filter(
                task_id__in=task_ids
            ).values("task_id").annotate(
                last_order=Max("order")
            ).values_list("task_id", "last_order")
        )
        
        return {
            task_id: last_orders.get(task_id, -1) + 1
            for task_id in task_ids
        }
    
    def _get_lesson_task_ids(self) -> set[int]:
        
        lesson_tasks = TheoryService(task=self.task).get_lesson_tasks()
        
        return set(lesson_tasks.values_list("pk", flat=True)) | {self.task.pk}
    
    def _lock_tasks(self, task_ids: set[int]):
        
        list(
            EnglishTask.objects.select_for_update().filter(
                pk__in=task_ids
            ).order_by("pk").values_list("pk", flat=True)
        )
    
    def _lock_theories(self, theory_ids: list[int]):
        
        list(
            Theory.objects.select_for_update().filter(
                pk__in=theory_ids
            ).order_by("pk").values_list("pk", flat=True)
        )
    
    def _create_images(self, theory: Theory, images: list):
        
        if not images:
            return
        
        last_order = theory.images.aggregate(
            last_order=Max("order")
        )["last_order"]
        
        start_order = 0 if last_order is None else last_order + 1
        
        TheoryImage.objects.bulk_create([
            TheoryImage(
                theory=theory,
                image=image,
                order=start_order + index
            ) for index, image in enumerate(images)
        ])
    
    def _delete_images(
            self,
            theory: Theory, 
            image_ids: list[int]
        ) -> list[str]:
        
        images = theory.images.filter(pk__in=image_ids)
        file_names = self._get_file_names(images=images)
        
        images.delete()
        
        return file_names
    
    def _get_file_names(self, images: QuerySet) -> list[str]:
        
        return list(
            images.exclude(
                image__isnull=True
            ).exclude(
                image=""
            ).values_list("image", flat=True)
        )
    
    def _delete_files(self, file_names: list[str]):
        
        # удаление файлов картинок, а не их записей в БД
        for name in file_names:
            default_storage.delete(name)
    
    def _get_task(self, task_id: int) -> EnglishTask:
        
        task = EnglishTask.objects.filter(
            pk=task_id,
            lesson__module__course__english__isnull=False
        ).first()
        
        if task is None:
            raise NotFoundError("Завдання не знайдено")
        
        return task