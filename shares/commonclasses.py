from datetime import date
import datetime
class FinancialYear():
    def __init__(self, date1=date.today()):
        if (date1.month<7):
            self.previous_startdate=datetime.date(date1.year-2,7,1)
            self.previous_enddate=datetime.date(date1.year-1,6,30)
            self.current_startdate=datetime.date(date1.year-1,7,1)
            self.current_enddate=datetime.date(date1.year,6,30)
        else:
            self.previous_startdate=datetime.date(date1.year-1,7,1)
            self.previous_enddate=datetime.date(date1.year,6,30)
            self.current_startdate=datetime.date(date1.year,7,1)
            self.current_enddate=datetime.date(date1.year+1,6,30)

class Indicator():
    def __init__(self,breakpoint_date,indicatorName,condition,comment):
        self.breakpoint_date=breakpoint_date
        self.indicatorName = indicatorName
        self.condition = condition
        self.comment = comment
    
    def print(self):
        print(f"\n{self.comment}")
        
class TrendAngle():
    def __init__(self,x1,x2,y1,y2,months,angle:float):
        self.tradingDate = x2.strftime('%Y-%m-%d')
        self.months = months
        self.angle = angle
        self.x1=x1.strftime('%Y-%m-%d')
        self.x2=x2.strftime('%Y-%m-%d')
        self.y1=y1
        self.y2=y2



