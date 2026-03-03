from django.db.models import fields
from django.forms import ModelForm, widgets
from django.forms.fields import DateField
from .models import *
from django import forms
from django.conf import settings
from bootstrap_datepicker_plus.widgets import DatePickerInput


localformat='%d/%m/%Y'
class TradeForm(ModelForm):
    class Meta:
        model=TradingHistory
        fields='__all__'
        exclude=('target_price','last_price','available_unit'
        ,'suggest_sell_price','suggest_sell_comment'
        ,'profit1_sold','days1_held'
        ,'profit2_sold','days2_held'
        ,'profit3_sold','days3_held',
        'profit_loss','net_profit_total',
        'profit_loss_percent','total_cost',
        'market_value','sell_indicator')
        #localized_fields ='__all__'
        widgets={
            'date_bought':DatePickerInput(options={"format": "DD/MM/YYYY"}),
            'date1_sold':DatePickerInput(options={"format": "DD/MM/YYYY"}),
            'date2_sold':DatePickerInput(options={"format": "DD/MM/YYYY"}),
            'date3_sold':DatePickerInput(options={"format": "DD/MM/YYYY"})
        }
        # help_texts={
        #     'days1_held':'>= 365/366 days capital gain discount applies'
        # }


class CashForm(ModelForm):
    class Meta:
        model=CashFlow
        fields='__all__'
        widgets={
            'date_transaction':DatePickerInput(options={"format": "DD/MM/YYYY"})
        }


Test_CHOICES= [
    ('checkSellIndicator', 'checkSellIndicator'),
    ('checkSellIndicatorLoop', 'checkSellIndicatorLoop'),
    ('findShareBySector', 'findShareBySector'),
    ('findBuyShares_back3years', 'findBuyShares_back3years'),
    ('findBreakpointByShare', 'findBreakpointByShare'),
    ('findSellShares','findSellShares'),
    ('findBuySharesReturn','findBuySharesReturn'),
    ('sendemail','sendemail')
    ]
class ToolForm(forms.Form):
    function_name=forms.CharField(label='Choose test function',
    widget=forms.Select(choices=Test_CHOICES))
    parameter1= forms.CharField(max_length=100,required=False)
    parameter2= forms.CharField(max_length=100,required=False)
    parameter3= forms.CharField(max_length=100,required=False)
    parameter4= forms.CharField(max_length=100,required=False)
    parameter5= forms.CharField(max_length=100,required=False)
    result=forms.CharField(label='Please check Result',max_length=100,required=False,
       widget=widgets.Textarea)
 

    def __init__(self,*args,**kwargs):
         super(ToolForm, self).__init__( *args, **kwargs)
         #need to excute super first, as the fields are set in the super class
         initial_arguments=kwargs.get('initial',None)
         if (not initial_arguments is None):
            result=initial_arguments.get('result',None)
         else:
            result=''
         if not result:
             del self.fields['result']






