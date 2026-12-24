from django.db import migrations


def delete_games_without_solution(apps, schema_editor):
    """These were saved when the dictionary had no matching words, and can't be won."""
    WordleGame = apps.get_model("games", "WordleGame")
    WordleGame.objects.filter(solution="").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("games", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(delete_games_without_solution, migrations.RunPython.noop),
    ]
