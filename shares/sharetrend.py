from datetime import date
import datetime
from datetime import datetime as dt

from django.db import connection
from yfinance import ticker
from yfinance import ticker
from shares.models import *
from numpy import true_divide
import yfinance as yf
import pandas as pd
from pandas.core.frame import DataFrame
from shares import shareindicator
from shares.shareindicator import * 
from django.core import mail
import os
from django.core.cache import cache

#don't use this one, too many calls to yahoo, cause blocked by yahoo.   
def getYahooPrice(code,market):
    end=date.today()+datetime.timedelta(days=1)
    start=end + datetime.timedelta(days=-5)
    marketcode = code+'.'+market
    #print(f"code+market is {marketcode}")
    # cache_file=f"{marketcode}_data_{start}_{end}.csv"
    
    # if os.path.exists(cache_file):
    #     data = pd.read_csv(cache_file, index_col=0,parse_dates=True)
    # else:
    #     data=yf.download(marketcode,start,end)
    #     data.to_csv(cache_file)
    data=yf.download(marketcode,start,end)
    if data.empty:
       return 0.00

    try:
        lastrow=data.iloc[-1]
        lastprice = undefinedNumeric(lastrow['Close'])
        #print(f"last price for {marketcode} is {lastprice}")
        return round(lastprice,3)
    except Exception as e:
        print(f"Error fetching price for {marketcode}:{e}")

#use getYahooDataFrameInBatch instead to reduce calls to yahoo
def getYahooDataFrame(code,market,end=date.today()+datetime.timedelta(days=1),noofdays=-10):
    start=end + datetime.timedelta(noofdays)
    marketcode = code.upper()+'.'+market.upper()
    #print(f"code+market is {marketcode}")
    data=yf.download(marketcode,start,end)
    # cache_file=f"{marketcode}_data_{start}_{end}.csv"
    
    # if os.path.exists(cache_file):
    #     data = pd.read_csv(cache_file, index_col=0,parse_dates=True)
    # else:
    #     data=yf.download(marketcode,start,end)
    #     data.to_csv(cache_file)
        
    return data

def getYahooDataFrameInBatch(tickers,end=date.today()+datetime.timedelta(days=1),noofdays=-10):
    start=end + datetime.timedelta(noofdays)
    cache_key =  f"yf:{','.join(sorted(tickers))}:{start.isoformat()}:{end.isoformat()}"

    data = cache.get(cache_key)

    if data is None:
        data = yf.download(tickers,start,end)
        cache.set(cache_key, data, timeout=7200)  # cache 2hours

    return data

""" Sell breakpoint_date 
High+low/2<ema13,previous 5 days,3 days are up(close>=open), and return>=20%
Sell price High+low/2, round down

跳空 open-previous high>0% and <2.1%, close<previous close, close<open, high>=open, volume -previous volume>=200%(that day or prevous day), previous 5 days,3 days are up,
,sell price use (high-low)*0.25+low, round down the price must sell on next day.
arg3: is starting date to check sell indicator, or bought date
will check sell indicator within 5 days of end date in case missing to check to that day
"""
#arg[1]:sharecode
#args[2]:market
#args[3]:startdate
#args[4]:enddate
#args[5]:bought price
#args[6]: return dataframe
def checkSellIndicator(*args):
    sharecode = args[0]
    market=args[1]
    if (len(args)>=3):
        start=dt.strptime(args[2],"%d/%m/%Y")
    else:
        start=date.today()+datetime.timedelta(days=-31)
    
    if (len(args)>=4):
        end=dt.strptime(args[3],"%d/%m/%Y")+datetime.timedelta(days=1)
    else:
        end=date.today()+datetime.timedelta(days=1)

    boughtPrice=0.00
    if (len(args)>=5):
        boughtPrice=undefinedNumeric(args[4])

    returnframe = False
    if (len(args)>=6
        and args[5]=="Y"):
        returnframe=True
    
    if (sharecode is None):
        return False
    
    noofdays=(start-end).days
    #f= getYahooDataFrame(sharecode,market,end,-1095)
    if abs(noofdays)<1095:
        noofdays=-1095
    f= getYahooDataFrame(sharecode,market,end,noofdays)
    if (start> f.iloc[-1].name):
        print(f"{sharecode}.{market} last day is {f.iloc[-1].name}")
        return False

    boughtLoc = f.loc[start]
    if (boughtPrice == 0.00):
        boughtPrice = round((boughtLoc['High'] + boughtLoc['Low'])/2,3)

    if (f.empty) or (len(f)<4):
        print(f"{sharecode}.{market} data is not enough from yfinance")
        return False
    
    share = ASXCompany.objects.filter(code__icontains=sharecode)
    if (share.count() ==0):
        return 'can not find this share code from ASXCompany'

    sector = share[0].gicssector.asxsector.sector_code
    #check is 跳空 bigDownGap
    resultColumn=['Asxcode','SellPoint','TotalValue','Open','Close','High','Low','Volume','EMA13','Diff%toEMA13','Sector','BoughtPrice','SuggestSellPrice','Return%','Comment']
    dfresult=pd.DataFrame(columns=resultColumn)
    d=dict()
    
    #make sure end is within yahoo data
    if (end> f.iloc[-1].name):
        end= f.iloc[-1].name

    dfresult = findSellPoint(f,f['Close'],start,end,sharecode,sector,dfresult,boughtPrice)
    
    #check previous 5 days if is empty
    i=1
    if (dfresult.empty):
        while i<=5: 
            end=end + datetime.timedelta(days=i*-1)
            dfresult = findSellPoint(f,f['Close'],start,end,sharecode,sector,dfresult,boughtPrice)
            if (not dfresult.empty):
                break
            i+=1
  
    if returnframe:
        return dfresult
   
    s=dfresult.style.format(thousands=",",precision=3)
    s=s.set_table_attributes('class="table table_bordered"')

    d['tag']='Please find selling point for share ' + sharecode
    d['table']=s.render()
    return d

#check sell indicator from start date until end date, find first breakpoint_date
#arg[1]:sharecode
#args[2]:market
#args[3]:startdate
#args[4]:enddate
#args[5]:bought price
#args[6]: return dataframe
def checkSellIndicatorLoop(*args):
    sharecode = args[0]
    market=args[1]
    if (len(args)>=3):
        start=dt.strptime(args[2],"%d/%m/%Y")
    else:
        start=date.today()+datetime.timedelta(days=-31)
    
    if (len(args)>=4):
        end=dt.strptime(args[3],"%d/%m/%Y")+datetime.timedelta(days=1)
    else:
        end=date.today()+datetime.timedelta(days=1)

    boughtPrice=0.00
    if (len(args)>=5):
        boughtPrice=undefinedNumeric(args[4])
    
    if (sharecode is None):
        return False
    
    noofdays=(start-end).days
    f= getYahooDataFrame(sharecode,market,end,-1095)
    boughtLoc = f.loc[start]
    if (boughtPrice == 0.00):
        boughtPrice = round((boughtLoc['High'] + boughtLoc['Low'])/2,3)

    if (f.empty) or (len(f)<4):
        print(f"{sharecode}.{market} data is not enough from yfinance")
        return False
    
    share = ASXCompany.objects.filter(code__icontains=sharecode)
    if (share.count() ==0):
        return 'can not find this share code from ASXCompany'

    sector = share[0].gicssector.asxsector.sector_code
    #check is 跳空 bigDownGap
    resultColumn=['Asxcode','SellPoint','TotalValue','Open','Close','High','Low','Volume','EMA13','Diff%toEMA13','Sector','BoughtPrice','SuggestSellPrice','Return%','Comment']
    dfresult=pd.DataFrame(columns=resultColumn)
    d=dict()
    
    #make sure end is within yahoo data
    if (end> f.iloc[-1].name):
        end= f.iloc[-1].name

    #start from startdate +2 to check sellPoint
    fstart = f.loc[start:end]
    for index,row in fstart.iterrows():
        if (index==start):
            continue

        dfresult = findSellPoint(f,f['Close'],start,index,sharecode,sector,dfresult,boughtPrice)
        if dfresult is not None and len(dfresult)>0:
            break

    s=dfresult.style.format(thousands=",",precision=3)
    s=s.set_table_attributes('class="table table_bordered"')

    d['tag']='Please find selling point for share ' + sharecode
    d['table']=s.render()
    return d

#find potential share
#arg[1]:sector
#args[2]:market
#args[3]:enddate
#args[4]:checkNoofdays
def findShareBySector(*args):
    sector=args[0]
    market=args[1]

    #get all share code from asxcompany for that sector
    asxcompany = ASXCompany.objects.filter(gicssector__asxsector__sector_code__icontains=sector)
    lastuploaddate=asxcompany.filter(upload_date__isnull=False).latest('upload_date').upload_date
    sectorcompanies=asxcompany.filter(upload_date__gte=lastuploaddate)

    if (len(args)>=3):
        end = dt.strptime(args[2],"%d/%m/%Y")+datetime.timedelta(days=1)
    else:
        end=date.today()+datetime.timedelta(days=1)

    if (len(args)>=4 and args[3] !=''):
        checkNoofdays = int(args[3])*-1
    else:
        checkNoofdays=-10

    #need to look back 730 days to generate ema13
    noofdays=-730
    
    # resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
    #               ,'EMA13','EMA26','SMA5','Diff%toEMA13','EMA5','SMA15','DiffEMA5toSMA15',
    #               'Sector','SuggestBuyPrice']

    resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
                  ,'sma50','sma200','Diff%tosma200',
                  'Sector','SuggestBuyPrice','Comment']


    dfresult = pd.DataFrame(columns=resultColumn)
    for company in sectorcompanies:
        f = getYahooDataFrame(company.code,company.market,end,noofdays)
        resultrows=[]
        indicators=[]
        #recentAbove=recentAbove5daysSMA(f,f['High'],date.today(),-10,company.code,sector,resultrows,False)
        #recentAbove=recentSma5AboveEma13(f,f['High'],end,checkNoofdays,company.code,sector,resultrows,indicators,False)
        #recentAbove=findBreakSma200(f,f['High'],company.code,sector,resultrows)
        recentAbove=findSma50BreakSma200(f,f['High'],company.code,sector,resultrows)
        if (recentAbove):
            a_series = pd.Series(resultrows, index = dfresult.columns)
            dfresult = pf.concat([a_series,dfresult],ignore_index=True)
            print(company.code)

    s=dfresult.style.format(thousands=",",precision=3)
    s=s.set_table_attributes('class="table table-bordered"')
    d=dict()
    d['tag']='Please find below shares reached breakpoint_date'
    d['table']=s.render()
    return d


#find potential share
#arg[1]:share
#args[2]:market
#args[3]:enddate
#args[4]: show on screen
#args[5]: return indicators
#args[6]: useMinPrice, default is true, else is False
def findBreakpointByShare(*args):
    sharecode=args[0]
    market=args[1]
    if (len(args)>=3):
        end = dt.strptime(args[2],"%d/%m/%Y")+datetime.timedelta(days=1)
    else:
        end=date.today()+datetime.timedelta(days=1)

    if (len(args)>=4 and args[3] !=''):
        showOnScreen = False
    else:
        showOnScreen = True

    if (len(args)>=5 and args[4] !=''):
        indicators=args[4]
    else:
        indicators=[]

    if (len(args)>=6):
        useMinPrice=args[5]
    else:
        useMinPrice = True

    #need to look back 1095 days to generate ema13
    share = ASXCompany.objects.filter(code__icontains=sharecode)
    if (share.count() ==0):
        return 'can not find this share code from ASXCompany'

    sector = share[0].gicssector.asxsector.sector_code
    noofdays=-1095
    #noofdays=-60
    # resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High',
    #               'Low','Volume',
    #               'EMA13','EMA26','SMA5','Diff%toEMA13',
    #               'EMA5','SMA15','DiffEMA5toSMA15',
    #               'Sector','SuggestBuyPrice',
    #               'indicatorName','condition','comment']
    
    resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
                  ,'sma50','sma200','Diff%tosma200',
                  'Sector','SuggestBuyPrice','Comment']
    
    dfresult = pd.DataFrame(columns=resultColumn)
    f = getYahooDataFrame(sharecode,market,end,noofdays)

    d=dict()
    #indicators=[]
    #for backtest, find all breakpoint_date use sma5 compare with ema13 instead
    #dfresult=findAbove5daysSMA(f,f['High'],False,sharecode,sector,dfresult)
    #dfresult=findSma5AboveEma13(f,f['High'],False,sharecode,sector,dfresult,indicators,useMinPrice)
    #dfresult=findBreakSma200(f,f['High'],sharecode,sector,dfresult)
    dfresult=findSma50BreakSma200(f,f['High'],sharecode,sector,dfresult)
    if (not showOnScreen):
        return dfresult

    s=dfresult.style.format(thousands=",",precision=3)
    s=s.set_table_attributes('class="table table-bordered"')
    
    d['tag']='Please find buying breakpoint_date for share ' + sharecode + ' for the past 3 year, sma5>ema13, calculate buying price=(High-low)/2+low'
    d['table']=s.render()

    return d

def findSellShares(*args):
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

            findsell= FindSellSharesLog()
            findsell.code=trade.code
            findsell.market=trade.market
            findsell.date_researched = date.today()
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

def findBuySharesReturn(*args):
    buyshares = FindBuySharesLog.objects.all()
    for buyshare in buyshares:
        #setup arguments
        market="ax"
        #end=date.today()+datetime.timedelta(days=1)
        checkNoofdays=-4

        #noofdays=-730
        noofdays=-1095
        end = buyshare.breakpoint_date+datetime.timedelta(days=noofdays*-1+1)

        f = getYahooDataFrame(buyshare.code,buyshare.market,end,noofdays)
        #make sure end is within yahoo data
        if f.empty:
            continue
        
        
        reachSuggestBuy = f.loc[lambda x: x['Low']<=undefinedNumeric(buyshare.suggest_buy_price)]
        above15 = f.loc[lambda x: x['High']>=undefinedNumeric(buyshare.suggest_buy_price)*1.15]
        above18 = f.loc[lambda x: x['High']>=undefinedNumeric(buyshare.suggest_buy_price)*1.18]
        above20 = f.loc[lambda x: x['High']>=undefinedNumeric(buyshare.suggest_buy_price)*1.2]
        above39 = f.loc[lambda x: x['High']>=undefinedNumeric(buyshare.suggest_buy_price)*1.39]
        max_value = f['High'].max()
        maxreturn = f.loc[lambda x: x['High']>=undefinedNumeric(max_value)]
        min_value = f['Low'].min()
        minreturn = f.loc[lambda x: x['Low']<=undefinedNumeric(min_value)]

        foundreturn = False

        if len(maxreturn)>0:
            foundreturn = True
            buyshare.highestprice_day_price=maxreturn.iloc[0]['High']
            buyshare.highestprice_date=maxreturn.iloc[0].name.date()
            buyshare.highest_return_percent=round((maxreturn.iloc[0]['High']-buyshare.suggest_buy_price)/buyshare.suggest_buy_price,3)*100
            daysdiff = buyshare.highestprice_date-buyshare.breakpoint_date
            buyshare.reachHighest_no_days = daysdiff.days

        if len(above15)>0:
            foundreturn = True
            buyshare.reach15percent_day_price=above15.iloc[0]['High']
            buyshare.reach15percent_date=above15.iloc[0].name.date()
            daysdiff = buyshare.reach15percent_date - buyshare.breakpoint_date
            buyshare.reach15percent_no_days=daysdiff.days

        if len(above18)>0:
            foundreturn = True
            buyshare.reach18percent_day_price=above18.iloc[0]['High']
            buyshare.reach18percent_date=above18.iloc[0].name.date()
            daysdiff = buyshare.reach18percent_date - buyshare.breakpoint_date
            buyshare.reach18percent_no_days=daysdiff.days

        if len(above20)>0:
            foundreturn = True
            buyshare.reach20percent_day_price=above20.iloc[0]['High']
            buyshare.reach20percent_date=above20.iloc[0].name.date()
            daysdiff = buyshare.reach20percent_date - buyshare.breakpoint_date
            buyshare.reach20percent_no_days=daysdiff.days

        if len(above39)>0:
            foundreturn = True
            buyshare.reach39percent_day_price=above39.iloc[0]['High']
            buyshare.reach39percent_date=above39.iloc[0].name.date()
            daysdiff = buyshare.reach39percent_date - buyshare.breakpoint_date
            buyshare.reach39percent_no_days=daysdiff.days
            
        #Check suggest buy price is realistic
        if len(reachSuggestBuy)>0:
            foundreturn = True
            buyshare.reach_suggest_buy_price=reachSuggestBuy.iloc[0]['Low']
            buyshare.reach_suggest_buy_price_date=reachSuggestBuy.iloc[0].name.date()
            daysdiff = buyshare.reach_suggest_buy_price_date - buyshare.breakpoint_date
            buyshare.reach_suggest_buy_price_no_days=daysdiff.days

        if len(minreturn)>0:
            foundreturn = True
            buyshare.lowestprice_day_price=minreturn.iloc[0]['Low']
            buyshare.lowestprice_date=minreturn.iloc[0].name.date()
            buyshare.lowest_return_percent=round((minreturn.iloc[0]['Low']-buyshare.suggest_buy_price)/buyshare.suggest_buy_price,3)*100
            daysdiff = buyshare.lowestprice_date-buyshare.breakpoint_date
            buyshare.reachLowest_no_days = daysdiff.days

        if foundreturn:
            buyshare.save()

def undefinedNumeric(o):
    if o is None:
        return 0
    else:
        return round(float(o), 3)

def sendemail(*args):
    connection=mail.get_connection()

    email1=mail.EmailMessage(
        'Hello',
        'body goes here',
        'zhong.django@gmail.com',
        ['zhong_sophia@hotmail.com'],
        connection=connection,
    )
    email1.send()

def build_ticker(code,market):
    if market == 'AX':
        return code+'.AX'
    elif market == 'NZ':
        return code+'.NZ'
    else:
        return code
    
#def calculateTrade(trade):
def calculateTrade(trades):
        
    ticker_map = {}
    ticker_set = set()
    tickers = []
    #first get yahoo price for all trades, then loop through each trade to calculate profit loss, to reduce calls to yahoo
    for trade in trades:
        ticker = build_ticker(trade.code, trade.market)
        if ticker not in ticker_set:
            tickers.append(ticker)
            ticker_set.add(ticker)
        ticker_map.setdefault(ticker, []).append(trade)
   
    dfYahoo = getYahooDataFrameInBatch(tickers)
    for trade in trades:
        trade.total_cost = round(undefinedNumeric(
            trade.units_bought)*undefinedNumeric(trade.price_bought) + trade.brokerage_bought, 3)
        trade.target_price = round(trade.price_bought*1.2, 3)
        trade.available_unit = undefinedNumeric(trade.units_bought)-undefinedNumeric(
            trade.units1_sold)-undefinedNumeric(trade.units2_sold)-undefinedNumeric(trade.units3_sold)
        #trade.last_price = getYahooPrice(trade.code, trade.market)
        try:
            ticker = build_ticker(trade.code, trade.market)
            df = dfYahoo.xs(ticker, axis=1, level=1).dropna()
            trade.last_price = undefinedNumeric(df["Close"].iloc[-1])           
        except Exception:
            trade.last_price = 0.00

        if (undefinedNumeric(trade.units1_sold) > 0):
            trade.profit1_sold = round((trade.price1_sold-trade.price_bought)*trade.units1_sold -
                                    undefinedNumeric(trade.brokerage1_sold)-trade.brokerage_bought, 3)
            trade.days1_held = (trade.date1_sold-trade.date_bought).days
        else:
            trade.days1_held = (date.today()-trade.date_bought).days

        if (undefinedNumeric(trade.units2_sold) > 0):
            trade.profit2_sold = round((trade.price2_sold-trade.price_bought)
                                    * trade.units2_sold-undefinedNumeric(trade.brokerage2_sold), 3)
            trade.days2_held = (trade.date2_sold-trade.date_bought).days
        if (undefinedNumeric(trade.units3_sold) > 0):
            trade.profit3_sold = round((trade.price3_sold-trade.price_bought)
                                    * trade.units3_sold-undefinedNumeric(trade.brokerage3_sold), 3)
            trade.days3_held = (trade.date3_sold-trade.date_bought).days

        trade.net_profit_total = undefinedNumeric(trade.profit1_sold) + undefinedNumeric(
            trade.profit2_sold) + undefinedNumeric(trade.profit3_sold)
        trade.profit_loss = round(undefinedNumeric(trade.available_unit) *
                                (undefinedNumeric(trade.last_price)-undefinedNumeric(trade.price_bought)), 3)
        if (trade.available_unit == 0):
            if trade.total_cost != 0:
                trade.profit_loss_percent = round(
                    trade.net_profit_total/trade.total_cost*100, 2)
            else:
                trade.profit_loss_percent = round(trade.net_profit_total/1*100, 2)
        else:
            if trade.price_bought != 0:
                trade.profit_loss_percent = round(
                    (undefinedNumeric(trade.last_price)- undefinedNumeric(trade.price_bought))/undefinedNumeric(trade.price_bought)*100, 2)
            else:
                trade.profit_loss_percent = round(
                    (undefinedNumeric(trade.last_price) - undefinedNumeric(trade.price_bought))/1*100, 2)
            trade.market_value = undefinedNumeric(trade.last_price)*trade.available_unit
        
        trade.save()
        # only check sellIndicator if is false for holdings
        # if (not trade.sell_indicator):
        #     trade.sell_indicator=checkSellIndicator(trade.code,trade.market)
        # after upgrade to python 3.12 throw error for suggest_sell_Date
        # result = checkSellIndicator(trade.code, trade.market, trade.date_bought.strftime(
        #     "%d/%m/%Y"), date.today().strftime("%d/%m/%Y"), trade.price_bought, "Y")
        # if (type(result) is DataFrame and not result.empty):
        #     trade.suggest_sell_date = result['SellPoint'][0]
        #     trade.suggest_sell_price = result["SuggestSellPrice"][0]
        #     trade.suggest_sell_comment = result["Comment"][0]

#args[1] -False, useMinPrice = False, else use True
def findBuyShares_back3years(*args):
    useMinPrice = True
    if (len(args)>=1):
        useMinPrice = False

    sectors = ASXSector.objects.all()
    for sector in sectors:
        #setup arguments
        market="ax"

        asxcompany = ASXCompany.objects.filter(gicssector__asxsector__sector_code__icontains=sector.sector_code)
        lastuploaddate=asxcompany.filter(upload_date__isnull=False).latest('upload_date').upload_date
        sectorcompanies=asxcompany.filter(upload_date__gte=lastuploaddate)

        for company in sectorcompanies:  
            #for testing only, only multiple rows for the same share code
            # if company.code != 'FDV':
            #     continue  

            indicators = []
            dfresults=findBreakpointByShare(company.code,market,date.today().strftime("%d/%m/%Y"),False,indicators,useMinPrice)
            if (len(dfresults)<1):
               continue
            
            for index,dfresult in dfresults.iterrows():
                foundbuy = FindBuySharesLog.objects.filter(code=company.code,breakpoint_date=dfresult["breakpoint_date"])
                if (foundbuy.count()>=1):
                    continue

                print(f'findBuyShares_back3years found share to buy {company.code}')
                findbuy = FindBuySharesLog()
                findbuy.code=company.code
                findbuy.market=company.market
                findbuy.date_researched=dt.now()
                findbuy.breakpoint_date=dfresult["breakpoint_date"]
                findbuy.total_value=dfresult["TotalValue"]
                findbuy.open=dfresult["Open"]
                findbuy.close=dfresult["Close"]
                findbuy.high=dfresult["High"]
                findbuy.low=dfresult["Low"]
                findbuy.volume=dfresult["Volume"]
                #findbuy.ema13=dfresult["EMA13"]
                #findbuy.sma5=dfresult["SMA5"]
                findbuy.sma50=dfresult["sma50"]
                findbuy.sma200=dfresult["sma200"]
                #findbuy.close_diffto_ema13=dfresult["Diff%toEMA13"]
                findbuy.diff_to_sma200=dfresult["Diff%tosma200"]
                findbuy.asxsector=sector
                findbuy.suggest_buy_price=dfresult["SuggestBuyPrice"]
                findbuy.comment=dfresult["Comment"]
                findbuy.save()

                for indicator in indicators:
                    if indicator.breakpoint_date != dfresult['breakpoint_date']:
                        continue

                    foundbuyIndicators = FindBuySharesIndicatorLog.objects.filter(code=company.code,breakpoint_date=dfresult["breakpoint_date"])
                    if (foundbuyIndicators.count()>=1):
                        continue

                    findbuyIndicator = FindBuySharesIndicatorLog()
                    findbuyIndicator.logid = findbuy
                    findbuyIndicator.code = findbuy.code
                    findbuyIndicator.market = findbuy.market
                    findbuyIndicator.breakpoint_date = findbuy.breakpoint_date
                    findbuyIndicator.indicator_name = indicator.indicatorName
                    findbuyIndicator.condition = indicator.condition
                    findbuyIndicator.comment = indicator.comment
                    findbuyIndicator.save()



def findBuyShares_endDate(endDate=date.today()+datetime.timedelta(days=1)):
    sectors = ASXSector.objects.all()
    for sector in sectors:
        #setup arguments
        market="ax"
        #end=date.today()+datetime.timedelta(days=1)
        #end=endDate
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

            if (end> f.iloc[-1].name):
                companyend= f.iloc[-1].name
            else:
                companyend=end
            
            # resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
            #               ,'EMA13','EMA26','SMA5','Diff%toEMA13','EMA5','SMA15','DiffEMA5toSMA15',
            #               'Sector','SuggestBuyPrice']
            
            resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
                  ,'sma50','sma200','Diff%tosma200',
                  'Sector','SuggestBuyPrice','Comment']

            dfresult = pd.DataFrame(columns=resultColumn)
            resultrows=[]
            indicators=[]
            #recentAbove=recentSma5AboveEma13(f,f['High'],companyend,checkNoofdays,company.code,sector,resultrows,indicators,False)
            #recentAbove=findBreakSma200(f,f['High'],company.code,sector,resultrows)
            recentAbove=findSma50BreakSma200(f,f['High'],company.code,sector,resultrows)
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
 