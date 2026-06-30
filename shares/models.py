from email.policy import default
from statistics import mode
from typing import Sequence
from django.db import models
from django.db.models.base import Model
from numpy import mod
from datetime import datetime,date

# Create your models here.
ISO_date = "2021-12-18"
default_date= datetime.fromisoformat(ISO_date)

class AccountSettings(models.Model):
    name = models.CharField(max_length=20, null=True)
    registrynumber = models.CharField(max_length=20, null=True)

    def __str__(self):
        return '%s [%s]' % (self.name, self.registrynumber)


class CheckList(models.Model):
    CATEGORY = (
        ('Buy', 'Buy'),
        ('Sell', 'Sell')
    )
    seqnum = models.IntegerField(null=True)
    condition = models.CharField(max_length=200, null=True)
    check_category = models.CharField(
        max_length=10, null=True, choices=CATEGORY)

    def __str__(self):
        return "%s [%s]-[%s]" % (self.seqnum, self.check_category, self.condition)


class ResourceList(models.Model):
    RESOURCE = (
        ('Bauxite', 'Bauxite'),
        ('Cobalt', 'Cobalt'),
        ('Copper', 'Copper'),
        ('Gas', 'Gas'),
        ('Gold', 'Gold'),
        ('Iron', 'Iron'),
        ('Lithium', 'Lithium'),
        ('Milk', 'Milk'),
        ('Nickel', 'Nickel'),
        ('Oil', 'Oil'),
    )
    resource_type = models.CharField(
        max_length=100, null=True, choices=RESOURCE)
    resource_fullname = models.CharField(max_length=30, null=True)
    resource_ticker = models.JSONField(default=list, 
                                       null=True,   # Matches NOT NULL
                                       blank=True    # Allows it to be empty in forms)
    )
    priority = models.IntegerField(null=True)
    usage = models.CharField(max_length=50, null=True)
    average_price = models.FloatField(null=True)
    price_unit = models.CharField(max_length=20, null=True)
    chinese_name = models.CharField(max_length=50, null=True)
    
    def __str__(self):
        return f"{self.resource_type}"
class LocationList(models.Model):
    LOCATIONS = (
        ('NSW', 'NSW'),
        ('NT', 'NT'),
        ('QLD', 'QLD'),
        ('SA', 'SA'),
        ('TAS', 'TAS'),
        ('VIC', 'VIC'),
        ('WA', 'WA'),
        ('Africa', 'Africa'),
        ('Canada', 'Canada'),
        ('New Zealand', 'New Zealand'),
        ('USA', 'USA')
    )
    locations = models.CharField(max_length=100, null=True, choices=LOCATIONS)

    def __str__(self):
        return self.locations


class ASXSector(models.Model):
    sector_code = models.CharField(max_length=3, null=True)
    sector_name = models.CharField(max_length=30, null=True)

    def __str__(self):
        return "%s %s -[%s]" % (self.id, self.sector_code, self.sector_name)


class GICSSector(models.Model):
    asxsector = models.ForeignKey(
        ASXSector, null=True, on_delete=models.SET_NULL)
    GICS_code = models.CharField(max_length=50, null=True)
    comment = models.CharField(max_length=100, null=True)

    def __str__(self):
        return "%s-[%s]" % (self.GICS_code, self.asxsector.sector_code)
class ASXCompany(models.Model):
    code = models.CharField(max_length=6, null=True)
    market = models.CharField(max_length=6, default='AX')
    company_name = models.CharField(max_length=100, null=True)
    listing_date = models.DateField(null=True)
    gicssector = models.ForeignKey(
        GICSSector, null=True, on_delete=models.SET_NULL)
    market_cap = models.BigIntegerField(null=True, blank=True)
    upload_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    inactive_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return "%s(%s)-[%s-%s]" % (self.code, self.company_name, self.gicssector.asxsector.sector_code, self.gicssector.asxsector.sector_name)

class ASXCompany_resources(models.Model):
    ASXCompany=models.ForeignKey(ASXCompany, null=True, on_delete=models.SET_NULL)
    resource_type = models.ForeignKey(ResourceList, null=True, on_delete=models.SET_NULL)
    project_name = models.CharField(max_length=100, null=True)
    classification = models.CharField(max_length=50, null=True)
    sequence = models.IntegerField(null=True)
    location = models.CharField(max_length=100, null=True)
    reserve = models.CharField(max_length=50, null=True)
    reserve_unit = models.CharField(max_length=20, null=True)
    grade = models.CharField(max_length=50, null=True)
    grade_unit = models.CharField(max_length=20, null=True)
    country = models.CharField(max_length=50, null=True)
    state = models.CharField(max_length=50, null=True)
    estimated_opex = models.FloatField(null=True)
    cost_unit = models.CharField(max_length=20, null=True)
    def __str__(self):
        return f"{self.ASXCompany.code}, {self.resource_type}, {self.project_name}, {self.classification}, {self.location}, {self.reserve}, {self.reserve_unit}, {self.grade}, {self.grade_unit}, {self.country}, {self.state}"

class ASXCompany_financials(models.Model):
    ASXCompany=models.ForeignKey(ASXCompany, null=True, on_delete=models.SET_NULL)
    reporting_year = models.IntegerField(null=True)
    reporting_half = models.IntegerField(null=True)
    reporting_currency = models.CharField(max_length=20, null=True)
    revenue = models.FloatField(null=True)
    ebitda = models.FloatField(null=True)
    ebit = models.FloatField(null=True)
    cash = models.FloatField(null=True)
    current_debt = models.FloatField(null=True)
    debt_due_within_12Mth = models.FloatField(null=True)
    non_current_debt = models.FloatField(null=True)
    net_cash_position = models.FloatField(null=True)
    net_debt_to_ebitda = models.FloatField(null=True)
    interest_coverage_ratio = models.FloatField(null=True)
class ConsolidationSplitShares(models.Model):
    SplitFlag = {
        ('Split', 'Split'),
        ('Consolidate', 'Consolidate')
    }
    transactionType = models.CharField(max_length=20, choices=SplitFlag)
    transaction_date = models.DateField()
    transaction_ratio = models.FloatField()
    transaction_comment = models.CharField(max_length=50, null=True)
    ASXCompany = models.ForeignKey(
        ASXCompany, null=True, on_delete=models.SET_NULL)

    def __str__(self):
        return "%s-%s on %s %s" % (self.ASXCompany.code, self.transactionType, self.transaction_date, self.transaction_comment)

class ShareDetail(models.Model):
    asxcompany = models.ForeignKey(
        ASXCompany, null=True, on_delete=models.SET_NULL)
    sharecode = models.CharField(max_length=6,null=True)
    date_researched = models.DateField(null=True)
    lowest_price_within12Mth = models.FloatField(null=True)
    lowest_price_date = models.DateField(null=True)
    share_issued = models.BigIntegerField(null=True)
    highest_price_within12Mth = models.FloatField(null=True)
    highest_price_date = models.DateField(null=True)
    price_on_date_researched = models.FloatField(null=True)
    lowest_buying_price = models.FloatField(null=True)
    highest_buying_price = models.FloatField(null=True)
    lowest_selling_price = models.FloatField(null=True)
    highest_selling_price = models.FloatField(null=True)
    cash_onhand = models.BigIntegerField(null=True)
    cash_debt_ratio = models.FloatField(null=True)
    locations = models.ManyToManyField(LocationList)
    reserve = models.TextField(max_length=1000, null=True, blank=True)
    revenue = models.FloatField(null=True, blank=True)
    cost = models.TextField(max_length=200, null=True)
    revenue = models.TextField(max_length=200, null=True)
    profit = models.TextField(max_length=200, null=True)
    profit_margin = models.FloatField(null=True, blank=True)
    projects = models.TextField(max_length=1000, null=True, blank=True)
    important_date = models.DateField(null=True, blank=True)
    comment = models.TextField(max_length=2000, null=True, blank=True)
    transport_condition = models.TextField(
        max_length=1000, null=True, blank=True)
    loan = models.CharField(max_length=200, null=True)
    checklists = models.ManyToManyField(CheckList)

    def __str__(self):
        return "%s .%s-%s-%s [%s]" % (self.asxcompany.code, self.asxcompany.market,self.material_ticker.gicssector.GICS_code, self.date_researched)

class TradingHistory(models.Model):
    account = models.ForeignKey(
        AccountSettings, null=True, on_delete=models.SET_NULL)
    code = models.CharField(max_length=6, null=True)
    market = models.CharField(max_length=6, null=True)
    date_bought = models.DateField(null=True)
    price_bought = models.FloatField(null=True)
    target_price = models.FloatField(null=True)
    units_bought = models.BigIntegerField(null=True)
    is_rights_offer=models.BooleanField(default=False)
    brokerage_bought = models.FloatField(null=True)
    total_cost = models.FloatField(
        null=True, help_text='including brokerage cost')
    last_price = models.FloatField(null=True, blank=True)
    comment = models.CharField(max_length=30,blank=True)
    market_value = models.FloatField(null=True, blank=True)
    available_unit = models.FloatField(null=True, blank=True)
    suggest_sell_date=models.DateField(null=True,blank=True)
    suggest_sell_price = models.FloatField(default=0, blank=True, null=True)
    suggest_sell_comment = models.CharField(
        max_length=100, null=True, blank=True)
    #notify 3 times in different date
    suggest_sell_notified_at1 = models.DateTimeField(null=True,blank=True)
    suggest_sell_notified_at2 = models.DateTimeField(null=True,blank=True)
    suggest_sell_notified_at3 = models.DateTimeField(null=True,blank=True)
    date1_sold = models.DateField(null=True, blank=True)
    price1_sold = models.FloatField(null=True, blank=True)
    units1_sold = models.BigIntegerField(null=True, blank=True)
    brokerage1_sold = models.FloatField(null=True, blank=True, default=0)
    profit1_sold = models.FloatField(null=True, blank=True)
    days1_held = models.IntegerField(null=True, blank=True)
    date2_sold = models.DateField(null=True, blank=True)
    price2_sold = models.FloatField(null=True, blank=True)
    units2_sold = models.BigIntegerField(null=True, blank=True)
    brokerage2_sold = models.FloatField(null=True, blank=True, default=0)
    profit2_sold = models.FloatField(null=True, blank=True)
    days2_held = models.IntegerField(null=True, blank=True)
    date3_sold = models.DateField(null=True, blank=True)
    price3_sold = models.FloatField(null=True, blank=True)
    units3_sold = models.BigIntegerField(null=True, blank=True)
    brokerage3_sold = models.FloatField(null=True, blank=True, default=0)
    profit3_sold = models.FloatField(null=True, blank=True)
    days3_held = models.IntegerField(null=True, blank=True)
    profit_loss = models.FloatField(null=True, blank=True)
    profit_loss_percent = models.FloatField(null=True, blank=True)
    net_profit_total = models.FloatField(null=True, blank=True)

    def __str__(self):
        return "[%s] %s .%s [%s]" % (self.account.name, self.code, self.market, self.date_bought)

    def save(self, *args, **kwargs):
        self.code = self.code.upper()
        self.market = self.market.upper()
        return super(TradingHistory, self).save(*args, **kwargs)

class FindBuySharesLog(models.Model):
    code = models.CharField(max_length=6, null=True)
    market = models.CharField(max_length=6, null=True)
    date_researched = models.DateTimeField(null=True)
    breakpoint_date = models.DateField(null=True)
    total_value = models.FloatField(null=True)
    open = models.FloatField(null=True)
    close = models.FloatField(null=True)
    high = models.FloatField(null=True)
    low = models.FloatField(null=True)
    volume = models.BigIntegerField(null=True)
    ema13 = models.FloatField(null=True)
    ema26 = models.FloatField(null=True)
    ema5=models.FloatField(null=True)
    sma5 = models.FloatField(null=True)
    sma15=models.FloatField(null=True)
    sma50=models.FloatField(null=True)
    sma200=models.FloatField(null=True)
    diff_to_sma200=models.FloatField(null=True)
    close_diffto_ema13 = models.FloatField(null=True)
    diff_ema5_sma15=models.FloatField(null=True)
    asxsector = models.ForeignKey(
        ASXSector, null=True, on_delete=models.SET_NULL)
    suggest_buy_price = models.FloatField(null=True)
    reach_suggest_buy_price_date=models.DateField(null=True,blank=True)
    reach_suggest_buy_price_no_days=models.IntegerField(null=True,blank=True)
    reach_suggest_buy_price=models.FloatField(null=True,blank=True)
    reach15percent_date = models.DateField(null=True,blank=True)
    reach15percent_no_days = models.IntegerField(null=True,blank=True)
    reach15percent_day_price = models.FloatField(null=True,blank=True)
    reach18percent_date = models.DateField(null=True,blank=True)
    reach18percent_no_days = models.IntegerField(null=True,blank=True)
    reach18percent_day_price = models.FloatField(null=True,blank=True)
    reach20percent_date = models.DateField(null=True,blank=True)
    reach20percent_no_days = models.IntegerField(null=True,blank=True)
    reach20percent_day_price = models.FloatField(null=True,blank=True)
    reach39percent_date = models.DateField(null=True,blank=True)
    reach39percent_no_days = models.IntegerField(null=True,blank=True)
    reach39percent_day_price = models.FloatField(null=True,blank=True)
    highestprice_date = models.DateField(null=True,blank=True)
    reachHighest_no_days = models.IntegerField(null=True,blank=True)
    highestprice_day_price = models.FloatField(null=True,blank=True)
    highest_return_percent = models.FloatField(null=True,blank=True)
    reachLowest_no_days = models.IntegerField(null=True,blank=True)
    lowestprice_date = models.DateField(null=True,blank=True)
    lowestprice_day_price = models.FloatField(null=True,blank=True)
    lowest_return_percent = models.FloatField(null=True,blank=True)
    comment = models.CharField(max_length=200, null=True,blank=True)
    sharedetail=models.ForeignKey(ShareDetail,null=True,on_delete=models.SET_NULL,blank=True)
    decide_to_buy=models.BooleanField(default=False)
    holding=models.ForeignKey(TradingHistory,null=True,on_delete=models.SET_NULL,blank=True)


    def __str__(self):
        return "%s .%s [%s]-found on [%s] sector [%s] highest return percent [%s] within [%s] days,lowest return percent [%s] within [%s] days" % (self.code, self.market, self.breakpoint_date, self.date_researched, self.asxsector.sector_code, str(self.highest_return_percent), self.reachHighest_no_days, str(self.lowest_return_percent), self.reachLowest_no_days)

class FindBuySharesIndicatorLog(models.Model):
    logid = models.ForeignKey(
        FindBuySharesLog, null=True, on_delete=models.SET_NULL)
    code = models.CharField(max_length=6, null=True)
    market = models.CharField(max_length=6, null=True)
    breakpoint_date = models.DateField(null=True)
    indicator_name= models.CharField(max_length=200, null=True,blank=True)
    condition=models.CharField(max_length=600, null=True,blank=True)
    comment=models.CharField(max_length=1000, null=True,blank=True)

class FindSellSharesLog(models.Model):
    code = models.CharField(max_length=6, null=True)
    market = models.CharField(max_length=6, null=True)
    date_researched = models.DateTimeField(null=True)
    sell_point = models.DateField(null=True)
    total_value = models.FloatField(null=True)
    open = models.FloatField(null=True)
    close = models.FloatField(null=True)
    high = models.FloatField(null=True)
    low = models.FloatField(null=True)
    volume = models.BigIntegerField(null=True)
    ema13 = models.FloatField(null=True)
    ema26 = models.FloatField(null=True)
    ema5 = models.FloatField(null=True)
    sma15 = models.FloatField(null=True)
    sma50=models.FloatField(null=True)
    sma200=models.FloatField(null=True)
    close_diffto_ema13 = models.FloatField(null=True)
    diff_sma50_200=models.FloatField(null=True)
    diff_ema5_sma15=models.FloatField(null=True)
    asxsector = models.ForeignKey(
        ASXSector, null=True, on_delete=models.SET_NULL)
    bought_price = models.FloatField(null=True)
    suggest_sell_price = models.FloatField(null=True)
    return_percent = models.FloatField(null=True)
    comment = models.CharField(max_length=200, null=True)

    def __str__(self):
        return "%s .%s [%s]-found on [%s] sector [%s]" % (self.code, self.market, self.sell_point, self.date_researched, self.asxsector.sector_code)
class CashFlow(models.Model):
    FLOW = (
        ('In', 'In'),
        ('Out', 'Out')
    )
    account = models.ForeignKey(
        AccountSettings, null=True, on_delete=models.SET_NULL)
    date_transaction = models.DateField(null=True)
    cash_flow = models.CharField(max_length=20, null=True, choices=FLOW)
    amount = models.FloatField(null=True)
    purpose = models.CharField(max_length=200, null=True)

    def __str__(self):
        return "%s [%s]-[%s]" % (self.cash_flow, self.date_transaction, self.amount)


class TaxYear(models.Model):
    start_date = models.DateField(null=True)
    end_date = models.DateField(null=True)


class TaxReturnHeader(models.Model):
    account = models.ForeignKey(
        AccountSettings, null=True, on_delete=models.SET_NULL)
    financial_start_date = models.DateField(null=True)
    financial_end_date = models.DateField(null=True)
    total_discounted_gain = models.FloatField(null=True, default=0.00)
    total_indexed_other_gain = models.FloatField(null=True, default=0.00)
    total_actual_all_gain = models.FloatField(null=True, default=0.00)
    total_loss = models.FloatField(null=True, default=0.00)
    total_net_after_discounted = models.FloatField(null=True, default=0.00)
    total_net_before_discounted = models.FloatField(null=True, default=0.00)

    def __str__(self):
        return "[%s]-[%s]" % (self.financial_start_date, self.financial_end_date)


class TaxReturnDetail(models.Model):
    account = models.ForeignKey(
        AccountSettings, null=True, on_delete=models.SET_NULL)
    taxreturnheader = models.ForeignKey(
        TaxReturnHeader, null=True, on_delete=models.SET_NULL)
    financial_start_date = models.DateField(null=True)
    financial_end_date = models.DateField(null=True)
    description = models.CharField(null=True, max_length=50)
    date_acquired = models.DateField(null=True)
    date_disposed = models.DateField(null=True)
    asx_code = models.CharField(null=True, max_length=3)
    discounted_gain = models.FloatField(null=True)
    indexed_other_gain = models.FloatField(null=True)
    actual_all_gain = models.FloatField(null=True)
    loss = models.FloatField(null=True)
    net_after_discounted = models.FloatField(null=True)
    net_before_discounted = models.FloatField(null=True)

    def __str__(self):
        return "[%s]-[%s] -%s" % (self.financial_start_date, self.financial_end_date, self.description)
