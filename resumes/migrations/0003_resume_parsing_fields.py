# Generated migration for Module 5 - Resume Parsing

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('resumes', '0002_resume_metadata_extraction'),
    ]

    operations = [
        migrations.AddField(
            model_name='resume',
            name='parsed_data',
            field=models.JSONField(blank=True, default=dict, help_text='Complete parsed resume data including skills, education, experience'),
        ),
        migrations.AddField(
            model_name='resume',
            name='skills_extraction_status',
            field=models.CharField(choices=[('pending', 'Pending Processing'), ('processing', 'Processing'), ('completed', 'Completed'), ('failed', 'Processing Failed')], default='pending', help_text='Status of skills/data extraction process', max_length=20),
        ),
    ]
