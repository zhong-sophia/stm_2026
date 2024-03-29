from shares.sharetrend import findShareBySector
from django.contrib import admin
from django.forms import ModelForm, widgets
from django import forms
from import_export.widgets import ForeignKeyWidget
from datetime import date
from .models import *
from import_export import resources, fields
from import_export.admin import ImportExportModelAdmin
from api.models import *

class ASXSectorsResource(resources.ModelResource):
    class Meta:
        model = ASXSector
        import_id_fields = {'sector_code'}
        fields = ('id', 'sector_code', 'sector_name')


class ASXSectorsAdmin(ImportExportModelAdmin):
    resource_class = ASXSectorsResource


class GICSResource(resources.ModelResource):
    class Meta:
        model = GICSSector
        asxsector = fields.Field(
            column_name='asxsector',
            attribute='asxsector',
            widget=ForeignKeyWidget(ASXSector, 'sector_name'))
        fields = ('id', 'GICS_code', 'asxsector', 'asxsector__sector_name')


class GICsSectorsAdmin(ImportExportModelAdmin):
    resource_class = GICSResource


class ASXCompanyResource(resources.ModelResource):
    class Meta:
        model = ASXCompany
        import_id_fields = ('code',)
        gicssector = fields.Field(
            column_name='gicssector',
            attribute='gicssector',
            widget=ForeignKeyWidget(GICSSector, 'GICS_code')
        )
        fields = ('id', 'code', 'market', 'company_name', 'listing_date',
                  'gicssector', 'gicssector__GICS_code', 'market_cap', 'upload_date')


class ASXCompanyAdmin(ImportExportModelAdmin):
    resource_class = ASXCompanyResource


# Register your models here.
admin.site.register(AccountSettings)
admin.site.register(CheckList)
admin.site.register(ResourceList)
admin.site.register(LocationList)
admin.site.register(ShareDetail)
admin.site.register(TradingHistory)
admin.site.register(CashFlow)
admin.site.register(TaxReturnHeader)
admin.site.register(TaxReturnDetail)
admin.site.register(FindBuySharesLog)
admin.site.register(FindSellSharesLog)
admin.site.register(ASXSector, ASXSectorsAdmin)
admin.site.register(GICSSector, GICsSectorsAdmin)
admin.site.register(ASXCompany, ASXCompanyAdmin)
admin.site.register(ConsolidationSplitShares)
admin.site.register(Tool)
admin.site.register(ToolArgument)
