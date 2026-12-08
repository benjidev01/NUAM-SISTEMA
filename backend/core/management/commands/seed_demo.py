import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from core.domain import validate_details
from core.models import Broker, FactorDetail, Instrument, Profile, Qualification


class Command(BaseCommand):
    help = 'Crea datos ficticios y cuentas de dos corredoras. No modifica cuentas existentes.'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        password = os.getenv('DEMO_PASSWORD', '')
        if len(password) < 12:
            raise CommandError('Define DEMO_PASSWORD de al menos 12 caracteres.')
        for name, prefix in [('Corredora Alfa', 'alfa'), ('Corredora Beta', 'beta')]:
            broker, _ = Broker.objects.get_or_create(name=name)
            for suffix, role in [('operador', 'editor'), ('admin', 'admin'), ('auditor', 'auditor')]:
                user, created = get_user_model().objects.get_or_create(username=f'{prefix}_{suffix}')
                if created:
                    user.set_password(password)
                    user.save()
                Profile.objects.get_or_create(user=user, defaults={'broker': broker, 'role': role})
        instrument, _ = Instrument.objects.get_or_create(symbol='CHILE', defaults={'market': 'Acciones'})
        record, created = Qualification.objects.get_or_create(broker=None, instrument=instrument, year=2026, sequence=10001, defaults={'mode': 'amounts', 'payment_date': '2026-11-30', 'dividend': '1', 'historical_value': '100', 'description': 'Dato oficial ficticio para la demostración'})
        if created:
            values = ['192770580', '64161878', '0', '111812860'] + ['0'] * 26
            FactorDetail.objects.bulk_create([FactorDetail(qualification=record, **row) for row in validate_details('amounts', values)])
        self.stdout.write('Datos ficticios disponibles. Cuentas alfa/beta: operador, admin y auditor.')
