import logging
from django.http import HttpResponse

from django.core.management.base import BaseCommand
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ProcessPoolExecutor,ThreadPoolExecutor
from django_apscheduler.jobstores import register_events,register_job
from apscheduler.triggers.cron import CronTrigger
from django_apscheduler import util
from django_apscheduler.models import DjangoJobExecution

from django.conf import settings


import datetime
from datetime import date
import time
from datetime import datetime as dt
from shares.sharetrend import findShareBySector
from shares.models import *
import yfinance as yf
import pandas as pd
from numpy import true_divide
from pandas.core.frame import DataFrame
from shares.sharetrend import *
from shares.shareindicator import *
from shares.management.commands.runapscheduler import *


def test():
    print('test')

# The `close_old_connections` decorator ensures that database connections, that have become unusable or are obsolete,
# are closed before and after our job has run.
@util.close_old_connections
def delete_old_job_executions(max_age=604_800):
    """
    This job deletes APScheduler job execution entries older than `max_age` from the database. It helps to prevent the
    database from filling up with old historical records that are no longer useful.

    :param max_age: The maximum length of time to retain historical job execution records. Defaults
                    to 7 days.
    """
    DjangoJobExecution.objects.delete_old_job_executions(max_age)

class Command(BaseCommand):
    help = "Runs APScheduler background."
    def handle(self, *args, **options):
        #don't use settings.schedulre_configure, it will impact blockscheduler
        scheduler =BackgroundScheduler({
        "apscheduler.jobstores.default": {
         "class": "django_apscheduler.jobstores:DjangoJobStore"
        },
        'apscheduler.executors.default': {
        'class': 'apscheduler.executors.pool:ThreadPoolExecutor',
        'max_workers': '20'
        },
        'apscheduler.executors.processpool': {
            'type': 'processpool',
            'max_workers': '5'
        },
        'apscheduler.job_defaults.coalesce': 'false',
        'apscheduler.job_defaults.max_instances': '3',
        'apscheduler.timezone': 'Australia/ACT',
        })

        if settings.DEBUG:
      	    # Hook into the apscheduler logger
            logging.basicConfig()
            logging.getLogger('apscheduler').setLevel(logging.DEBUG)

        # Adding this job here instead of to crons.
        # This will do the following:
        # - Add a scheduled job to the job store on application initialization
        # - The job will execute a model class method at midnight each day
        # - replace_existing in combination with the unique ID prevents duplicate copies of the job
        #scheduler.add_job("core.models.MyModel.my_class_method", "cron", id="my_class_method", hour=0, replace_existing=True)
        scheduler.add_job(
                test,
                trigger=CronTrigger(day_of_week="mon",hour='18',minute='1'),  # run on Monday-Friday 20:00
                id="test_daily_background",  # The `id` assigned to each job MUST be unique
                max_instances=1,
                replace_existing=True,
            )

        scheduler.add_job(
                findSellShares_job,
                trigger=CronTrigger(day_of_week="mon-fri",hour='19',minute='50'),  # run on Monday-Friday 20:00
                id="findSellShares_daily_background",  # The `id` assigned to each job MUST be unique
                max_instances=1,
                replace_existing=True,
            )

        scheduler.add_job(
                email_SellIndicator_job,
                trigger=CronTrigger(day_of_week="mon-sun",hour='22',minute='08'),  # run on Monday-Friday 20:00
                id="email_SellIndicator_daily_background",  # The `id` assigned to each job MUST be unique
                max_instances=1,
                replace_existing=True,
            )

        scheduler.add_job(
                findBuyShares_job,
                trigger=CronTrigger(day_of_week="mon-fri",hour='20',minute='30'),  # run on Monday-Friday 20:00
                id="findBuyShares_daily_background",  # The `id` assigned to each job MUST be unique
                max_instances=1,
                replace_existing=True,
            )
            

        scheduler.add_job(
                findBuyShares_back3years_job,
                id="findBuyShares_back3years",  # The `id` assigned to each job MUST be unique
                max_instances=1,
                replace_existing=True,
        )

        scheduler.add_job(
                findBuySharesReturn_job,
                trigger=CronTrigger(day_of_week="mon-sat",hour='21',minute='5'),
                id="findBuySharesReturn_daily_background",
                max_instances=1,
                replace_existing=True,
            )
        
        scheduler.add_job(
                delete_old_job_executions,
                trigger=CronTrigger(
                    day_of_week="mon", hour="00", minute="00"
                ),  # Midnight on Monday, before start of the next work week.
                id="delete_old_job_executions_background",
                max_instances=1,
                replace_existing=True,
            )

        register_events(scheduler)

        if not scheduler.running:
            scheduler.start()
        
    def index(request):
        return HttpResponse('ok')
