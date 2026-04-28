from django.db import migrations, models


THEME_MAP = {
    'reaction': 'Reaktion/Receive',
    'receive': 'Reaktion/Receive',
    'reaktion': 'Reaktion/Receive',
    'setting': 'Setting',
    'hit': 'Hitting',
    'hitting': 'Hitting',
    'angriff': 'Hitting',
    'defense': 'Defence',
    'defence': 'Defence',
    'verteidigung': 'Defence',
    'serve': 'Serve',
    'aufschlag': 'Serve',
    'athletik': 'Athletik',
    'athletic': 'Athletik',
    'ball': 'Ballkontrolle',
    'kontrolle': 'Ballkontrolle',
}


def normalize_focus_themes(apps, schema_editor):
    Exercise = apps.get_model('exercises', 'Exercise')
    for exercise in Exercise.objects.all().only('id', 'focus_theme'):
        current = (exercise.focus_theme or '').strip()
        normalized = current
        lowered = current.casefold()
        for key, value in THEME_MAP.items():
            if key in lowered:
                normalized = value
                break
        if normalized != current:
            Exercise.objects.filter(pk=exercise.pk).update(focus_theme=normalized)


class Migration(migrations.Migration):

    dependencies = [
        ('exercises', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(normalize_focus_themes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='exercise',
            name='focus_theme',
            field=models.CharField(
                choices=[
                    ('Reaktion/Receive', 'Reaktion/Receive'),
                    ('Setting', 'Setting'),
                    ('Hitting', 'Hitting'),
                    ('Defence', 'Defence'),
                    ('Serve', 'Serve'),
                    ('Athletik', 'Athletik'),
                    ('Ballkontrolle', 'Ballkontrolle'),
                ],
                max_length=32,
                verbose_name='Fokus / Thema',
            ),
        ),
    ]
