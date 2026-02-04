# Generated migration for Module 5 - Resume Parsing in Applications

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('candidates', '0005_candidatetag_application_hired_at_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='application',
            name='resume_text',
            field=models.TextField(blank=True, help_text='Extracted text from resume'),
        ),
        migrations.AddField(
            model_name='application',
            name='resume_parsed_data',
            field=models.JSONField(blank=True, default=dict, help_text='Parsed resume data (skills, education, experience)'),
        ),
    ]
