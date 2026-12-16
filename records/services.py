from rest_framework.exceptions import NotFound
from .models import FinancialRecord, Category


class RecordService:
    @staticmethod
    def visible_to(user):
        records = FinancialRecord.objects.select_related("category", "created_by")
        return records if user.is_analyst else records.filter(created_by=user)

    @staticmethod
    def get_by_id(pk: int, user) -> FinancialRecord:
        try:
            return RecordService.visible_to(user).get(pk=pk)
        except FinancialRecord.DoesNotExist:
            raise NotFound(f"Financial record with id={pk} not found.")

    @staticmethod
    def create(validated_data: dict, user) -> FinancialRecord:
        return FinancialRecord.objects.create(created_by=user, **validated_data)

    @staticmethod
    def update(record: FinancialRecord, validated_data: dict) -> FinancialRecord:
        for attr, value in validated_data.items():
            setattr(record, attr, value)
        record.save()
        return record

    @staticmethod
    def soft_delete(record: FinancialRecord) -> None:
        record.soft_delete()


class CategoryService:
    @staticmethod
    def get_all():
        return Category.objects.all()

    @staticmethod
    def get_by_id(pk: int) -> Category:
        try:
            return Category.objects.get(pk=pk)
        except Category.DoesNotExist:
            raise NotFound(f"Category with id={pk} not found.")

    @staticmethod
    def create(validated_data: dict) -> Category:
        return Category.objects.create(**validated_data)

    @staticmethod
    def update(category: Category, validated_data: dict) -> Category:
        for attr, value in validated_data.items():
            setattr(category, attr, value)
        category.save()
        return category

    @staticmethod
    def delete(category: Category) -> None:
        category.delete()