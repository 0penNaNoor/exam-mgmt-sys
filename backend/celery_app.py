import os
from celery import Celery
from celery.schedules import crontab
from config import Config

def make_celery():
    celery = Celery(
        'examination_portal',
        broker=Config.CELERY_BROKER_URL,
        backend=Config.CELERY_RESULT_BACKEND,
        include=['tasks']
    )
    celery.conf.update(
        timezone='UTC',
        enable_utc=True,
        task_serializer='json',
        result_serializer='json',
        accept_content=['json'],
        beat_schedule={
            'daily-examination-reminder': {
                'task': 'tasks.send_daily_reminders_task',
                'schedule': crontab(hour=8, minute=0),
            },
            'monthly-examination-report': {
                'task': 'tasks.send_monthly_report_task',
                'schedule': crontab(hour=0, minute=0, day_of_month='1'),
            },
        }
    )
    return celery

celery = make_celery()

if __name__ == '__main__':
    celery.start()
