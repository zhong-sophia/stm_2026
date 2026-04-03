from msilib.schema import ListView
from time import strptime
from django.shortcuts import render, redirect
from numpy import isnan
from pandas.core.frame import DataFrame
from shares import sharetrend
from shares.models import *
from django.db.models import Count, Sum
import yfinance as yf
from datetime import date
import datetime
import logging
from .forms import Test_CHOICES, TradeForm, CashForm, ToolForm
from shares.sharetrend import *
from shares.commonclasses import FinancialYear
from rest_framework import generics
from .serializers import BuyShareLogSerializer
from django.http import HttpResponse, response
from .notifySellIndicator import test_email_sell


logger = logging.getLogger(__name__)


# Create your views here.
def home(request, accountid):
    # make sure price are refreshed automatically
    context = refreshHoldings(request, accountid)
    return render(request, 'shares/dashboard.html', context)


def refreshTrades(request, accountid):
    trades = TradingHistory.objects.filter()



    # for trade in trades:
    #     ticker = build_ticker(trade.code, trade.market)
    #     tickers.append(ticker)
    #     ticker_map.setdefault(ticker, []).append(trade)
    #     calculateTrade(trade)
    #     trade.save()
    calculateTrade(trades)

    context = refreshContext(accountid)
    return context


def refreshHoldings(request, accountid):
    holdings = TradingHistory.objects.filter(available_unit__gt=0,account_id=accountid)
    # after upgrade, calculateTrade cause date issue
    # for trade in holdings:
    #      calculateTrade(trade)
    #      trade.save()
    calculateTrade(holdings)

    context = refreshContext(accountid)
    return context


def refreshContext(accountid):
    account = AccountSettings.objects.get(id=accountid)
    trades = account.tradinghistory_set.all()
    cashflows = account.cashflow_set.all()
    holdings = trades.filter(available_unit__gt=0)
    financialyear = FinancialYear()

    solds = trades.filter(available_unit__lte=0)
    solds_previous = solds.filter(
        date1_sold__gte=financialyear.previous_startdate, date1_sold__lte=financialyear.previous_enddate)
    solds_current = solds.filter(
        date1_sold__gte=financialyear.current_startdate, date1_sold__lte=financialyear.current_enddate)
    shares_bought = trades.count()
    shares_holding = holdings.count()
    money_invested = round(undefinedNumeric(holdings.aggregate(
        Sum('total_cost'))['total_cost__sum']), 3)
    holdings_market_value = undefinedNumeric(holdings.aggregate(Sum('market_value'))[
        'market_value__sum'])
    solds_previous_net_profit_total = round(undefinedNumeric(
        solds_previous.aggregate(Sum('net_profit_total'))['net_profit_total__sum']), 3)
    solds_current_net_profit_total = round(undefinedNumeric(
        solds_current.aggregate(Sum('net_profit_total'))['net_profit_total__sum']), 3)
    holdings_net_profit_total = round(undefinedNumeric(
        holdings.aggregate(Sum('profit_loss'))['profit_loss__sum']), 3)
    holdings_total_cost = round(undefinedNumeric(
        holdings.aggregate(Sum('total_cost'))['total_cost__sum']), 3)
    cash_in_total = round(undefinedNumeric(cashflows.filter(
        cash_flow='In').aggregate(Sum('amount'))['amount__sum']), 3)
    cash_out_total = undefinedNumeric(cashflows.filter(
        cash_flow='Out').aggregate(Sum('amount'))['amount__sum'])
    cash_net_total = cash_out_total-cash_in_total

    #print(f"shares_bought is  {shares_bought}")
    #print(f"money_invested is  {money_invested}")
    #print(f"holdings_market_value is  {holdings_market_value}")

    context = {'trades': trades, 'cashflows': cashflows, 'account': account,
               'holdings': holdings, 'solds_previous': solds_previous, 'solds_current': solds_current,
               'financialyear': financialyear,
               'shares_bought': shares_bought, 'shares_holding': shares_holding,
               'money_invested': money_invested, 'holdings_market_value': holdings_market_value,
               'solds_previous_net_profit_total': solds_previous_net_profit_total,
               'solds_current_net_profit_total': solds_current_net_profit_total,
               'holdings_net_profit_total': holdings_net_profit_total,
               'holdings_total_cost': holdings_total_cost,
               'cash_in_total': cash_in_total,
               'cash_out_total': cash_out_total,
               'cash_net_total': cash_net_total}
    return context


def createTrade(request, accountid):
    account = AccountSettings.objects.get(id=accountid)
    form = TradeForm(initial={'market': 'AX', 'account': account,
                              'brokerage_bought': 19.95, 'brokerage1_sold': 19.95})
    if (request.method == 'POST'):
        form = TradeForm(request.POST)
        if (form.is_valid):
            trade = form.save()
            
            # calculateTrade(trade)
            # trade.save()
            trades = [trade]
            calculateTrade(trades)
            return redirect('/shares/home/'+accountid + '/')

    context = {'form': form, 'account': account,
               'title': 'Create new Trading history'}
    return render(request, 'shares/generic_form.html', context)


def test(request, accountid):
    account = AccountSettings.objects.get(id=accountid)
    context = {
        'account': account
    }
    return render(request, 'shares/test.html', context)





def updateTrade(request, pk, accountid):
    account = AccountSettings.objects.get(pk=accountid)
    trade = TradingHistory.objects.get(id=pk)
    form = TradeForm(instance=trade)
    if (request.method == 'POST'):
        form = TradeForm(request.POST, instance=trade)
        if form.is_valid:
            form.save()
            # calculateTrade(trade)
            # trade.save()
            trades = [trade]
            calculateTrade(trades)
            return redirect('/shares/home/'+accountid + '/')

    context = {'form': form, 'account': account}
    return render(request, 'shares/generic_form.html', context)


def deleteTrade(request, pk, accountid):
    account = AccountSettings.objects.get(pk=accountid)
    trade = TradingHistory.objects.get(id=pk)
    if (request.method == 'POST'):
        trade.delete()
        return redirect('/shares/home/'+accountid + '/')

    context = {'id': pk, 'item': trade,
               'account': account, 'actionname': 'delete_trade'}
    return render(request, 'shares/delete.html', context)


def createCash(request, accountid):
    account = AccountSettings.objects.get(id=accountid)
    form = CashForm(initial={'account': account})
    if (request.method == 'POST'):
        form = CashForm(request.POST)
        if (form.is_valid):
            form.save()
            return redirect('/shares/home/'+accountid + '/')

    context = {'form': form, 'account': account}
    return render(request, 'shares/generic_form.html', context)


def updateCash(request, pk, accountid):
    account = AccountSettings.objects.get(pk=accountid)
    cashflow = CashFlow.objects.get(id=pk)
    form = CashForm(instance=cashflow)
    if (request.method == 'POST'):
        form = CashForm(request.POST, instance=cashflow)
        if (form.is_valid):
            form.save()
            return redirect('/shares/home/' + accountid + '/')

    context = {'form': form, 'account': account}
    return render(request, 'shares/generic_form.html', context)


def deleteCash(request, pk, accountid):
    account = AccountSettings.objects.get(pk=accountid)
    cashflow = CashFlow.objects.get(id=pk)
    if (request.method == 'POST'):
        cashflow.delete()
        return redirect('/shares/home/'+accountid+'/')

    context = {'id': pk, 'item': cashflow,
               'account': account, 'actionname': 'delete_cash'}
    return render(request, 'shares/delete.html', context)

# test use below share
# dcg 25/11/2020
# bye 2/9/2020
# myer 24/3/2021


def tools(request, accountid):
    result = request.GET.get('result', '')
    account = AccountSettings.objects.get(pk=accountid)
    form = ToolForm()
    financialyear = FinancialYear()
    if (request.method == 'POST'):
        new_post = request.POST.copy()
        function_name = new_post.get('function_name', None)
        if (function_name is not None):
            func = getattr(sharetrend, function_name)
            result = func(new_post.get('parameter1', None), new_post.get('parameter2', None), new_post.get(
                'parameter3', None), new_post.get('parameter4', None), new_post.get('parameter5', None))
        else:
            result = 'no result'

        result_table = ''
        result_tag = 'Please check result table'
        if type(result) is not dict:
            new_post['result'] = str(result)
        else:
            if ('table' in result):
                result_table = result['table']
            if ('tag' in result):
                result_tag = result['tag']

        form = ToolForm(initial=new_post)
        context = {'form': form, 'account': account, 'financialyear': financialyear,
                   'result_table': result_table, 'result_tag': result_tag}
        return render(request, 'shares/tools.html', context)

    context = {'form': form, 'account': account,
               'financialyear': financialyear}
    return render(request, 'shares/tools.html', context)


def calculateAllTaxReturn(request, accountid):
    account = AccountSettings.objects.get(pk=accountid)
    trades = account.tradinghistory_set.all()
    mindate = trades.filter(date1_sold__isnull=False).earliest(
        'date1_sold').date1_sold
    maxdate1 = trades.filter(date1_sold__isnull=False).latest(
        'date1_sold').date1_sold
    maxdate2 = trades.filter(date2_sold__isnull=False)
    maxdate3 = trades.filter(date3_sold__isnull=False)
    startyear = mindate.year
    if (mindate.month < 7):
        startyear -= 1
    maxdate = maxdate1
    if maxdate2.count() > 0 and maxdate2.latest('date2_sold').date2_sold > maxdate:
        maxdate = maxdate2.date2_sold
    if maxdate3.count() > 0 and maxdate3.latest('date3_sold').date3_sold > maxdate:
        maxdate = maxdate3.date3_sold
    endyear = maxdate.year
    if maxdate.month >= 7:
        endyear += 1

    TaxYear.objects.all().delete()
    TaxReturnHeader.objects.all().delete()
    TaxReturnDetail.objects.all().delete()

    for x in range(startyear, endyear, 1):
        financialyear = FinancialYear(dt.strptime(str(x)+'-07-01', "%Y-%m-%d"))
        taxyear = TaxYear.objects.create()
        taxyear.start_date = financialyear.current_startdate
        taxyear.end_date = financialyear.current_enddate
        #print(f"x value is {x}")
        taxyear.save()
        calTaxReturnFortheyear(
            request, accountid, taxyear.start_date, taxyear.end_date)

    taxyears = TaxYear.objects.all()
    taxreturnheaders = TaxReturnHeader.objects.all()
    taxreturndetails = TaxReturnDetail.objects.all()
    context = {'taxyears': taxyears, 'account': account, 'financialyear': FinancialYear(
    ), 'taxreturnheaders': taxreturnheaders, 'taxreturndetails': taxreturndetails}
    return render(request, 'shares/taxreturn_all.html', context)


def showTaxReturnDetail(request):

    # taxreturndetails=TaxReturnDetail.objects.filter(financial_start_date__gte=start_date,financial_end_date__lte=end_date)
    return render(request, 'shares/taxreturn_detail.html')


def calculateTaxReturn(request, accountid, startdate, enddate):
    start_date = dt.strptime(startdate, "%Y-%m-%d")
    end_date = dt.strptime(enddate, "%Y-%m-%d")
    account = AccountSettings.objects.get(pk=accountid)
    # first delete existing tax return record, make sure recalculate
    calTaxReturnFortheyear(request, accountid, start_date, end_date)

    taxreturndetails = TaxReturnDetail.objects.filter(
        financial_start_date__gte=start_date, financial_end_date__lte=end_date)
    taxreturndheaders = TaxReturnHeader.objects.filter(
        financial_start_date__gte=start_date, financial_end_date__lte=end_date)
    # context = {'taxreturndetails': taxreturndetails, "account": account,
    #            'taxreturndheaders': taxreturndheaders,
    #            'accountid':str(accountid),
    #            'startdate':startdate,
    #            'enddate':enddate,
    #            "showheader": True}
    context={'account':account,
            'start_date':startdate,
            'end_date':enddate,
            'taxreturns': taxreturndetails,
            'taxreturnheader': taxreturndheaders[0],
            }
    return render(request, 'shares/taxreturn.html', context)
    


def calTaxReturnFortheyear(request, accountid, start_date, end_date):
    account = AccountSettings.objects.get(pk=accountid)
    # first delete that year's tax return details and header records
    TaxReturnDetail.objects.filter(
        financial_start_date__gte=start_date, financial_end_date__lte=end_date).delete()
    TaxReturnHeader.objects.filter(
        financial_start_date__gte=start_date, financial_end_date__lte=end_date).delete()

    trades = account.tradinghistory_set.all()
    solds_date1 = trades.filter(
        date1_sold__gte=start_date, date1_sold__lte=end_date)
    solds_date2 = trades.filter(
        date2_sold__gte=start_date, date2_sold__lte=end_date)
    solds_date3 = trades.filter(
        date3_sold__gte=start_date, date3_sold__lte=end_date)
    genTaxReturn(solds_date1, "1", account, start_date, end_date)
    genTaxReturn(solds_date2, "2", account, start_date, end_date)
    genTaxReturn(solds_date3, "3", account, start_date, end_date)
    genTaxreturnHeader(account, start_date, end_date)


def genTaxReturn(solds, dateseq, account, start_date, end_date):
    if solds.count() <= 0:
        return

    for sold in solds:
        taxreturn = TaxReturnDetail.objects.create()
        taxreturn.account = account
        taxreturn.financial_start_date = start_date
        taxreturn.financial_end_date = end_date
        taxreturn.asx_code = sold.code
        taxreturn.date_acquired = sold.date_bought
        hold_days = 0
        gain = 0
        totaldays = 365
        if dateseq == "1":
            taxreturn.date_disposed = sold.date1_sold
            taxreturn.description = account.registrynumber+sold.code + \
                sold.date_bought.strftime(
                    '%Y%m%d')+'to'+sold.date1_sold.strftime('%Y%m%d')
            hold_days = sold.days1_held
            gain = sold.profit1_sold
        elif dateseq == "2":
            taxreturn.date_disposed = sold.date2_sold
            taxreturn.description = account.registrynumber+sold.code + \
                sold.date_bought.strftime(
                    '%Y%m%d')+'to'+sold.date2_sold.strftime('%Y%m%d')
            hold_days = sold.days2_held
            gain = sold.profit2_sold
        elif dateseq == "3":
            taxreturn.date_disposed = sold.date3_sold
            taxreturn.description = account.registrynumber+sold.code + \
                sold.date_bought.strftime(
                    '%Y%m%d')+'to'+sold.date3_sold.strftime('%Y%m%d')
            hold_days = sold.days3_held
            gain = sold.profit3_sold

        if end_date.year % 4 == 0:
            totaldays = 366

        taxreturn.discounted_gain = 0.00
        taxreturn.actual_all_gain = 0.00
        taxreturn.indexed_other_gain = 0.00
        taxreturn.loss = 0.00
        taxreturn.net_after_discounted = 0.00
        taxreturn.net_before_discounted = 0.00

        if hold_days > totaldays and gain > 0:
            taxreturn.discounted_gain = round(gain/2, 2)

        if hold_days <= totaldays and gain > 0:
            taxreturn.indexed_other_gain = gain

        if gain < 0:
            taxreturn.loss = gain
        else:
            taxreturn.actual_all_gain = gain

        taxreturn.net_after_discounted = round(taxreturn.discounted_gain
                                               + taxreturn.indexed_other_gain+taxreturn.loss, 3)
        taxreturn.net_before_discounted = round(taxreturn.actual_all_gain
                                                + taxreturn.loss, 3)

        taxreturn.save()

def testEmailSellIndicator(request):
    dfresult=test_email_sell()
    if dfresult is None:
        return HttpResponse('<html><body>No sell indicator has been sent</body><html>')
    else:
        return HttpResponse('<html><body>sell indicator has been sent</body><html>')


def genTaxreturnHeader(account, start_date, end_date):
    taxreturnH = TaxReturnHeader.objects.create()
    taxreturnH.account = account
    taxreturnH.financial_start_date = start_date
    taxreturnH.financial_end_date = end_date
    taxreturnDetails = TaxReturnDetail.objects.filter(
        financial_start_date__gte=start_date, financial_end_date__lte=end_date)
    taxreturnH.total_discounted_gain = round(taxreturnDetails.aggregate(
        Sum('discounted_gain'))['discounted_gain__sum'], 3)
    taxreturnH.total_indexed_other_gain = round(taxreturnDetails.aggregate(
        Sum('indexed_other_gain'))['indexed_other_gain__sum'], 3)
    taxreturnH.total_actual_all_gain = round(taxreturnDetails.aggregate(
        Sum('actual_all_gain'))['actual_all_gain__sum'], 3)
    taxreturnH.total_loss = round(
        taxreturnDetails.aggregate(Sum('loss'))['loss__sum'], 3)
    taxreturnH.total_net_after_discounted = round(taxreturnH.total_discounted_gain
                                                  + taxreturnH.total_indexed_other_gain+taxreturnH.total_loss, 3)
    taxreturnH.total_net_before_discounted = round(taxreturnH.total_actual_all_gain
                                                   + taxreturnH.total_loss, 3)
    taxreturnH.save()
    taxreturnDetails.update(taxreturnheader=taxreturnH)


class BuyShareLogHighReturnView(generics.ListAPIView):
    queryset = FindBuySharesLog.objects.filter(highest_return_percent__gte=10)
    serializer_class = BuyShareLogSerializer


class BuyShareLogNegativeReturnView(generics.ListAPIView):
    queryset = FindBuySharesLog.objects.filter(lowest_return_percent__lt=0)
    serializer_class = BuyShareLogSerializer

