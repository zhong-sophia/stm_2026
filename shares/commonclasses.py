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
    def __init__(self,breakpoint,indicatorName,condition,comment):
        self.breakpoint=breakpoint
        self.indicatorName = indicatorName
        self.condition = condition
        self.comment = comment
    
    def print(self):
        print(f"\n{self.comment}")
        


