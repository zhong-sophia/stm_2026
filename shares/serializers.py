from rest_framework import serializers
from .models import FindBuySharesLog

class BuyShareLogSerializer(serializers.ModelSerializer):
    class Meta:
        model=FindBuySharesLog
        fields=('code','breakpoint_date','suggest_buy_price','reach20percent_no_days',
        'reachHighest_no_days','highest_return_percent','reachLowest_no_days','lowest_return_percent')