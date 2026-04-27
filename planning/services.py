from datetime import timedelta

from .models import TrainingUnit


def generate_units_for_series(series, acting_user):
    created_count = 0
    current_date = series.start_date
    weekdays = set(series.weekdays)
    default_coaches = list(series.default_coaches.all())
    while current_date <= series.end_date:
        if current_date.weekday() in weekdays:
            exists = TrainingUnit.objects.filter(
                series=series,
                date=current_date,
                start_time=series.start_time,
                group=series.group,
            ).exists()
            if not exists:
                unit = TrainingUnit.objects.create(
                    title=series.title,
                    group=series.group,
                    date=current_date,
                    start_time=series.start_time,
                    end_time=series.end_time,
                    location=series.location,
                    participant_count=series.default_participant_count,
                    session=series.default_session,
                    notes=series.notes,
                    created_by=acting_user,
                    series=series,
                )
                unit.sync_coaches(default_coaches, added_by=acting_user)
                created_count += 1
        current_date += timedelta(days=1)
    return created_count
