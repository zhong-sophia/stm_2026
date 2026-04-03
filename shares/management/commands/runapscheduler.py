import logging
from timeit import repeat
from django.conf import settings
from pandas.core.frame import DataFrame

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from django.core.management.base import BaseCommand
from django_apscheduler.jobstores import DjangoJobStore
from django_apscheduler.models import DjangoJobExecution
from django_apscheduler import util

import datetime
import pytz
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

from pretty_html_table import build_table
from django.contrib.auth.models import User

from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from smtplib import SMTP
import smtplib

logger=logging.getLogger(__name__)

def test():
    print('test')

def findBuyShares_job(*args):
    print(f'findbuyshares_job started at  {dt.now().strftime("%d/%m/%Y %H:%m:%S")}')
    findBuyShares_endDate()

def findBuyShares_back3years_job(*args):
    startDate = date.today() + datetime.timedelta(days=-1095)
    print(f'findBuyShares_back3years_job started at  {startDate.strftime("%d/%m/%Y %H:%m:%S")}')
    while startDate <= date.today():
        print(f'startDate is {startDate}')
        findBuyShares_endDate(startDate)
        startDate = startDate + datetime.timedelta(days=1)

def findBuyShares_endDate(endDate=date.today()+datetime.timedelta(days=1)):
    sectors = ASXSector.objects.all()
    resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High',
                    'Low','Volume',
                    'EMA13','EMA26','SMA5','Diff%toEMA13',
                    'EMA5','SMA15','DiffEMA5toSMA15',
                    'Sector','SuggestBuyPrice',
                    'indicatorName','condition','comment']
    dfresult = pd.DataFrame(columns=resultColumn)
    for sector in sectors:
        #setup arguments
        market="ax"
        #end=date.today()+datetime.timedelta(days=1)
        #end=endDate
        #end=pd.Timestamp(endDate)
        end=endDate
        print(f'end is {endDate}')
        checkNoofdays=-4

        asxcompany = ASXCompany.objects.filter(gicssector__asxsector__sector_code__icontains=sector.sector_code)
        lastuploaddate=asxcompany.filter(upload_date__isnull=False).latest('upload_date').upload_date
        sectorcompanies=asxcompany.filter(upload_date__gte=lastuploaddate)

        noofdays=-730

        for company in sectorcompanies:
            f = getYahooDataFrame(company.code,company.market,end,noofdays)
            #make sure end is within yahoo data
            if f.empty:
                continue

            if (end> f.iloc[-1].name.date()):
                companyend= f.iloc[-1].name
            else:
                companyend=end

            resultrows=[]
            indicators=[]
            recentAbove=recentSma5AboveEma13(f,f['High'],companyend,checkNoofdays,company.code,sector,resultrows,indicators,False)
            if (recentAbove):
                a_series = pd.Series(resultrows, index = dfresult.columns)
                dfresult = pd.concat([a_series,dfresult],ignore_index=True)

                if (len(dfresult)<1):
                    continue

                foundbuy = FindBuySharesLog.objects.filter(code=company.code,breakpoint_date=dfresult["breakpoint_date"][0])
                if (foundbuy.count()>=1):
                    continue

                print(f'findbuyshares_job_{endDate} found share to buy {company.code}')
                findbuy = FindBuySharesLog()
                findbuy.code=company.code
                findbuy.market=company.market
                findbuy.date_researched=dt.now()
                findbuy.breakpoint_date=dfresult["breakpoint_date"][0]
                findbuy.total_value=dfresult["TotalValue"][0]
                findbuy.open=dfresult["Open"][0]
                findbuy.close=dfresult["Close"][0]
                findbuy.high=dfresult["High"][0]
                findbuy.low=dfresult["Low"][0]
                findbuy.volume=dfresult["Volume"][0]
                findbuy.ema13=dfresult["EMA13"][0]
                findbuy.sma5=dfresult["SMA5"][0]
                findbuy.close_diffto_ema13=dfresult["Diff%toEMA13"][0]
                findbuy.asxsector=sector
                findbuy.suggest_buy_price=dfresult["SuggestBuyPrice"][0]
                findbuy.comment=""
                findbuy.save()

           #send email if dfresult is not empty
    
    #send email after search every sector
    if (type(dfresult) is DataFrame and not dfresult.empty):
            subject = "Found below Shares showing buy signal"
            emailResult(dfresult,subject)
            
def findSellShares_job(*args):
    print(f'findSellShares_job started at {dt.now().strftime("%d/%m/%Y %H:%m:%S")}')
    holdings = TradingHistory.objects.filter(available_unit__gt=0)
    #holdings = TradingHistory.objects.filter(code="DCG")
    #resultColumn=['Asxcode','SellPoint','TotalValue','Open','Close','High','Low','Volume','EMA13','Diff%toEMA13','Sector','BoughtPrice','SuggestSellPrice','Return%','Comment']


    for trade in holdings:
        result = checkSellIndicator(trade.code,trade.market,trade.date_bought.strftime("%d/%m/%Y"),date.today().strftime("%d/%m/%Y"),trade.price_bought,"Y")
        #result = checkSellIndicator("ARR","AX",datetime.datetime(2021,5,6).strftime("%d/%m/%Y"),datetime.datetime(2021,9,9).strftime("%d/%m/%Y"),0.087,"Y")
        
        if (type(result) is DataFrame and not result.empty):
            trade.suggest_sell_price=result["SuggestSellPrice"][0]
            trade.suggest_sell_comment=result["Comment"][0]
            trade.save()

            foundsell= FindSellSharesLog.objects.filter(code=trade.code,sell_point=result["SellPoint"][0])
            if (foundsell.count()>=1):
                continue

            print(f'findSellShares_job found share to SELL {trade.code}')
            findsell= FindSellSharesLog()
            findsell.code=trade.code
            findsell.market=trade.market
            findsell.date_researched = dt.now()
            findsell.sell_point=result["SellPoint"][0]
            findsell.total_value=result["TotalValue"][0]
            findsell.open=result["Open"][0]
            findsell.close=result["Close"][0]
            findsell.high=result["High"][0]
            findsell.low=result["Low"][0]
            findsell.volume=result["Volume"][0]
            findsell.ema13=result["EMA13"][0]
            findsell.close_diffto_ema13=result["Diff%toEMA13"][0]
            sector=ASXSector.objects.filter(sector_code=result["Sector"][0])
            findsell.asxsector = sector[0]
            findsell.bought_price=trade.price_bought
            findsell.suggest_sell_price=result["SuggestSellPrice"][0]
            findsell.return_percent=result["Return%"][0]
            findsell.comment=result["Comment"][0]
            findsell.save()

def findBuySharesReturn_job(*args):
    buyshares = FindBuySharesLog.objects.all()
    for buyshare in buyshares:
        #setup arguments
        market="ax"
        end=date.today()+datetime.timedelta(days=1)
        checkNoofdays=-4

        noofdays=-730

        f = getYahooDataFrame(buyshare.code,buyshare.market,end,noofdays)
        #make sure end is within yahoo data
        if f.empty:
            continue
        
        flast = f.iloc[-1]

        foundreturn = False

        if flast['High']>undefinedNumeric(buyshare.highestprice_day_price):
            foundreturn = True
            buyshare.highestprice_day_price=flast['High']
            buyshare.highestprice_date=flast.name.date()
            buyshare.highest_return_percent=round((flast['High']-buyshare.suggest_buy_price)/buyshare.suggest_buy_price,3)*100
            daysdiff = buyshare.highestprice_date- buyshare.breakpoint_date
            buyshare.reachHighest_no_days = daysdiff.days
        
        if (buyshare.reach20percent_day_price is None 
        or buyshare.reach20percent_day_price>0):
            foundreturn = True
            if buyshare.highest_return_percent>=20:
                buyshare.reach20percent_date = buyshare.highestprice_date
                buyshare.reach20percent_no_days=buyshare.reachHighest_no_days
                buyshare.reach20percent_day_price=buyshare.highestprice_day_price
            
        if (flast['Low']<undefinedNumeric(buyshare.suggest_buy_price)):
            if (undefinedNumeric(buyshare.lowestprice_day_price)==0
            or flast['Low'] < undefinedNumeric(buyshare.lowestprice_day_price)):
                foundreturn=True
                buyshare.lowestprice_day_price=flast['Low']
                buyshare.lowestprice_date= flast.name.date()
                buyshare.lowest_return_percent=round((flast['Low']-buyshare.suggest_buy_price)/buyshare.suggest_buy_price,3)*100
                daysdiff = buyshare.lowestprice_date- buyshare.breakpoint_date
                buyshare.reachLowest_no_days=daysdiff.days

        if foundreturn:
            buyshare.save()

def email_SellIndicator_job(*args):
  users = User.objects.all()
  for user in users:
    #if suggest_sell_price is not empty then no need to check sell indicator again
    holdings = TradingHistory.objects.filter(account_id=user.id).filter(available_unit__gt=0,suggest_sell_price__gt=0)
    #holdings = TradingHistory.objects.filter(available_unit__gt=0)
    # for trade in holdings:
    #       calculateTrade(trade)
    #       trade.save()
    calculateTrade(holdings)

    sellHoldings = holdings.filter(suggest_sell_price__gt=0)
    #selldate = dt.strptime('26/04/2022', '%d/%m/%Y')
    #sellHoldings = holdings.filter(suggest_sell_date=selldate)
    resultColumn=['Asxcode','SuggestSellDate','BoughtPrice','BoughtUnit','SuggestSellPrice','BrokerageToSell','Profit','HoldingDays','Return%','Comment']
    dfresult = pd.DataFrame(columns=resultColumn)
    for sh in sellHoldings:
      if (sh.suggest_sell_notified_at1 !=None 
          and sh.suggest_sell_notified_at2 !=None
          and sh.suggest_sell_notified_at3 !=None):
          continue
      
      #one day only send one notification for the same share
      if ((sh.suggest_sell_notified_at1 !=None and sh.suggest_sell_notified_at1.date() == dt.now().date())
         or (sh.suggest_sell_notified_at2 !=None  and sh.suggest_sell_notified_at2.date() == dt.now().date())
         or (sh.suggest_sell_notified_at3 !=None and sh.suggest_sell_notified_at3.date() == dt.now().date())):
          continue

      if (sh.suggest_sell_notified_at1 is None):
        sh.suggest_sell_notified_at1= dt.now()
      else:
       if (sh.suggest_sell_notified_at2 is None and sh.suggest_sell_notified_at1.date() != dt.now().date()):
         sh.suggest_sell_notified_at2= dt.now()
       else:
         if (sh.suggest_sell_notified_at3 is None and sh.suggest_sell_notified_at2.date() != dt.now().date()):
           sh.suggest_sell_notified_at3= dt.now()
      
      sh.save()

      resultrows=[]
      totalprice = round(sh.suggest_sell_price*sh.units_bought,3)
      brokerage = calBrokerage(totalprice)
      profit = round((sh.suggest_sell_price-sh.price_bought)*sh.units_bought -
                                    undefinedNumeric(brokerage)-sh.brokerage_bought, 3)
      pctreturn=round(profit/(sh.total_cost+brokerage),3)
      resultrows.extend([sh.code,
      sh.suggest_sell_date,
      sh.price_bought,
      "{:,}".format(sh.units_bought),
      "{:,}".format(sh.suggest_sell_price),
      "{:,}".format(brokerage),
      "{:,}".format(profit),
      sh.days1_held,
      "{:.3%}".format(pctreturn),
      sh.suggest_sell_comment])
      a_series = pd.Series(resultrows, index=dfresult.columns)
      dfresult = pd.concat([a_series,dfresult], ignore_index=True)
    
    if (dfresult.empty):
      return

    #recipients = [user.email,'zhong_sophia@hotmail.com']
    #emaillist = [elem.strip().split(',') for elem in recipients]
    to_email = [user.email,'zhong_sophia@hotmail.com']
    #msg = MIMEMultipart()
    subject='Shares you are holding showing sell indicator'
    from_email = 'stm_choko@outlook.com'
    body='please check attachment'
    htmlbody = """
  <html>
  <head>
  </head>

  <body>
          {0}
  </body>

  </html>
  """.format(build_table(dfresult, 'blue_light'))
  
    #part1=MIMEText(htmlbody,'html')
    #msg.attach(part1)
    
    #server =smtplib.SMTP('localhost:1025') default to localhost:25
    #server =smtplib.SMTP()
    #server.login(None, None)
    #server.send_message(msg)
    #server.quit()
    connection = mail.get_connection()
    email1 = mail.EmailMessage(subject,htmlbody ,from_email,to_email,connection=connection)
    email1.content_subtype = "html"
    #email1.attach(part1)
    email1.send()

    return dfresult

def emailResult(dfresult,resultSubject):
      #recipients = [user.email,'zhong_sophia@hotmail.com']
    #emaillist = [elem.strip().split(',') for elem in recipients]
  users = User.objects.all()
  for user in users:
    to_email = [user.email,'zhong_sophia@hotmail.com']
    #msg = MIMEMultipart()
    subject=resultSubject
    from_email = 'stm_choko@outlook.com'
    body='please check attachment'
    htmlbody = """
  <html>
  <head>
  </head>

  <body>
          {0}
  </body>

  </html>
  """.format(build_table(dfresult, 'blue_light'))
  
    connection = mail.get_connection()
    email1 = mail.EmailMessage(subject,htmlbody ,from_email,to_email,connection=connection)
    email1.content_subtype = "html"
    #email1.attach(part1)
    email1.send()
    return dfresult

def calBrokerage(totalprice):
  brokerage = 19.95
  if (totalprice<=1000):
    brokerage=10
  if (totalprice>1000 and totalprice<=10000):
    brokerage=19.95
  if (totalprice>10000 and totalprice<=25000):
    brokerage=29.95
  if (totalprice>25000):
    brokerage = round(totalprice*0.12/100,2)
  return brokerage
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
    help = "Runs APScheduler."

    def handle(self, *args, **options):
        scheduler = BlockingScheduler(timezone=settings.TIME_ZONE)
        scheduler.add_jobstore(DjangoJobStore(), "default")

        scheduler.add_job(
            findSellShares_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='17',minute='20'),  # run on Monday-Friday 20:00
            id="findSellShares_daily",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'findSellShares'.")

        scheduler.add_job(
            findBuyShares_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='19',minute='40'),  # run on Monday-Friday 20:00
            id="findBuyShares_daily",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'findBuyShares'.")


        # scheduler.add_job(
        #     findBuyShares_back3years_job,
        #     id="findBuyShares_back3years",  # The `id` assigned to each job MUST be unique
        #     max_instances=1,
        #     replace_existing=True,
        #     misfire_grace_time=None,
        # )
        # logger.info("Added job 'findBuyShares_back3years'.")

        scheduler.add_job(
            findBuySharesReturn_job,
            trigger=CronTrigger(day_of_week="mon-sat",hour='18',minute='20'),
            id="findBuySharesReturn_daily"    ,
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'indBuySharesReturn'.")

        scheduler.add_job(
            test,
            trigger=CronTrigger(day_of_week="mon",hour='18',minute='1'),  # run on Monday-Friday 20:00
            id="test_daily",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
        )
        logger.info("Added job 'test'.")

        scheduler.add_job(
            delete_old_job_executions,
            trigger=CronTrigger(
                day_of_week="mon", hour="00", minute="00"
            ),  # Midnight on Monday, before start of the next work week.
            id="delete_old_job_executions",
            max_instances=1,
            replace_existing=True,
        )
        logger.info(
            "Added weekly job: 'delete_old_job_executions'."
        )

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='10',minute='40'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_10:40",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_10:40'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='11',minute='20'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_11:20",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_11:20'.")


        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='11',minute='50'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_11:50",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_11:50'.")

        
        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='12',minute='20'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_12:20",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_12:20'.")
        
        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='13',minute='00'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_13:00",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_13:00'.")

                
        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='13',minute='30'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_13:30",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_13:30'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='14',minute='00'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_14:00",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_14:00'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='14',minute='30'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_14:30",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_14:30'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='15',minute='00'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_15:00",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_15:00'.")
        
        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='15',minute='30'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_15:30",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_15:30'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='16',minute='00'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_16:00",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_16:00'.")

        scheduler.add_job(
            email_SellIndicator_job,
            trigger=CronTrigger(day_of_week="mon-fri",hour='21',minute='07'),  # run on Monday-Friday 20:00
            id="email_SellIndicator_afterHour",  # The `id` assigned to each job MUST be unique
            max_instances=1,
            replace_existing=True,
            misfire_grace_time=None,
        )
        logger.info("Added job 'email_SellIndicator_afterhour'.")
      

        try:
            logger.info("Starting scheduler...")
            scheduler.start()
        except KeyboardInterrupt:
            logger.info("Stopping scheduler...")
            scheduler.shutdown()
            logger.info("Scheduler shut down successfully!")

        scheduler.start()