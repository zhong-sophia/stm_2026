import datetime
from datetime import date
from datetime import datetime as dt
from typing import Collection
import pandas as pd
import math
import numpy as np
import json
import csv

from pandas.core import series
from shares.commonclasses import Indicator, TrendAngle
           
def above5daysSMA(close):
    sma_5 = close.rolling(window=5).mean()
    print('Close price')
    print(close.tail())
    print('5 days average')
    print(sma_5.tail())
    diff_5 = close-sma_5
    print('diff of 5 days')
    print(diff_5.tail())
    if (diff_5[-1] >= 0):
        if (diff_5[-2] < 0 and diff_5[-3] < 0 and diff_5[-4] < 0 and diff_5[-5] < 0 and diff_5[-6] < 0):
            print('First above 5 days')


def round_decimals_down(number: float, decimals: int = 2):
    """
    Returns a value rounded down to a specific number of decimal places.
    """
    if not isinstance(decimals, int):
        raise TypeError("decimal places must be an integer")
    elif decimals < 0:
        raise ValueError("decimal places has to be 0 or more")
    elif decimals == 0:
        return math.floor(number)

    factor = 10 ** decimals
    return math.floor(number * factor) / factor

# compare previous 10 days is below 5 days average, 5 days & 25 days difference can't >14%

    
def comparePrevious(diff, compareDate, noOfDays, printDetails):
    fromDate = compareDate + datetime.timedelta(days=noOfDays)
    endDate = compareDate + datetime.timedelta(days=-1)

    diff10 = diff.loc[fromDate:endDate]

    isbreak = True

    count = 0
    # but allow last day >0 and diff<0.003
    for prev10 in diff10.iteritems():
        count += 1
        lastabove = False
        if (count == len(diff10) and prev10[1] > 0 and prev10[1] < 0.003):
            lastabove = True

        if prev10[1] > 0 and not lastabove:
            isbreak = False
            break

    if (isbreak):
        if (printDetails):
            print(f"{compareDate} is breakpoint_date? {isbreak}")
    return isbreak


# sma200 now is uptrend or flat less than 5% degree uptrend, or less than 18.5% difference from high, 8% difference from low),
def comparePreviousSma200(f, asxcode,compareDate,sma200, noOfDays=180, maxDiffPercentHigh=19,maxDiffPercentLow=8):
    isGoodTrend=False
    startingDate = compareDate+datetime.timedelta(days=noOfDays*-1)
    sma200_comparing=sma200.loc[startingDate:compareDate]
    
    highest = sma200_comparing.max()
    lowest =  sma200_comparing.min()
    diffSma200High = (highest-sma200.loc[compareDate])/sma200[compareDate]*100
    diffSma200Low = (sma200.loc[compareDate]-lowest)/lowest*100
    fromDate = compareDate + datetime.timedelta(days=-7)
    endDate = compareDate+ datetime.timedelta(days=-1)
    compare7 = f.loc[fromDate:endDate]['High']
    previousLoc = compare7.tail(1)
    aboveDays = (compare7-sma200).loc[lambda x:x>0]
    #sma200Trend = trendline(sma200_comparing)
    maxAngle=7
    j = 0
    anglesList = []
    exceedingMax = False
    #calculate angle using previous day
    for index,value in sma200_comparing.items():
        if index==endDate:
            break
        calAngle=get_angle(endDate,previousLoc[0],index,value,anglesList)
        if (calAngle>=maxAngle and calAngle<100):
            exceedingMax = True
    
    if (len(aboveDays)<=0 and abs(diffSma200High)< maxDiffPercentHigh 
        and abs(diffSma200Low)< maxDiffPercentLow and not exceedingMax):
        isGoodTrend = True
        csvAnglesList(anglesList,asxcode,compareDate)
    return isGoodTrend

# calculate trend line angle
def trendline(df):
    index=[1,2,3,4]
    data=[1,2,3,4]
    angle_radians = math.atan2(data,index)
    angle_degree= math.degrees(angle_radians)
    trend_degree = degree
    x = df.index.astype(int) / 10**9 #convert datetime to timestamp
    coeffs = np.polyfit(x,df,degree)
    trend_degree = degree
    slope = coeffs[-2]
    return float(slope)

#calculate abs angle
def get_angle(x1,y1,x2,y2,anglesList):
    months=[6,5.5,5,4.5,4,3.5,3,2.5,2,1.5,1,0.5]
    calMonths = find_closest_number(months,abs(x2-x1).days/30)
    calDegree =  math.degrees(math.atan2(abs(y2-y1), calMonths))
    #trendAngle = TrendAngle(x1,x2,y1,y2,calMonths,calDegree)
    #anglesList.concat(trendAngle)
    #end_point=(y1,y2)
    end_point=(1,y2)
    #reference_point=(0,0)
    reference_point=(0,y1)
    angle_radians = np.arctan2(end_point[1]-reference_point[1],end_point[0]-reference_point[0])
    #angle_radians = np.arctan2(y2-y1,calMonths)
    angle_degrees = np.degrees(angle_radians)
    if (angle_degrees<0):
        angle_degrees+=360
    calDegree = angle_degrees
    trendAngle = TrendAngle(x1,x2,y1,y2,calMonths,calDegree)
    anglesList = pd.concat([anglesList,trendAngle],ignore_index=True)

    return calDegree

def jsonAnglesList(anglesList,asxcode,breakingDate):
    json_data=json.dumps([obj.__dict__ for obj in anglesList])

    #export to json dat to a file
    with open('./debugdata/'+asxcode+breakingDate.strftime('%Y-%m-%d')+'.json','w+') as file:
        file.write(json_data)

def csvAnglesList(anglesList,asxcode,breakingDate):
    json_data=json.dumps([obj.__dict__ for obj in anglesList])
    data = json.loads(json_data)
    csv_filename='./debugdata/'+asxcode+breakingDate.strftime('%Y-%m-%d')+'.csv'

    #export to json dat to a file
    if isinstance(data, list) and all(isinstance(item, dict) for item in data):
        keys = data[0].keys() if data else []
        with open(csv_filename, 'w+', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=keys)
            writer.writeheader()
            writer.writerows(data)
 
def find_closest_number(arr, target):
    closest_number = arr[0]  # Assume first element is closest initially
    min_difference = abs(target - closest_number)  # Initialize minimum difference

    for number in arr:
        difference = abs(target - number)
        if difference < min_difference:
            min_difference = difference
            closest_number = number

    return closest_number

def timestamp_to_seconds(timestamp):
    baseStamp = pd.Timestamp(year=1970,month=1,day=1)
    calSeconds = (timestamp-baseStamp).total_seconds()
    return calSeconds

# compare current days is ema5>sma15
def compareCurrent(diff, compareDate, noOfDays, printDetails):
    fromDate = compareDate + datetime.timedelta(days=noOfDays)
    endDate = compareDate + datetime.timedelta(days=noOfDays)

    diff10 = diff.loc[fromDate:endDate]

    isbreak = False

    count = 0
    # but allow last day >0 and diff<0.003
    if len(diff10)>0:
        isbreak = True

    return isbreak

def aboveAverageTotalValue(f,compareDate,noOfDays=200,minAverageValue=100000,minTradingValue=60000):
    fromDate = compareDate + datetime.timedelta(days=noOfDays*-1)
    floc = f.loc[fromDate:compareDate]
    currLoc = f.loc[compareDate]
    totalValue = sum(floc['High']*floc['Volume'])
    averageValue   = totalValue /len(floc)
    tradingValue =currLoc['High'] * currLoc['Volume']
    isAbove = False
    if averageValue > minAverageValue and tradingValue>minTradingValue:
        isAbove = True

    return isAbove
#high-low>10.1%, skip
def compareHighLow(f,compareDate,maxDiffPercent=10.1):
    withinRange = False
    compareF = f.loc[compareDate]
    if compareF is None:
        return withinRange
    
    diffPercent = (compareF['High']-compareF['Low'])/compareF['Low'] * 100
    if diffPercent >= maxDiffPercent:
        withinRange = False
    else:
        withinRange = True

    return withinRange
"""find 5 days average difference with 25 days average less than 0.5%"""


def lessthanHalfPercentDiff(sma_5, sma_25, compareDate, printDetails):
    if (printDetails):
        print(f"compareDate is {compareDate}")
    close25 = sma_25.loc[compareDate]
    close5 = sma_5.loc[compareDate]

    if (printDetails):
        print(f"sma25 price for {compareDate} is {close25}")
        print(f"sma5 price for {compareDate} is {close5}")

    withinrange = False
    if (printDetails):
        print(f"diff% between sma5 & sma25 is {(close25-close5)/close5}")
    if ((close5 >= close25) or ((close25-close5)/close5 < 0.05)):
        print(
            f"5 days average {close5} compare with 25 days average {close25}, the difference {(close25-close5)/close5} less than 0.5%")
        withinrange = True

    return withinrange



"""macd signal:
    macd = ema12-ema26 (Called fast line)
    macd_9(also called signal line or slowline) = macd.ewm(span=9).mean()

    1. macd fastline above slowline(more than  or equal 3 days)<10 day
	2. macd above zero line (macd>0)
	or previous last fastline above zero line 2022-04-14(15), more than 1 month
"""
def macdPositive(f,close, compareDate, printDetails):
    emaStartdate = compareDate + datetime.timedelta(days=-5)
    emaStartdate_20 = compareDate + datetime.timedelta(days=-20)
    emaStartdate_5 = compareDate + datetime.timedelta(days=-5)
    emaStartdate_10 = compareDate + datetime.timedelta(days=-10)
    emaEnddate = compareDate + datetime.timedelta(days=0) 
    emaEnddate_1 = compareDate + datetime.timedelta(days=-1) #excluding current day

    ema_12 = close.ewm(span=12).mean()
    ema_26 = close.ewm(span=26).mean()

    macd = ema_12 - ema_26
    macd9 = macd.ewm(span=9).mean() 
    diff_9 = macd - macd9
    macdPositive_9 = diff_9.loc[lambda x: x>=-0.009]
    macdPositive_9_absolute = diff_9.loc[lambda x: x>=0.009]
    macdNegative_9 = diff_9.loc[lambda x: x< 0]
    isPositive = False

    macdPositive_loc = macdPositive_9.loc[emaStartdate:emaEnddate]
    macdPositive_loc_20 = macdPositive_9_absolute.loc[emaStartdate_20:emaEnddate]
    macdPositive_loc_5 = macdPositive_9.loc[emaStartdate_5:emaEnddate]
    macdNegative_loc = macdNegative_9.loc[emaStartdate:emaEnddate]


    #check the first day ema13<ema26, need to loop all the one, find most recent one
    # belowLastDays = 0
    # for positive in macdPositive.iteritems():
    #     daysdiff = compareDate - positive[0]
    #     belowLastDays = daysdiff.days
    totalPositiveDay = len(macdPositive_loc)-len(macdNegative_loc)
    #sumMacd_9 = diff_9.loc[emaStartdate:emaEnddate].sum() # can't use emaEnddate_1, it will missing the good one like TMS on 17/07/2023 
    #一般连拉六波，出现十字线上影线>=下影线，则不选他，证明买方无力, 没有两条以上上丁线
    tail9 = diff_9.loc[emaStartdate:emaEnddate].tail(9).diff()
    diff_Macd_6=tail9.loc[lambda x: x>=0]
    
    bigCross_no_days=calBigCrossDays(f,emaStartdate_10,emaEnddate_1)
    UpDing_no_days=calUpDingDays(f,emaStartdate_10,emaEnddate_1)
    crossLowBigThanHigh_no_days = calCrossLowBigThanHighDays(f,emaStartdate_10,emaEnddate_1)
    

    if (len(diff_Macd_6)>=6 and 
        bigCross_no_days>0 and
        UpDing_no_days<2 and 
        crossLowBigThanHigh_no_days<1):
        return isPositive


    if (len(macdPositive_loc) > 0 and len(macdPositive_loc_5) > 0 
        and totalPositiveDay <= 10
        #and (sumMacd_9>=0 or isLast4dayUp)  #to remove 
        #and len(diff_Macd_7)>=7  #to remove ECF on 2020-09-04
        and len(macdPositive_loc_20)<=6):  #to remove DOW on 4/11/2022, false alarm
        isPositive = True
    # if (len(macdPositive_loc)>=9):
    #     foundNegative = False
    #     index = macdPositive_loc.index
    #     posStartDate = index[0]
    #     posEndDate = index[len(index)-1]
    #     macdNegative_loc = macdNegative_9.loc[posStartDate:posEndDate]
    #     # #if not found negative one, then is
    #     if (len(macdNegative_loc)>=0):
    #          isPositive = True

    #return belowLastDays
    return isPositive

"""sma200 below Sma50 calculation
   if sma200 below sma50, must sell
   if sma200 below sma50 compare with current date, less than 40 days, means still down trend
"""
def sma200BelowSma50Above30Days(close,compareDate):
    isAbove30days = True
    startDate = compareDate + datetime.timedelta(days=-100)
    endDate = compareDate + datetime.timedelta(days=-1)

    sma_50= close.rolling(window=50).mean()
    sma_200=close.rolling(window=200).mean()

    diffSma200_50 = sma_200 - sma_50
    belowSma200_50 = diffSma200_50.loc[lambda x: x<0]
    belowSma200_50_loc= belowSma200_50.loc[startDate:endDate]

    if (len(belowSma200_50_loc)>0):
        firstBelow = belowSma200_50_loc.index[0]
        daysdiff = compareDate - firstBelow
        if (daysdiff.days <=30):
            isAbove30days = False

    return isAbove30days


"""sma50 below sma200 (must sell)
"""
def sma50BelowSma200(close,compareDate):
    isBelow = False
    startDate = compareDate + datetime.timedelta(days=-100)
    endDate = compareDate + datetime.timedelta(days=-1)

    sma_50= close.rolling(window=50).mean()
    sma_200=close.rolling(window=200).mean()

    diffSma50_200 = sma_50 - sma_200
    belowSma50_200 = diffSma50_200.loc[lambda x: x<0]
    belowSma50_200_loc= belowSma50_200.loc[startDate:endDate]

    if (len(belowSma50_200_loc)>0):
        firstBelow = belowSma50_200_loc.index[0]
        daysdiff = compareDate - firstBelow
        if (daysdiff.days >=1):
            isBelow = True

    return isBelow
"""Has big jump day calculation
   Previous 30days has a big jump, volume increase 15 times than previous day volume
   price on that day high-low/low>15%
   current date volume - big jump day changes <100%
"""
def hasPreviousBigJumpWithin30Days(f,compareDate):
    isBigJumpWithin30Days = False
    startDate = compareDate + datetime.timedelta(days=-40)
    endDate = compareDate + datetime.timedelta(days=-1)

    f['previous_volume']=f['Volume'].shift(1)
    f['previous_volume_average_5'] = f['previous_volume'].rolling(window=5).mean()
    f['Volume_change_percent'] = (f['Volume'] -f['previous_volume_average_5'])/f['previous_volume_average_5']
    last40days = f.loc[startDate:endDate]
    
    last40DaysBigJump = last40days.loc[lambda x:x['Volume_change_percent']>=15]

    if (len(last40DaysBigJump)>0):
        diffPriceChange = (last40DaysBigJump.iloc[0]['High'] - last40DaysBigJump.iloc[0]['Low'])/last40DaysBigJump.iloc[0]['Low']
        if (diffPriceChange>0.15):
            diffVolume_Percent = (last40DaysBigJump.iloc[0]['Volume'] - f.loc[compareDate:compareDate]['Volume'])/last40DaysBigJump.iloc[0]['Volume']
            if (abs(diffVolume_Percent[0])>0.3):
                isBigJumpWithin30Days = True
    
    return isBigJumpWithin30Days
    
"""Has small jump day calculation
   Previous 2 weeks 15 days not reach previous 100 days peak volume
   but if has two days reach previous 100 days peak volume, then is good
   if lowest 5 volume*high's average<35000, then skip it, too low trading value
"""
def reachPreviousPeakVolumeWithin15Days(f,compareDate):
    reachPeakWithin10Days = False
    startDate = compareDate + datetime.timedelta(days=-15) #need to use 15 count as 2 weeks, excluding weekend
    startDate_3month = compareDate + datetime.timedelta(days=-105)
    endDate = compareDate + datetime.timedelta(days=-1)

    last10daysDesc = f.loc[startDate:endDate].sort_values(by='Volume',ascending=False)
    last10daysPeak = last10daysDesc.iloc[:2]['Volume']
    f['Total_Value'] = f['Volume'] * f['High']
    last10daysValueDesc = f.loc[startDate:endDate].sort_values(by='Total_Value',ascending=True)
    last10daysValueDescExcludeZero = last10daysValueDesc.loc[lambda x:x['Volume']>0]

    averageLowest5 = last10daysValueDescExcludeZero.iloc[:5]['Total_Value'].mean()
    if (averageLowest5<45000):
        reachPeakWithin10Days = True
        return reachPeakWithin10Days

    highestVolumeLast3months = f.loc[startDate_3month:startDate]['Volume'].max()
    
    peakWithin10Days_count=0
    for peak in last10daysPeak.iteritems():
        diffVolumeCompareHighest = peak[1]/highestVolumeLast3months

        if (diffVolumeCompareHighest>=0.65):
            peakWithin10Days_count+=1

    #if >1, then is good    
    if peakWithin10Days_count == 1:
        reachPeakWithin10Days = True

    return reachPeakWithin10Days    
    

"""close=open, high>=close, close-low/low<5%"""
def isSmallCross(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"check whether is small cross for {compareLoc}")

    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    iscross = False
    if (printDetails):
        print(
            f"close value is {close}, open value is {open}, high value is {high}, low value is {low}")
    if (close == open and high >= close and (close-low)/low < 0.05 and not (high == low == open)):
        breakpoint_date = compareDate.date()
        condition='close == open and high >= close and (close-low)/low < 0.05 and not (high == low == open)'
        indicatorName='isSmallCross'
        comment = f"small cross appeared on {compareLoc}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        print(f"{comment}")
        iscross = True

    return iscross


"""当天有小十字线出现
(close=open(or abs(close-open/open)<0.5%, high>open, and (volume-previous volume)/previous volume<1
"""


def isSmallCrossDay(f, compareDate, printDetails):
    floc = f.loc[compareDate]

    startDate = compareDate + datetime.timedelta(days=-5)
    chkLoc = f.loc[startDate:compareDate]
    chkLoc2 = chkLoc.tail(2)
    message = ''
    message += "last 2 days trading data are \n {chkLoc2}"

    if (printDetails):
        #print(f"last 2 days trading data are \n {chkLoc2}")
        print(message)

    isCross = False
    prevVolume = 0
    i = 0
    for index, row in chkLoc2.iterrows():
        if i == 0:
            prevVolume = row['Volume']

        if i == 1:
            if (row['High'] > row['Open'] and (row['Close'] == row['Open'] or abs(row['Close']-row['Open'])/row['Open'] < 0.005)):
                message += "on date {index} 出现十字线,close({row['Close']})=open({row['Open']}(or abs(close-open/open)({abs(row['Close']-row['Open'])/row['Open']})<0.5%, high>open"
                #print(
                #    f"on date {index} 出现十字线,close({row['Close']})=open({row['Open']}(or abs(close-open/open)({abs(row['Close']-row['Open'])/row['Open']})<0.5%, high>open")
                print(message)
                isCross = True
                if ((row['Volume']-prevVolume)/prevVolume > 1):
                    message +="Warning! Volume {row['Volume']} increased {(row['Volume']-prevVolume)/prevVolume*100}% from previous volume {prevVolume} more than 100%"
                    #print(
                    #    f"Warning! Volume {row['Volume']} increased {(row['Volume']-prevVolume)/prevVolume*100}% from previous volume {prevVolume} more than 100%")
                    print(message)

        i += 1

    if (isCross):
        indicatorType='SmallCrossDay'

    return isCross,indicatorType,message


"""close=open, high-close>=close-low, high>close, low<close
   high-close/close>0.5%
"""
def calBigCrossDays(f, startDate,endDate):
    compareLoc = f.loc[startDate:endDate]

    bigcross_no_days = 0
    for index, row in compareLoc.iterrows():
        close = row['Close']
        open = row['Open']
        high = row['High']
        low = row['Low']

        if (close == open and high > close and low<close
        and (high-close)/close>=0.005
        and (high-close)>=(close-low)):
             bigcross_no_days +=1

    return bigcross_no_days

"""Last 5 trade days(including itself)有倒T字线出现
(close=low(or abs(close-low)/low<0.5%, high>open
"""


def isReverseTCross(f, compareDate, printDetails):
    startDate = compareDate + datetime.timedelta(days=-10)

    chkLoc = f.loc[startDate:compareDate]
    chkLoc5 = chkLoc.tail(5)
    message = ''

    if (printDetails):
        print(f"last 2 days trading data are \n {chkLoc5}")

    isTCross = False
    for index, row in chkLoc5.iterrows():
        if (row['High'] > row['Open'] and (row['Close'] == row['Low'] or (abs(row['Close']-row['Low']))/row['Low'] <= 0.005)):
            print(f"Last 5 trade days of {compareDate} 出现了倒T字线 on {index}")
            isTCross = True
            break

    if (printDetails):
        if (not isTCross):
            print(f"Last 5 trade days of {compareDate} 没出现倒T")
            print(chkLoc5)

    return isTCross

# 是小十字阳线(open=close, low<open, high-low<6%, high-low>3%,


def isSmallUpCrossDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]
    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallUpCross = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    if (open == close
        and (low < open
             and (high-low)/low >= 0.03
             and (high-low)/low <= 0.06)):
        breakpoint_date = compareDate.date()
        condition='open == close and (low < open and (high-low)/low >= 0.03 and (high-low)/low <= 0.06)'
        indicatorName='isSmallUpCross'
        comment =f"compareDate {compareDate} 是小十字阳线,open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallUpCross = True

    if (printDetails):
        if (isSmallUpCross):
            print(
                f" {comment}")

    return isSmallUpCross


"""当天不是烟囱(open=low, close>open,(high-low)>8.5%
"""


def isChimneyDay(f, compareDate, printDetails):
    chkLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {chkLoc}")

    isChimney = False

    if (chkLoc['Open'] == chkLoc['Low'] and (chkLoc['Close'] > chkLoc['Open'] and (chkLoc['High']-chkLoc['Low'])/chkLoc['Low'] >= 0.085)):
        print(
            f"Warning! compareDate {compareDate} 是烟囱. (open price {chkLoc['Open']}=low price {chkLoc['Low']} and close price {chkLoc['Close']}>open and high price {chkLoc['High']}-low price={(chkLoc['High']-chkLoc['Low'])/chkLoc['Low']*100}%>8.5%")
        isChimney = True

    if (printDetails):
        if (not isChimney):
            print(
                f" compareDate {compareDate} 不是烟囱,open price {chkLoc['Open']}, low price {chkLoc['Low']},high price {chkLoc['High']}")

    return isChimney


"""当天是小烟囱((open=low, close>open,(high-low)>8.5%，(high-low)<10%
"""


def isSmallChimneyDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallChimney = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    if (open == low and close > open
        and (high-low)/low >= 0.085
            and (high-low)/low < 0.1):
        breakpoint_date = compareDate.date()
        condition='open == low and close > open and (high-low)/low >= 0.085 and (high-low)/low < 0.1'
        indicatorName='isSmallChimney'
        comment = f"compareDate {compareDate} 是小烟囱open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallChimney = True

    if (printDetails):
        if (isSmallChimney):
            print(f"{comment}")

    return isSmallChimney


"""当天是小上丁线 close=open=low, high >open,(high-low)>2.8%,high-low<8%,允许有变种， 
always open-low>0%, open-low<2.5%
but close-open>0%, close-open<1.5%

"""


def isSmallUpDingDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallUpDing = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    diffCloseOpen = (close-open)/open
    diffOpenLow = (open-low)/low

    if ((open == low or ((open-low)/low >= 0 and (open-low)/low < 0.025))
        and (open == close or ((close-open)/open >= 0 and (close-open)/open < 0.015))
        and high > open
        and (high-low)/low > 0.028
        and (high-low)/low < 0.08):
        breakpoint_date = compareDate.date()
        condition='(open == low or ((open-low)/low >= 0 and (open-low)/low < 0.025)) and (open == close or ((close-open)/open >= 0 and (close-open)/open < 0.015)) and high > open and (high-low)/low > 0.028 and (high-low)/low < 0.08'
        indicatorName='isSmallUpDing'
        comment=f"compareDate {compareDate} 是小上丁线open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallUpDing = True

    if (printDetails):
        if (isSmallUpDing):
            print(
                f" {comment}")

    return isSmallUpDing


"""当天是上丁线 close=open=low, high >open,(high-low)>2.8%,high-low<8%,允许有变种， 
 close-open<1.5%
"""
def calUpDingDays(f, startDate,endDate):
    compareLoc = f.loc[startDate:endDate]

    UpDing_no_days=0

    for index,row in compareLoc.iterrows():
        close = row['Close']
        open = row['Open']
        high = row['High']
        low = row['Low']

        if (open == low and 
            (open == close or  (close>open and (close-open)/open < 0.011))
            and high > open
            and (high-low)/low > 0.005
            and (high-low)/low < 0.08):
            UpDing_no_days +=1

    return UpDing_no_days

"""当天是下影高于上影十字线 close=open, high >open,(close-low)>high-close
"""
def calCrossLowBigThanHighDays(f, startDate,endDate):
    compareLoc = f.loc[startDate:endDate]

    crossLowBigThanHigh_no_days=0

    for index,row in compareLoc.iterrows():
        close = row['Close']
        open = row['Open']
        high = row['High']
        low = row['Low']

        if (open == close
            and high>open 
            and (open-low) > (high-open)):
            crossLowBigThanHigh_no_days +=1

    return crossLowBigThanHigh_no_days

"""当天是小光头阳蜡烛(open=low, close>open,high=close ,(high-low)<3%

"""


def isSmallBaldCandleDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallBaldCandle = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']
   
    if (close > open
        and open == low
        # or (chkLoc['Open']-chkLoc['Low']/chkLoc['Low']<0.006))
        and high == close
        # or (chkLoc['High']-chkLoc['Close']/chkLoc['Close']<0.006))
        and (high-low)/low < 0.03
            and (high-low)/low > 0.005):
        breakpoint_date = compareDate.date()
        condition='close > open and open == low and high == close and (high-low)/low < 0.03 and (high-low)/low > 0.005'
        indicatorName='isSmallBaldCandle'
        comment=f"compareDate {compareDate} 是小光头阳蜡烛open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallBaldCandle = True

    if (printDetails):
        if (isSmallBaldCandle):
            print(
                f"{comment}")

    return isSmallBaldCandle


"""2. 是小阳线(close>open,high>close,(close-low)<15% and (close-low)>5%,high-close<10%,high-close>3%)
"""


def isSmallGreenTailDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallGreenTail = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    if (close > open
        and high > close 
        and (close-low)/low > 0.05
        and (close-low)/low < 0.15
        and (high-close)/close < 0.1
        and (high-close)/close > 0.03):
        breakpoint_date = compareDate.date()
        condition='close > open and high > close and (close-low)/low > 0.05 and (close-low)/low < 0.15 and (high-close)/close < 0.1 and (high-close)/close > 0.03'
        indicatorName='isSmallGreenTail'
        comment=f"compareDate {compareDate} 是小阳线open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallGreenTail = True

    if (printDetails):
        if (isSmallGreenTail):
            print(
                f" {comment}")

    return isSmallGreenTail


"""当天是小光头阳线(open>low, open-low<0.5%, close>open,(high-low)>6%，(high-low)<8%

"""


def isSmallBaldGreenDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallBaldGreen = False
    
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    if (open > low and (open-low)/low < 0.005
        and close > open
        and (high-low)/low > 0.06
            and (high-low)/low < 0.08):
        breakpoint_date = compareDate.date()
        condition='open > low and (open-low)/low < 0.005  and close > open and (high-low)/low > 0.06 and (high-low)/low < 0.08'
        indicatorName='isSmallBaldGreen'
        comment =f"compareDate {compareDate} 是小光头阳线open price {open}, low price {low},high price {high}"
        indicator = Indicator(compareDate,indicatorName,condition,comment)
        indicators.append(indicator)
        isSmallBaldGreen = True

    if (printDetails):
        if (isSmallBaldGreen):
            print(
                f" {comment}")

    return isSmallBaldGreen


"""当天是小尾巴阳线(close>open,high=close,low<open,(high-low)<6% and high-low>2%

"""


def isSmallTailGreenDay(f, compareDate, printDetails,indicators):
    compareLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {compareLoc}")

    isSmallTailGreen = False
    close = compareLoc['Close']
    open = compareLoc['Open']
    high = compareLoc['High']
    low = compareLoc['Low']

    if (close > open
        and high == close
        and low < open
        and (high-low)/low > 0.02
        and (high-low)/low< 0.06):
        breakpoint_date = compareDate.date()
        condition='close > open and high == close and low < open and (high-low)/low > 0.02 and (high-low)/low< 0.06'
        indicatorName='isSmallTailGreen'
        comment =f"compareDate {compareDate} 是小尾巴阳线(close>open,high=close，(high-low)<6%,open price {open}, low price {low},high price {high}"
        indicator = Indicator(breakpoint_date,indicatorName,condition,comment)
        indicators.concat(indicator)
        isSmallTailGreen = True

    if (printDetails):
        if (isSmallTailGreen):
            print(
                f" {comment}")

    return isSmallTailGreen


"""当天不是光头大阳线(close-open>7%, high=close,low<>open

"""


def isBigBaldGreenDay(f, compareDate, printDetails):
    chkLoc = f.loc[compareDate]

    if (printDetails):
        print(f"compareDate trading data are \n {chkLoc}")

    isBigBaldGreen = False

    if (chkLoc['High'] == chkLoc['Close']
        and chkLoc['Low'] != chkLoc['Open']
            and (chkLoc['Close']-chkLoc['Open'])/chkLoc['Open'] > 0.07):
        isBigBaldGreen = True

    if (printDetails):
        if (isBigBaldGreen):
            print(
                f" compareDate {compareDate} 是小光头阳线open price {chkLoc['Open']}, low price {chkLoc['Low']},high price {chkLoc['High']}")

    return isBigBaldGreen

# 跳空 abs(open-previous high)>0% and <2.1%, close<previous close,
# close<open, high>=open,
# volume -previous volume>=200%(that day or prevous day),
# previous 5 days,3 days are up,
# ,sell price use (close-low)*0.25+low, (changed from (high-low)*0.25+low for egr round down the price must sell on next day.


def isBigDownGapDay(f, compareDate):
    startDate = compareDate + datetime.timedelta(days=-7)

    threeloc = f.loc[startDate:compareDate]

    chkLoc = threeloc.tail(1)
    prevLoc = threeloc.iloc[-2:-1]
    prevLoc1 = threeloc.iloc[-3:-2]
    prevLoc2 = threeloc.iloc[-4:-3]

    isBigDownGap = False

    ppercent = abs(
        (getValue(chkLoc['Open'])-getValue(prevLoc['High']))/getValue(prevLoc['High']))
    diffhighlow = (getValue(chkLoc['High']) -
                   getValue(chkLoc['Low']))/getValue(chkLoc['Low'])
    highestvpercent = 0
    highesttotalValue = 0
    if (getValue(prevLoc['Volume']) > 0):
        highestvpercent = (getValue(
            chkLoc['Volume'])-getValue(prevLoc['Volume']))/getValue(prevLoc['Volume'])
        highesttotalValue = getValue(
            chkLoc['Volume'])*(getValue(chkLoc['High'])+getValue(chkLoc['Low']))/2

    if (getValue(prevLoc1['Volume']) > 0
            and (highestvpercent < (getValue(prevLoc['Volume'])-getValue(prevLoc1['Volume']))/getValue(prevLoc1['Volume']))):
        highestvpercent = (getValue(
            prevLoc['Volume'])-getValue(prevLoc1['Volume']))/getValue(prevLoc1['Volume'])
        highesttotalValue = getValue(
            prevLoc['Volume'])*(getValue(prevLoc['High'])+getValue(prevLoc['Low']))/2

    if (getValue(prevLoc2['Volume']) is not None and getValue(prevLoc2['Volume']) > 0
            and (highestvpercent < (getValue(prevLoc1['Volume'])-getValue(prevLoc2['Volume']))/getValue(prevLoc2['Volume']))):
        highestvpercent = (getValue(
            prevLoc1['Volume'])-getValue(prevLoc2['Volume']))/getValue(prevLoc2['Volume'])
        highesttotalValue = getValue(
            prevLoc1['Volume'])*(getValue(prevLoc1['High'])+getValue(prevLoc1['Low']))/2

    sellprice = 0
    if (ppercent >= 0 and ppercent < 0.021
       and getValue(chkLoc['Close']) < getValue(prevLoc['Close'])
       and getValue(chkLoc['Close']) < getValue(chkLoc['Open'])
       and (highestvpercent >= 1.32 or (highestvpercent > 0.9 and highesttotalValue > 2100000))
       and getDaysUpWithin5days(f, compareDate) >= 2):
        sellprice = round_decimals_down(
            (getValue(chkLoc['Close'])-getValue(chkLoc['Low']))*0.25+getValue(chkLoc['Low']), 3)

    return sellprice

# compare how many days are up within last no of days


def getDaysUpWithin5days(f, compareDate, noOfdays=5):
    fromDate = compareDate + datetime.timedelta(days=-7)
    endDate = compareDate+datetime.timedelta(days=-1)

    compare5 = f.loc[fromDate:endDate]

    while (len(compare5) < noOfdays):
        diffdays = len(compare5)-noOfdays
        fromDate = fromDate+datetime.timedelta(days=diffdays)
        if fromDate < f.iloc[0].name:
            startDate = f.iloc[0].name
            compare5 = f.loc[fromDate:endDate]
            break
        else:
            compare5 = f.loc[fromDate:endDate]

    daysUp = 0
    for index, row in compare5.iterrows():
        if row['Close'] >= row['Open']:
            daysUp += 1

    return daysUp

# compare how many days are candle within last no of days including that day
# 大蜡烛close>open>= 1 days and close-open/open>=0.025 (open-low)/low<0.009(almost same), high-close/close<0.009
# and on that day(prior or after) volume increased more than 40%, less than 425%, or >800 for JMS excluding compare date
# for psc, make sure candle length/f63gap>0.05
# (almost same) 但不是超大蜡烛 (high-low)/low<0.14


def getDaysMediumCandleWithin7days(f, compareDate, noOfdays=7):
    fromDate = compareDate + datetime.timedelta(days=-7)
    endDate = compareDate

    compare7 = f.loc[fromDate:endDate]
    # check 3 month high,low
    f63 = f.iloc[-63:]
    f63high = f63.max()
    f63low = f63.min()
    f63gap = f63high['High']-f63low['Low']

    while (len(compare7) < noOfdays):
        diffdays = len(compare7)-noOfdays
        fromDate = fromDate+datetime.timedelta(days=diffdays)
        if fromDate < f.iloc[0].name:
            startDate = f.iloc[0].name
            compare7 = f.loc[fromDate:endDate]
            break
        else:
            compare7 = f.loc[fromDate:endDate]

    daysCandle = 0
    prevVolume = 1
    for index, row in compare7.iterrows():
        if (index != compareDate
            and row['Close'] > row['Open']
            and (row['Close']-row['Open'])/row['Open'] >= 0.015
            and (row['Close']-row['Open'])/f63gap > 0.05
            and (row['Open']-row['Low'])/row['Low'] < 0.009
            and (row['High']-row['Close'])/row['Close'] < 0.009
                and (row['High']-row['Low'])/row['Low'] < 0.14):
            vpercent = getVolumeIncreasePercentWith3days(f, index)
            if (vpercent > 0.4
                    and vpercent < 4.25 or vpercent > 8):
                daysCandle += 1

        prevVolume = row['Volume']

    return daysCandle


def getTotalValue(f, compareDate):
    floc = f.loc[compareDate]
    totalvalue = floc['Close']*floc['Volume']
    return totalvalue


def getValue(seriesname):
    for index, value in seriesname.items():
        return value


def getIndexDataFrame(dataframeName):
    for index, row in dataframeName.iterrows():
        return index


def getIndex(seriesname):
    for index, value in seriesname.items():
        return index


"""check within 1 month whether can reach 20% return, high-close/close>=20%"""


def printBreakPoint(f, checkDate, printDetails):
    if (printDetails):
        print(f"type of checkDate is {type(checkDate)}")
    startDate = checkDate+datetime.timedelta(days=-7)
    endDate = checkDate + datetime.timedelta(days=50)

    checkLoc = f.loc[startDate:endDate]
    if (printDetails):
        print(checkLoc)
    checkClose = f.loc[checkDate]['Close']
    # 5-23 reach 0.795, meet 20% increase, less than one month
    reach20 = False
    #print(f"type of checkloc {type(checkLoc)}")
    for index, row in checkLoc.iterrows():
        #print(f"loc type {type(row)},  loc index value{index}, loc close value{row['Close']}")
        if (row['Close'] >= checkClose*1.2 and index > checkDate):
            daydiff = index - checkDate
            print(
                f"{checkDate} price {checkClose} reached 20% on {index} with price {row['Close']} within {daydiff.days} days")
            reach20 = True
            break

    return reach20


"""close>open, and volume increase 70% of previous day"""


def volumeIncrease(f, compareDate, printDetails):
    startDate = compareDate + datetime.timedelta(days=-7)

    threeloc = f.loc[startDate:compareDate]

    breakloc = threeloc.tail(1)
    prevloc = threeloc.iloc[-2:-1]

    if (printDetails):
        print(f"start date is {startDate}")
        print(f"type of breakloc: {type(breakloc)}")
        print(f"break loc detail {breakloc}")
        print(f"previous loc detail {prevloc}")

    volIncreased = False
    volume = breakloc['Volume']
    #print(f"type of volume {type(volume)}")
    #print(f"volume {volume} has value {getValue(volume)}")
    if (getValue(prevloc['Volume']) == 0):
        vpercent = 0
    else:
        vpercent = (getValue(
            breakloc['Volume'])-getValue(prevloc['Volume']))/getValue(prevloc['Volume'])
    if (printDetails):
        print(f"volume increased {vpercent}")
    # no need to check close>=open, only check increase percent>=0.5
    # if (getValue(breakloc['Close'])>=getValue(breakloc['Open']) and vpercent>=0.5):
    if (vpercent >= 0.7):
        print(
            f"{getIndexDataFrame(breakloc)} volume {getValue(breakloc['Volume'])} total value {getValue(breakloc['Volume'])*getValue(breakloc['Close'])} compare with {getIndexDataFrame(prevloc)} volume {getValue(prevloc['Volume'])} increased {vpercent} more than 70%")
        volIncreased = True

    return volIncreased


"""close>open, and volume increase 70% of previous day"""


def getVolumeIncreasePercent(f, compareDate, printDetails):
    startDate = compareDate + datetime.timedelta(days=-7)

    threeloc = f.loc[startDate:compareDate]

    breakloc = threeloc.tail(1)
    prevloc = threeloc.iloc[-2:-1]

    volIncreased = False
    volume = breakloc['Volume']
    #print(f"type of volume {type(volume)}")
    #print(f"volume {volume} has value {getValue(volume)}")
    if (getValue(prevloc['Volume']) == 0 or getValue(prevloc['Volume']) is None):
        vpercent = 0
    else:
        vpercent = (getValue(
            breakloc['Volume'])-getValue(prevloc['Volume']))/getValue(prevloc['Volume'])
    if (printDetails):
        print(f"volume increased {vpercent}")

    return vpercent


"""prior day, current day, day after, highest volumeIncrease(must close>open)"""


def getVolumeIncreasePercentWith3days(f, compareDate):
    startDate = compareDate + datetime.timedelta(days=-5)
    endDate = compareDate + datetime.timedelta(days=4)

    compare3 = f.loc[startDate:endDate]
    index3 = []
    previndex = startDate
    previndex = startDate
    foundindex = False
    count = 0
    for index, row in compare3.iterrows():
        if (index == compareDate):
            break
        count += 1

    find3 = compare3.iloc[count-2:count+2]
    prevVolume = 1
    vpercent = 0
    count = 0
    for index, row in find3.iterrows():
        if (count >= 1 and prevVolume > 0
            and row['Close'] > row['Open']
                and (row['Volume']-prevVolume)/prevVolume > vpercent):
            vpercent = (row['Volume']-prevVolume)/prevVolume

        prevVolume = row['Volume']
        count += 1

    return vpercent


"""volume increase >=80% within 7 days highest day close>lowest day close or maxloc close>=open) """


def volumeIncreaseWithin7days(f, compareDate, printDetails, changePercent=0.8):
    startDate = compareDate + datetime.timedelta(days=-7)

    threeloc = f.loc[startDate:compareDate]

    volIncreased = False
    # closeHigherloc=threeloc[threeloc['Close']>=threeloc['Open']]
    # maxloc=closeHigherloc[closeHigherloc['Volume']==closeHigherloc['Volume'].max()]
    maxloc = threeloc[threeloc['Volume'] == threeloc['Volume'].max()]
    minloc = threeloc[threeloc['Volume'] == threeloc['Volume'].min()]

    if (getValue(minloc['Volume']) > 0 and getValue(maxloc['Volume']) > 0):
        vpercent = (getValue(
            maxloc['Volume'])-getValue(minloc['Volume']))/getValue(minloc['Volume'])
        if (printDetails):
            print(f"maxloc value \n {maxloc}")
            print(f"minloc value \n {minloc}")
            print(f"volume increased {vpercent}")
        if (getValue(maxloc['Close']) >= getValue(minloc['Close']) and vpercent >= 0.8):
            # if (vpercent>=0.7):
            print(
                f"within 7 days,{getIndexDataFrame(maxloc)} volume {getValue(maxloc['Volume'])} total value {getValue(maxloc['Volume'])*getValue(maxloc['Close'])} compare with {getIndexDataFrame(minloc)} volume {getValue(minloc['Volume'])} increased {vpercent} more than 80%")
            volIncreased = True
        if (not volIncreased):
            closeHigherloc = threeloc[threeloc['Close'] >= threeloc['Open']]
            maxloc = closeHigherloc[closeHigherloc['Volume']
                                    == closeHigherloc['Volume'].max()]
            if getValue(minloc['Volume']) == 0 or getValue(maxloc['Volume']) is None:
                vpercent = 0
            else:
                vpercent = (getValue(
                    maxloc['Volume'])-getValue(minloc['Volume']))/getValue(minloc['Volume'])
            if (printDetails):
                print(f"maxloc value \n {maxloc}")
                print(f"minloc value \n {minloc}")
                print(f"volume increased {vpercent}")
            if (vpercent >= changePercent and getValue(maxloc['Close']) >= getValue(maxloc['Open'])):
                print(
                    f"within 7 days,{getIndexDataFrame(maxloc)} volume {getValue(maxloc['Volume'])} total value {getValue(maxloc['Volume'])*getValue(maxloc['Close'])} compare with {getIndexDataFrame(minloc)} volume {getValue(minloc['Volume'])} increased {vpercent} more than 80%")
                volIncreased = True

    return volIncreased


"""阳线 within 10 days compare with previous day  """


def GreenCandlePreviousDays(f, compareDate, noOfDays):
    fromDate = compareDate + datetime.timedelta(days=noOfDays)
    endDate = compareDate + datetime.timedelta(days=-1)

    compare10 = f.loc[fromDate:endDate]
    while len(compare10) < 10:
        missingdays = len(compare10) - 10
        fromDate = fromDate+datetime.timedelta(days=missingdays)
        if fromDate < f.iloc[0].name:
            fromDate = f.iloc[0].name
            compare10 = f.loc[fromDate:endDate]
            break
        else:
            compare10 = f.loc[fromDate:endDate]

    #df[df.apply(lambda x: x['col1'] != x['col2'], axis = 1)]
    greendays = compare10.loc[lambda x: x['Close'] > x['Open']]
    crossdays = compare10.loc[lambda x: x['Close'] == x['Open']]
    crossdays = crossdays.loc[lambda x: x['High'] > x['Open']]
    if (len(greendays) < 5 and len(crossdays) > 0):
        frames = [greendays, crossdays]
        greendays = pd.concat(frames)
    return len(greendays)


"""volume increase >=80% within 7 days compare with previous day  """


def volumeIncreasePreviousDays(f, compareDate, noOfDays, changePercent=0.8):
    fromDate = compareDate + datetime.timedelta(days=noOfDays)
    endDate = compareDate + datetime.timedelta(days=-1)

    diffvol10 = f.loc[fromDate:endDate]['Volume']

    volIncreasedDays = 0
    count = 0
    for prev10 in diffvol10.iteritems():
        if (count >= 1):
            vpercent = 0
            if (diffvol10[count-1] is not None
                    and diffvol10[count-1] != 0):
                vpercent = (prev10[1]-diffvol10[count-1])/diffvol10[count-1]
            if vpercent > changePercent:
                volIncreasedDays += 1

        count += 1

    return volIncreasedDays


""" Bub
breakpoint_date	Chart	condition
3/6/2021		1. Sma15>ema13, previous 10 days, sma15<ema13
		2. 上丁线 close=open=low, high >open,(high-low)>4%,high-low<8%
		3. Volume didn't increase too much
		        
1/4/2020		1. Sma15>ema13, previous 10 days, sma15<ema13
		
		2. 是小烟囱(open=low, close>open,(high-low)>8.5%，(high-low)<10%
		3. Vol ume didn't increase too much
1/7/2019		1. Sma15>ema13, previous 10 days, sma15<ema13
		
		2. 是小光头阳线(open>low, open-low<0.5%, close>open,(high-low)>6%，(high-low)<8%
		3. Volume didn't increase too much
Myr
25/05/2021		1. Sma15>ema13, previous 10 days, sma15<ema13
		
		2. 是小十字阳线(open=close, low<open, high-low<6%, high-low>3%,
		3. Volume didn't increase too much
        23/10/2020

23/10/2021 1. Sma15>ema13, previous 10 days, sma15<ema13
  2. 是小蜡烛(open=low, close>open,high=close,(high-low)<3%
  3. Volume didn't increase too much
15/4/2020 1. Sma15>ema13, previous 10 days, sma15<ema13
  2. 是小阳线(close>open,high=close,(close-low)<15%,high-close<10%)
  3. Volume didn't increase too much
28/2/2019 1. Sma15>ema13, previous 10 days, sma15<ema13
  2. 是小尾巴阳线(close>open,high=close，(high-low)<6%
  3. Volume didn't increase too much
18/08/2023
  use ema5 compare with sma15, if ema5>sma15, then means uptrend
20/08/2023
  use macd to make sure is uptrend, ema12>ema26 less than 9 days
"""


def recentSma5AboveEma13(f, close, compareDate, noOfDays, asxcode, asxindex, resultrows,indicatorResults, printDetails,useMinPrice=True):
    sma_5 = close.rolling(window=5).mean()
    sma_15 = close.rolling(window=15).mean()
    sma_25 = close.rolling(window=25).mean()
    ema_5 = close.ewm(span=5, adjust=False).mean()
    ema_13 = close.ewm(span=13, adjust=False).mean()
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()

    diff_5 = sma_5-ema_13
    aboveEma13 = diff_5.loc[lambda x: x > 0]

    #must ema5>sma_15
    diff_ema5_sma_15=ema_5-sma_15
    aboveSma15=diff_ema5_sma_15.loc[lambda x: x>0]

    foundRecent = False
    for above in aboveEma13.iteritems():
        rowIndicators=[]
        if (not isinstance(compareDate,pd.Timestamp)):
           print(
             f"compareDate {compareDate} for asxcode {asxcode} is not timeStamp")
           continue
        if (not isinstance(above[0],pd.Timestamp)):
           print(
             f"above[0] {above[0]} for asxcode {asxcode} is not timeStamp")
           continue

        daysdiff = compareDate - above[0]
        if (daysdiff.days >= abs(noOfDays)):
            if (printDetails):
                print(
                    f"recent sma5 above ema13 date {above[0]} is more than 7 days away from {compareDate}")

            continue

        if not compareCurrent(aboveSma15,above[0], 0, False):
            continue
      
        if (comparePrevious(diff_5, above[0], -10, False)):
            if (printDetails):
                printBreakPoint(above[0], True)

            # Volume didn't increase too much less than 10%
            vpercent = getVolumeIncreasePercent(f, above[0], False)
            greendays = GreenCandlePreviousDays(f, above[0], -10)
            mediumCandledays = getDaysMediumCandleWithin7days(f, above[0])
            if ((vpercent < 1.2
                and (vpercent > -0.4 or (vpercent <= -0.4 and volumeIncreasePreviousDays(f, above[0], -7, 3.0) >= 1)))
                and not isBigBaldGreenDay(f, above[0], False)
                and getTotalValue(f, above[0]) > 55000
                and greendays >= 5
                    and mediumCandledays < 1):
                
                #macd ema13, ema26 above macd9 less than 10 days(inclusive), excluding too many good one
                #remove macd check, excluding too many good one
                #if (not macdPositive(f,close,above[0],False)):
                #    continue   

                #sma200 < sma50 more than 30 days, no need this one, only check macd
                if (not sma200BelowSma50Above30Days(close,above[0])):
                    continue 

                #previous 30 days shouldn't have a big jump days below method is decrease accuracy
                #if (hasPreviousBigJumpWithin30Days(f,above[0])):
                #    continue 

                #previous 10 days shouldn't reach last 100 days peak volume,below method is decrease accuracy
                #if (reachPreviousPeakVolumeWithin15Days(f,above[0])):
                #    continue 

                #check all the indicators
                isSmallChimneyDay(f, above[0], False,rowIndicators)
                isSmallBaldGreenDay(f, above[0], False,rowIndicators)
                isSmallBaldCandleDay(f, above[0], False,rowIndicators)
                isSmallTailGreenDay(f, above[0], False,rowIndicators)
                #isSmallUpCrossDay(f, above[0], False,indicators)
                isSmallGreenTailDay(f, above[0], False,rowIndicators)
                #isSmallUpDingDay(f, above[0], False,indicators)
                if rowIndicators:
                    print(f"found recent breakpoint_date {above[0]}")
                    floc = f.loc[above[0]]
                    ema5 = ema_5.loc[above[0]]
                    ema13 = ema_13.loc[above[0]]
                    ema26 = ema_26.loc[above[0]]
                    sma5 = sma_5.loc[above[0]]
                    sma15=sma_15.loc[above[0]]
                    ema13Diff = round((sma5-ema13)/ema13*100, 3)
                    ema5DiffSma15 = round((ema5-sma15)/sma15*100,3)
                    # suggestBuyprice = round(
                    #     (floc['High']-floc['Low'])/2+floc['Low'], 3)
                    suggestBuyprice = CalBuyPrice(f,above[0],useMinPrice)
                    # resultColumn=['Asxcode','breakpoint_date','TotalValue','Close','High','Low','Sector']
                    indicator = rowIndicators[0]
                    resultrows.extend([asxcode, above[0].date(), floc['Close']*floc['Volume'], floc['Open'], floc['Close'],
                                      floc['High'], floc['Low'], int(floc['Volume']), 
                                      ema13, ema26,sma5, ema13Diff,
                                      ema5,sma15,ema5DiffSma15,
                                      asxindex, suggestBuyprice,
                                      indicator.indicatorName,indicator.condition,indicator.comment])
                    foundRecent = True
                    indicatorResults.append(rowIndicators)
                    print(f"resultrows value {resultrows}")
                    break

    return foundRecent


""" Bub
breakpoint_date	Chart	condition
3/6/2021		1. Sma15>ema13, previous 10 days, sma15<ema13
		2. 上丁线 close=open=low, high >open,(high-low)>4%,high-low<8%
		3. Volume didn't increase too much
		        
1/4/2020		1. Sma15>ema13, previous 10 days, sma15<ema13
		
		2. 是小烟囱(open=low, close>open,(high-low)>8.5%，(high-low)<10%
		3. Vol ume didn't increase too much
1/7/2019		1. Sma15>ema13, previous 10 days, sma15<ema13
		
		2. 是小光头阳线(open>low, open-low<0.5%, close>open,(high-low)>6%，(high-low)<8%
		3. Volume didn't increase too much
4/3/2019 1. Sma15>ema13, previous 10 days, sma15<ema13
2.是特殊小蜡烛(open=low, close>open,high-close<0.6%,(high-low)<4%
3.Volume didn't increase too much
 """


def findSma5AboveEma13(f, close, printDetails, asxcode, asxindex, dfresult,indicatorResults,useMinPrice=True):
    sma_5 = close.rolling(window=5).mean()
    sma_25 = close.rolling(window=25).mean()
    sma_15 = close.rolling(window=15).mean()
    ema_5 = close.ewm(span=5,adjust=False).mean()
    ema_13 = close.ewm(span=13, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()

    diff_5 = sma_5-ema_13
    aboveEma13 = diff_5.loc[lambda x: x > 0]

    diff_ema5_sma_15=ema_5-sma_15
    aboveSma15 = diff_ema5_sma_15.loc[lambda x: x > 0]

    foundRecent = False
    resultColumn = ['Asxcode', 'breakpoint_date', 'TotalValue', 'Open', 'Close', 'High',
                    'Low', 'Volume', 
                    'EMA13','EMA26','SMA5', 'Diff%toEMA13',
                    'EMA5','SMA15','DiffEMA5toSMA15',
                      'Sector', 'SuggestBuyPrice',
                    'indicatorName','condition','comment']
    for above in aboveEma13.iteritems():
        aboveAverage = False
        resultrows = []
        rowIndicators = []

        #must ema5>sma_15
        if not compareCurrent(aboveSma15,above[0], 0, False):
          continue
        
        if (comparePrevious(diff_5, above[0], -10, True)):
            if (printDetails):
                printBreakPoint(above[0], True)

            # Volume didn't increase too much less than 120%, totalvalue>55000
            vpercent = getVolumeIncreasePercent(f, above[0], False)
            greendays = GreenCandlePreviousDays(f, above[0], -10)
            mediumCandledays = getDaysMediumCandleWithin7days(f, above[0])

            if ((vpercent < 1.2
                and (vpercent > -0.4 or (vpercent <= -0.4 and volumeIncreasePreviousDays(f, above[0], -7, 3.0) >= 1)))
                and not isBigBaldGreenDay(f, above[0], False)
                and getTotalValue(f, above[0]) > 55000
                and greendays >= 5
                    and mediumCandledays < 1):
                
                
                #macd ema13, ema26 above macd9 less than 10 days(inclusive), no need this one, remove too many good one
                #remove macd comparision, remove too many good one
                #if (not macdPositive(f,close,above[0],False)):
                #    continue

                #sma50 < sma200 more than 30 days below method is decrease accuracy
                if (not sma200BelowSma50Above30Days(close,above[0])):
                    continue 

                #previous 30 days shouldn't have a big jump days,below method is decrease accuracy
                #if (hasPreviousBigJumpWithin30Days(f,above[0])):
                #    continue 

                #previous 10 days shouldn't reach last 100 days peak volume
                #if (reachPreviousPeakVolumeWithin15Days(f,above[0])):
                #    continue 

                #check all
                isSmallChimneyDay(f, above[0], False,rowIndicators)
                isSmallBaldGreenDay(f, above[0], False,rowIndicators)
                isSmallBaldCandleDay(f, above[0], False,rowIndicators)
                isSmallTailGreenDay(f, above[0], False,rowIndicators)
                #isSmallUpCrossDay(f, above[0], False,indicators)
                isSmallGreenTailDay(f, above[0], False,rowIndicators)
                #isSmallUpDingDay(f, above[0], False,indicators)
                if (rowIndicators):
                    print(f"found recent breakpoint_date {above[0]}")
                    floc = f.loc[above[0]]
                    ema13 = ema_13.loc[above[0]]
                    ema26 = ema_26.loc[above[0]]
                    ema5 = ema_5.loc[above[0]]
                    sma5 = sma_5.loc[above[0]]
                    sma15 = sma_15.loc[above[0]]
                    ema13Diff = round((sma5-ema13)/ema13*100, 3)
                    ema5Diff = round(ema5-sma15,3)
                    suggestBuyprice = CalBuyPrice(f,above[0],useMinPrice)
                    # resultColumn=['Asxcode','breakpoint_date','TotalValue','Close','High','Low','Sector']
                    #i=0
                    for indicator in rowIndicators:
                        resultrows.extend([asxcode, above[0].date(), floc['Close']*floc['Volume'], floc['Open'], floc['Close'],floc['High'],
                                           floc['Low'], int(floc['Volume']), 
                                      ema13, ema26,sma5, ema13Diff,
                                      ema5,sma15,ema5Diff,
                                      asxindex, suggestBuyprice,
                                      indicator.indicatorName,indicator.condition,indicator.comment])
                        a_series = pd.Series(resultrows, index=dfresult.columns)
                        #a_series = pd.Series(resultrows, index=i)
                        dfresult = pd.concat([a_series,dfresult], ignore_index=True)
                        indicatorResults.append(indicator)

                        resultrows.clear()
                        #i+=1

                    aboveAverage = True

    return dfresult


#1. sma200 above sma50
#2. high just above sma200,  (sma200 before is downtrend, now is uptrend or flat, less than 5% degree), 
#3 .before high is below sma200, buy it at 2% of previous close price(just buy it next day, maximum is 2% of previous close price)
#(before is below sma200, 
#(no need this condition: and sma200 is not downtrend within last 3 days),
#4.sma200 is not big uptrend before for more than 5 days (degree more than 7%)
#5. if high-low >=8% then skip

#6. previous 6 trading days no two days has 上丁线 (open=close=low, high>open more then 2.5%)
#7. if sma200 is downtrend, can't be bold (close=high, open=low)
#8 average trade value for last 200 days>60,000

def findBreakSma200(f, close, asxcode, asxindex, dfresult):
    sma_200 = close.rolling(window=200).mean()
    sma_50 = close.rolling(window=50).mean()

    
    diff_200 = sma_200-sma_50
    sma200AboveSma50 = diff_200.loc[lambda x: x>0]
    
  
    foundRecent = False
    resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
                  ,'sma50','sma200','Diff%tosma200',
                  'Sector','SuggestBuyPrice','Comment']
    for above in sma200AboveSma50.iteritems():
        aboveAverage = False
        resultrows = []
        rowIndicators = []
        currentPrice = f.loc[above[0]]
        previousPrice = f.iloc[f.index.get_loc(above[0])-1]
        previousPrice2 = f.iloc[f.index.get_loc(above[0])-2]

        if currentPrice is None:
            continue
        
        #9 breakday close>open
        if (currentPrice['Close'] <= currentPrice['Open']):
            continue

        #previous two days close>=open
        if (previousPrice['Close'] < previousPrice['Open']
            or previousPrice2['Close'] < previousPrice2['Open']):
            continue

        #2. high must above sma200, 
        if currentPrice['High'] < sma_200.loc[above[0]]:
            continue

        #8 average trade value>60,000
        if not aboveAverageTotalValue(f,above[0]):
            continue

        #5. if high-low >=8% then skip
        if not compareHighLow(f,above[0]):
            continue

        #3. sma200 within 6 month, current point to highest point is not too downtrend, slope less than 5% degree), 
        #4 .before high is below sma200,
        if not comparePreviousSma200(f,asxcode,above[0],sma_200):
            continue
        
        print(f"found recent breakpoint_date {above[0]}")
        floc = f.loc[above[0]]
        sma50current = sma_50.loc[above[0]]
        sma200current = sma_200.loc[above[0]]
        sma200Diff = round(currentPrice['High']-sma_200.loc[above[0]]);

        suggestBuyprice = currentPrice['Close'] + (currentPrice['High']-sma200current)*0.38
        resultrows.extend([asxcode, above[0].date(), floc['Close']*floc['Volume'], floc['Open'], floc['Close'],floc['High'],
                                floc['Low'], int(floc['Volume']), 
                            sma50current,sma200current,sma200Diff,
                            asxindex, suggestBuyprice,
                            'buy next day with any price'])
        a_series = pd.Series(resultrows, index=dfresult.columns)

        dfresult = pd.concat([a_series,dfresult], ignore_index=True)

    return dfresult

#SMA50 above sma200
#sma50 below or close sma200 for more than 40days (diff less than 3%)
#has previous breakpoint_date(only one), above sma200, then fall back below sma200 within 2 month
#excluding shares thinly traded, one month has more than 5 days, trading value<70,000
#shares outstanding <3Billion

#一周内有放量， 价升，量升（以前的3倍）

#or sma50 below sma200 but very close less than 5% for more than 3 month, it's optional has previous breakpoint_date

def findSma50BreakSma200(f, close, asxcode, asxindex, dfresult):
    sma_200 = close.rolling(window=200).mean()
    sma_50 = close.rolling(window=50).mean()

    
    diff_50 = sma_50-sma_200
    # Define the lambda function
    compare_percentage = lambda current, previous: ((current - previous) / previous) * 100 if previous != 0 else None
    #sma50AboveSma200 = diff_50.loc[lambda x,y: abs(x-y)/x>3]
    compare50Sma200 = diff_50.rolling(window=2).apply(lambda x: compare_percentage(x[1], x[0]))
    sma50AboveSma200 = compare50Sma200.loc[lambda x: x>3]
  
    foundRecent = False
    resultColumn=['Asxcode','breakpoint_date','TotalValue','Open','Close','High','Low','Volume'
                  ,'sma50','sma200','Diff%tosma200',
                  'Sector','SuggestBuyPrice','Comment']
    previousIndex = -1
    for above in sma50AboveSma200.iteritems():
        aboveAverage = False
        resultrows = []
        rowIndicators = []
        currentPrice = f.loc[above[0]]
        currentIndex_50 = sma_50.index.get_loc(above[0])
        #only check the first break
        if (currentIndex_50 - previousIndex == 1):
            previousIndex = currentIndex_50
            continue
        previousPrice_40 = f.iloc[f.index.get_loc(above[0])-40:f.index.get_loc(above[0])]
        compareSma200 = sma_200.iloc[sma_200.index.get_loc(above[0])-40:sma_200.index.get_loc(above[0])]
        compareSma50 = sma_50.iloc[sma_50.index.get_loc(above[0])-40:sma_50.index.get_loc(above[0])]
        previousIndex = currentIndex_50

        #sma50 below or close sma200 for more than 40days (diff less than 3%)
        if not belowWithinDays(compareSma200,compareSma50):
            continue
        
        #2 breakday close>open
        if (currentPrice['Close'] <= currentPrice['Open']):
            continue

        #3 previous 40 only have one break
        if not findOneBreakPrevious(compareSma200,previousPrice_40):
            continue

        print(f"found recent breakpoint_date {above[0]}")
        floc = f.loc[above[0]]
        sma50current = sma_50.loc[above[0]]
        sma200current = sma_200.loc[above[0]]
        sma200Diff = round(currentPrice['High']-sma_200.loc[above[0]]);

        suggestBuyprice = currentPrice['Close'] + (currentPrice['High']-sma200current)*0.38
        resultrows.extend([asxcode, above[0].date(), floc['Close']*floc['Volume'], floc['Open'], floc['Close'],floc['High'],
                                floc['Low'], int(floc['Volume']), 
                            sma50current,sma200current,sma200Diff,
                            asxindex, suggestBuyprice,
                            'buy next day with any price'])
        a_series = pd.Series(resultrows, index=dfresult.columns)

        dfresult = pd.concat([a_series,dfresult], ignore_index=True)

    return dfresult

#sma50 below sma200(or diff <3%) at least 40 days
def belowWithinDays(sma200,sma50):
    isBelow = True
    for index,row in sma50.iteritems():
        if sma200.loc[index]> sma50.loc[index]:
            continue

        diffPercent = abs(sma200.loc[index]- sma50.loc[index])/sma200.loc[index]*100
        if (diffPercent<3):
            continue

        isBelow = False
        break

    return isBelow

def findOneBreakPrevious(sma200,previousPrices):
    diff_high = (previousPrices['High']-sma200)/sma200*100
    diff_low = (previousPrices['Low']-sma200)/sma200*100
    #break >5%
    above = diff_high.loc[lambda x:x>5]
    below = diff_high.loc[lambda x:x<0]
    breakcount = 0
    #only record the highest one, for the continous one, only pick the last one
    highest = pd.Series([])
    i=0
    timestamps = []
    values = []
    for index,row in above.iteritems():
        currentIndex = previousPrices.index.get_loc(index)
        if i == 0:
           previousIndex = currentIndex
           previousAboveIndex = index
           i+=1
           continue 

        #make sure last one will write to highest as well   
        if (currentIndex-previousIndex==1 and i != len(above)-1):
            previousIndex = currentIndex    
            previousAboveIndex = index
            i+=1
            continue

        timestamps.concat(previousAboveIndex)
        values.concat(above[previousAboveIndex])
        previousIndex = currentIndex  
        previousAboveIndex =index
        i+=1

    highest = pd.Series(values,index=pd.to_datetime(timestamps))
    
     #only record the lowest one, for the continous one, only pick the last one
    lowest = pd.Series([])
    timestamps = []
    values = []
    i = 0
    for index,row in below.iteritems():
        currentIndex = previousPrices.index.get_loc(index)
        if i == 0:
           previousIndex = currentIndex
           previousBelowIndex = index
           i+=1
           continue 


        if (currentIndex-previousIndex==1 and i != len(below)-1):
            previousIndex = currentIndex    
            previousBelowIndex=index
            i+=1
            continue

        timestamps.concat(previousBelowIndex)
        values.concat(below[previousBelowIndex])
        previousIndex = currentIndex  
        previousBelowIndex = index
        i+=1
    
    if (len(values)>0):
        lowest = pd.Series(values,index=pd.to_datetime(timestamps))

    if len(lowest)>0:
        for index, row in highest.iteritems():
            belowIndexes = lowest.index[lowest.index>index]
            
            i = 0
            for belowI in belowIndexes:
                if i == 0:
                    breakcount+=1
                    previousBelowIndex = previousPrices.index.get_loc(belowI)
                    i+=1
                    continue

                i+=1
                if (previousPrices.index.get_loc(belowI) - previousBelowIndex>5):
                    breakcount+=1
                    
    #set findBreak
    findBreak = False
    if (breakcount==1):
       findBreak = True
    return findBreak
        


# must sma_5>ema13
# High+low/2-ema13<0.1, and low<ema13, previous 5 days,3 days are up(close>=open), and return>=20%
# Sell price High+low/2, round down

# 跳空 open-previous high>0% and <2.1%, close<previous close, close<open, high>=open, volume -previous volume>=200%(that day or prevous day), previous 5 days,2 days are up,and return>=10%
# ,sell price use (high-low)*0.25+low, must sell on next day.


def findSellPoint(f, close, startDate, compareDate, asxcode, asxindex, dfresult, boughtPrice):
    sma_5 = close.rolling(window=5).mean()
    sma_25 = close.rolling(window=25).mean()
    ema_13 = close.ewm(span=13, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()

    sma_5loc = sma_5.loc[startDate:compareDate]
    ema_13loc = ema_13.loc[startDate:compareDate]

    #if can't find date in that day return 
    if (not compareDate in f.index):
        return dfresult

    chkLoc = f.loc[compareDate]
    chkLoc_5 = sma_5loc.tail(1)
    prevLoc_5 = sma_5loc.iloc[-2:-1]
    prevLoc1_5 = sma_5loc.iloc[-3:-2]

    chkLoc_13 = ema_13loc.tail(1)
    prevLoc_13 = ema_13loc.iloc[-2:-1]
    prevLoc1_13 = ema_13loc.iloc[-3:-2]

    resultColumn = ['Asxcode', 'SellPoint', 'TotalValue', 'Open', 'Close', 'High', 'Low', 'Volume',
                    'EMA13', 'Diff%toEMA13', 'Sector', 'BoughtPrice', 'SuggestSellPrice', 'Return%', 'Comment']
    resultrows = []

    # must sma_5>ema13 within three days(any one of)
    above13 = False

    if((len(chkLoc_5)>0 and len(chkLoc_13)>0 and chkLoc_5[0] > chkLoc_13[0])
        or (len(prevLoc_5) > 0 and prevLoc_5[0] > prevLoc_13[0])
            or (len(prevLoc1_5) > 0 and prevLoc1_5[0] > prevLoc1_13[0])):
        above13 = True

  # check sma50 below sma500
    if (sma50BelowSma200(f['High'],compareDate)):
        ema13Diff = round((chkLoc['Close']-chkLoc_13[0])/chkLoc_13[0]*100, 3)
        sellprice = chkLoc['High']-(chkLoc['High']-chkLoc['Low'])*0.38
        percentReturn = round((sellprice-boughtPrice)/boughtPrice*100, 2)
        resultrows.extend([asxcode, compareDate.date(), chkLoc['Close']*chkLoc['Volume'], chkLoc['Open'], chkLoc['Close'], chkLoc['High'], chkLoc['Low'], int(
            chkLoc['Volume']), chkLoc_13[0], ema13Diff, asxindex, boughtPrice, sellprice, percentReturn, 'sma50 below sma200，must sell at high-(high-low)*0.38 price ' + str(sellprice)
            ])
        a_series = pd.Series(resultrows, index=dfresult.columns)
        #dfresult = dfresult.concat(a_series, ignore_index=True)
        dfresult = pd.concat([a_series,dfresult],ignore_index=True)

    if (not above13):
        return dfresult

    highestDiffSMA5toEMA13 = (chkLoc_5[0]-chkLoc_13[0])/chkLoc_13[0]
    if (len(prevLoc_5) > 0 and len(prevLoc_13 > 0)
            and (prevLoc_5[0]-prevLoc_13[0])/prevLoc_13[0] > highestDiffSMA5toEMA13):
        highestDiffSMA5toEMA13 = (prevLoc_5[0]-prevLoc_13[0])/prevLoc_13[0]

    if (len(prevLoc1_5) > 0 and prevLoc1_5[0] > prevLoc1_13[0]
            and (prevLoc1_5[0]-prevLoc1_13[0])/prevLoc1_13[0] > highestDiffSMA5toEMA13):
        highestDiffSMA5toEMA13 = (prevLoc1_5[0]-prevLoc1_13[0])/prevLoc1_13[0]

    # check 跳空,sma5-ema13/ema13>0.03(for Psc)
    sellprice = isBigDownGapDay(f, compareDate)
    percentReturn = round((sellprice - boughtPrice)/boughtPrice*100, 2)
    if (sellprice > 0 and percentReturn >= 9
            and highestDiffSMA5toEMA13 >= 0.03):
        ema13Diff = round((chkLoc['Close']-chkLoc_13[0])/chkLoc_13[0]*100, 3)
        percentReturn = round((sellprice-boughtPrice)/boughtPrice*100, 2)
        resultrows.extend([asxcode, compareDate.date(), chkLoc['Close']*chkLoc['Volume'], chkLoc['Open'], chkLoc['Close'], chkLoc['High'], chkLoc['Low'], int(
            chkLoc['Volume']), chkLoc_13[0], ema13Diff, asxindex, boughtPrice, sellprice, percentReturn, 'isBigDownGapDay，跳空，must sell (close-low)*0.25+low=' + str(sellprice)
            ])
        a_series = pd.Series(resultrows, index=dfresult.columns)
        dfresult = pd.concat([a_series,dfresult], ignore_index=True)

 

    # High+low/2-ema13<0.02, and low<ema13, previous 5 days,3 days are up(close>=open), and return>=20%,high-low/low>4%
    # make sure recent 3 days, sma5-ema13/ema13>0.03(for PLS)
    # Sell price High+low/2, round down

    aprice = (chkLoc['High']+chkLoc['Low'])/2
    diffema13 = (aprice - chkLoc_13[0])/chkLoc_13[0]
    diffHighLow = (chkLoc['High']-chkLoc['Low'])/chkLoc['Low']
    aprice = round_decimals_down(aprice, 3)
    startLoc = f.loc[startDate]
    percentReturn = round((aprice - boughtPrice)/boughtPrice*100, 2)

    if (diffema13 < 0.02 and chkLoc['Low'] < chkLoc_13[0]
        and diffHighLow > 0.04
        and highestDiffSMA5toEMA13 >= 0.03
        and getDaysUpWithin5days(f, compareDate) >= 3
            and percentReturn >= 20):
        sellprice = aprice
        resultrows.extend([asxcode, compareDate.date(), chkLoc['Close']*chkLoc['Volume'], chkLoc['Open'], chkLoc['Close'], chkLoc['High'], chkLoc['Low'], int(chkLoc['Volume']),
                          chkLoc_13[0], diffema13*100, asxindex, boughtPrice, sellprice, percentReturn, "on %s High+low/2 less than ema13,previous 5 days,3 days are up,suggest to sell" %(compareDate.strftime("%d/%m/%Y"))])
        a_series = pd.Series(resultrows, index=dfresult.columns)
        dfresult = pd.concat([a_series,dfresult], ignore_index=True)

    return dfresult

def CalBuyPrice(f,compareDate,useMinPrice=True):
    startDate = compareDate + datetime.timedelta(days=-5)
    threeloc = f.loc[startDate:compareDate]

    chkLoc = threeloc.tail(1)
    prevLoc = threeloc.iloc[-2:-1]

    #get lowest between today's low and previous day close
    buyPrice = f.loc[compareDate]['Low']
    prevClose = getValue(prevLoc['Close'])
    #default use minvalue between low and previous close
    if (useMinPrice):
        if (prevClose < buyPrice):
            buyPrice = prevClose
    else:
        if (prevClose > buyPrice):
            buyPrice = prevClose

    return round(buyPrice,3)


