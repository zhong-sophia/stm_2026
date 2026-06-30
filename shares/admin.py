from shares.sharetrend import findShareBySector
from django.contrib import admin
from django.forms import ModelForm, ValidationError, widgets
from django import forms
from import_export.widgets import DateWidget, ForeignKeyWidget, IntegerWidget, Widget
from datetime import date, timezone
from .models import *
from django.db.models import Q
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

#Import will:

# UPDATE existing rows (if code matches)
# CREATE new rows (if code not found)
class MarketCapWidget(Widget):

    def clean(self, value, row=None, *args, **kwargs):
        #print("MarketCapWidget clean called with value:", value)
        if value is None:
            return None

        val = str(value).strip().upper()

        if val == "SUSPENDED":
            return None

        try:
            return int(float(val))
        except:
            return None

    def render(self, value, obj=None):
        return value

class GICSForeignKeyWidget(ForeignKeyWidget):
    # django-import-export calls clean() for each row during import, and passes the entire row as a dict to the widget. We can use this to perform a lookup based on the GICS code provided in the Excel file.
    def clean(self, value, row=None, *args, **kwargs):
        #print("GICSForeignKeyWidget clean called with value:", value)
        if value is None:
            return None

        val = str(value).strip()  # Normalize for comparison

        try:
            return self.model.objects.get(**{self.field: val})
        except self.model.DoesNotExist:
            print(f"GICSForeignKeyWidget can't find GICS code for ASX Code {row.get('ASX code')} with value:", value)
            row_number = getattr(self.resource, "_row_number", "Unknown")
            asx_code = row.get("ASX code") if row else "Unknown"

            raise ValueError(f"Row {row_number} (ASX: {asx_code}) → "
                f"GICS sector with {self.field}='{val}' does not exist.")
class ASXCompanyResource(resources.ModelResource):
    def init_instance(self, row=None):
        instance = super().init_instance(row)

        if row and row.get("_skip"):
            instance._skip = True  # ✅ attach to instance

        return instance
    
    code = fields.Field(column_name='ASX code', attribute='code')
    company_name = fields.Field(column_name='Company name', attribute='company_name')
    listing_date = fields.Field(column_name='Listing date', attribute='listing_date', widget=DateWidget(format='%d/%m/%Y'))
    market_cap = fields.Field(column_name='Market Cap', attribute='market_cap',widget=MarketCapWidget())
    gicssector = fields.Field(
        column_name='GICs industry group', # exact match with Excel header case-sensitive
        attribute='gicssector',
        widget=GICSForeignKeyWidget(GICSSector, 'GICS_code') # lookup field in GICSSector
    )
    class Meta:
        model = ASXCompany
        import_id_fields = ('code',)
      
        #fields are db fields, column_name are excel headers
        fields = ('code',  'company_name', 'listing_date',
                  'gicssector', 'market_cap', 'upload_date',
                   'is_active', 'inactive_date',)
        
    # ---------------------------------------------------
    # ✅ THIS is the key part
    # ---------------------------------------------------
    def before_save_instance(self, instance, *args,**kwargs):
        if instance.market_cap is None or instance.gicssector.asxsector.sector_code == "NONE":
            instance.is_active = False
            instance.inactive_date = date.today()
        # Only for NEW records
        if instance.pk is None:
            instance.market = "AX"
            instance.upload_date = date.today()  # only set upload date when creating new record, not when updating existing record
    
    def before_import(self, dataset, *args, **kwargs):
        print("IMPORT STARTED")
        self._imported_codes = set()

        for row in dataset.dict:
            if 'ASX code' in row and row['ASX code']:
                self._imported_codes.add(row['ASX code'])
    # doesn't work
    # def skip_row(self, instance, original, row, import_validation_errors=None):
       
    #     if getattr(instance, "_skip", False):
    #         print(f"Skipping {instance.code}")
    #         return True

    #     return super().skip_row(instance, original, row, import_validation_errors)
    
    # def before_import_row(self, row, **kwargs):
    #     gics = str(row.get("GICs industry group")).strip().lower()

    #     if gics in ["not applic", "class pend", ""]:

    #         row["_skip"] = True # Mark the row to be skipped in skip_row()
    # def before_import_row(self, row, **kwargs):
    #     print("HIT ROW:", row)
    #     mc = row.get('market_cap')

    #     if isinstance(mc, str) and mc.strip().upper() == "SUSPENDED":
    #         row['is_active'] = False
    #         row['market_cap'] = None   
    #         row['inactive_date']=timezone.now().date()
        
    #     # handle scientific notation like 1.168E+11
    #     try:
    #         row['market_cap'] = int(float(mc))
    #     except:
    #         row['market_cap'] = None
    # ---------------------------------------------------
    # OPTIONAL: mark missing rows as inactive (NO DELETE)
    # ---------------------------------------------------
    def after_import(self, dataset, result, using_transactions, dry_run, **kwargs):
        if dry_run:
            return

        ASXCompany.objects.filter(
            Q(~Q(code__in=self._imported_codes))
        ).update(
            is_active=False,
            inactive_date=date.today() 
        )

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
admin.site.register(ASXCompany_resources)
