from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.timezone import localdate

from records.models import Category, FinancialRecord
from users.models import User


class Command(BaseCommand):
    help = "Insert synthetic reporting examples into an empty local ledger."

    @transaction.atomic
    def handle(self, **options):
        if FinancialRecord.all_objects.exists():
            self.stdout.write("Ledger already contains records. Skipping.")
            return
        user, created = User.objects.get_or_create(
            email="demo@example.invalid", defaults={"name": "Demo", "is_active": False}
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        category, _ = Category.objects.get_or_create(name="Demo")
        FinancialRecord.objects.bulk_create([
            FinancialRecord(
                amount=Decimal(i + 1), type="expense" if i % 2 else "income",
                created_by=user, category=category, date=localdate() - timedelta(days=i),
            )
            for i in range(50)
        ])
        self.stdout.write("Created 50 synthetic records.")
