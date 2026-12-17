"""

"""

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import F, Max, QuerySet

from english.models import EnglishTask, Theory, TheoryImage
from english.services.exceptions import NotFoundError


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
            if block["id"] is None
        ]
        
        with transaction.atomic():
            EnglishTask.objects.select_for_update().get(pk=self.task.pk)
            
            # Получаем картинки TheoryImage, чтобы не оставлять их в медиа сервера
            file_names = self._delete_blocks(
                deleted_ids=deleted_ids)
            
            self._shift_orders(
                blocks_count=len(ordered_blocks))
            
            file_names += self._update_blocks(
                blocks=existing_blocks)
            
            for order, block in new_blocks:
                self._create_block(block=block, order=order)
            
            transaction.on_commit(
                lambda: self._delete_files(file_names=file_names)
            )
    
    def _create_block(self, block: dict, order: int) -> Theory:
        
        theory = Theory.objects.create(
            task=self.task,
            title=block["title"],
            text=block["text"],
            order=order
        )
        
        self._create_images(
            theory=theory, 
            images=block["images"]
        )
        
        return theory
    
    def _update_blocks(
            self, 
            blocks: list[tuple[int, dict]]
        ) -> list[str]:
        
        theories = Theory.objects.filter(
            task=self.task,
            pk__in=[block["id"] for _, block in blocks]
        ).in_bulk()
        
        file_names = []
        
        for order, block in blocks:
            theory = theories.get(block["id"])
            
            if theory is None:
                raise NotFoundError("Блок теорії не знайдено")
            
            theory.title = block["title"]
            theory.text = block["text"]
            theory.order = order
            
            file_names += self._delete_images(
                theory=theory,
                image_ids=block["deleted_image_ids"]
            )
            
            self._create_images(
                theory=theory, 
                images=block["images"])
        
        Theory.objects.bulk_update(
            theories.values(),
            ["title", "text", "order"]
        )
        
        return file_names
    
    def _delete_blocks(self, deleted_ids: list[int]) -> list[str]:
        
        theories = Theory.objects.filter(
            task=self.task,
            pk__in=deleted_ids
        )
        
        file_names = self._get_file_names(
            images=TheoryImage.objects.filter(theory__in=theories)
        )
        
        theories.delete()
        
        return file_names
    
    def _shift_orders(self, blocks_count: int):
        
        theories = Theory.objects.filter(task=self.task)
        
        last_order = theories.aggregate(
            last_order=Max("order")
        )["last_order"]
        
        if last_order is None:
            return
        
        theories.update(
            order=F("order") + last_order + 1 + blocks_count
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
