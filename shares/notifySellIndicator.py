from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from smtplib import SMTP
import smtplib
import sys
import sys, os
sys.path.append('/path/to/your/django/app')
os.environ['DJANGO_SETTINGS_MODULE'] = 'settings'
from django.conf import settings
from shares.models import TradingHistory
from shares.views import *
import pandas as pd
import datetime
from datetime import date
from datetime import datetime as dt
import math
from pretty_html_table import build_table
from django.contrib.auth.models import User
from shares.management.commands.runapscheduler import *


def test_email_sell():
  return email_SellIndicator_job()


   
  

