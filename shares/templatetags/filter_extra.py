from django import template

register = template.Library()

@register.simple_tag(takes_context=True)
def taxreturn_tag(context,**kwargs):
    taxreturndetails = context['taxreturndetails']
    start_date = kwargs['start_date']
    end_date=kwargs['end_date']
    return taxreturndetails.filter(financial_start_date__gte=start_date,financial_end_date__lte=end_date)

@register.simple_tag(takes_context=True)
def taxheader_tag(context,**kwargs):
    taxreturnheaders = context['taxreturnheaders']
    start_date=kwargs['start_date']
    end_date=kwargs['end_date']
    taxreturnheader = taxreturnheaders.filter(financial_start_date__gte=start_date,financial_end_date__lte=end_date)
    
    return taxreturnheader

@register.simple_tag()
def accordion_tag(**kwargs):
    headerid=kwargs['headerid']
    prefix=kwargs['prefix']
    return prefix+"collapse" + str(headerid)