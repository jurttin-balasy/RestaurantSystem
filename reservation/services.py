from datetime import datetime, timedelta
from django.db import transaction
from django.utils import timezone

from restaurant.models import Table
from .models import Reservation


def complete_expired_reservations():
    now = timezone.now()
    if timezone.is_aware(now):
        now = timezone.localtime(now)

    active_reservations = Reservation.objects.filter(
        status__in=['pending', 'confirmed'],
        reservation_date__lte=now.date(),
    )

    expired_ids = []
    table_ids = set()

    for res in active_reservations:
        start_dt = datetime.combine(res.reservation_date, res.reservation_time)
        if timezone.is_aware(now):
            start_dt = timezone.make_aware(start_dt, timezone.get_current_timezone())

        end_dt = start_dt + timedelta(hours=float(res.duration_hours))

        if now >= end_dt:
            expired_ids.append(res.id)
            table_ids.add(res.table_id)

    if expired_ids:
        with transaction.atomic():
            Reservation.objects.filter(id__in=expired_ids).update(status='completed')
            Table.objects.filter(id__in=table_ids).update(status='free')


def expire_outdated_reservations():
    now = timezone.now()
    if timezone.is_aware(now):
        now = timezone.localtime(now)

    active_reservations = Reservation.objects.filter(
        status__in=['pending', 'confirmed'],
        reservation_date__lte=now.date(),
    )

    expired_ids = []
    table_ids = set()

    for res in active_reservations:
        start_dt = datetime.combine(res.reservation_date, res.reservation_time)
        if timezone.is_aware(now):
            start_dt = timezone.make_aware(start_dt, timezone.get_current_timezone())

        end_dt = start_dt + timedelta(hours=float(res.duration_hours))

        if now >= end_dt:
            expired_ids.append(res.id)
            if res.table_id:
                table_ids.add(res.table_id)

    if expired_ids:
        with transaction.atomic():
            Reservation.objects.filter(id__in=expired_ids).update(status='expired')
            Table.objects.filter(id__in=table_ids).update(status='free')