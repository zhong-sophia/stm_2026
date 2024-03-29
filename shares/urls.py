from django.urls import path
from . import views
from django.views.generic import TemplateView

urlpatterns = [
    path('', views.home, name='home'),
    path('home/<str:accountid>/', views.home, name="home"),
    path('create_trade/<str:accountid>/',
         views.createTrade, name='create_trade'),
    path('update_trade/<str:pk>/<str:accountid>/',
         views.updateTrade, name='update_trade'),
    path('delete_trade/<str:pk>/<str:accountid>/',
         views.deleteTrade, name='delete_trade'),
    path('create_cash/<str:accountid>/', views.createCash, name='create_cash'),
    path('update_cash/<str:pk>/<str:accountid>/',
         views.updateCash, name='update_cash'),
    path('delete_cash/<str:pk>/<str:accountid>/',
         views.deleteCash, name='delete_cash'),
    path('tools/<str:accountid>/', views.tools, name='tools'),
    path('calculate_taxreturn/<str:accountid>/<str:startdate>/<str:enddate>/',
         views.calculateTaxReturn, name='calculate_taxreturn'),
    path('taxreturn_detail/', views.showTaxReturnDetail, name='taxreturn_detail'),
    path('test/<str:accountid>', views.test, name='test'),
    # path('react',TemplateView.as_view(template_name='index.html')),
    path('calculate_alltaxreturn/<str:accountid>/',
         views.calculateAllTaxReturn, name='calculate_alltaxreturn'),
    path('highreturn', views.BuyShareLogHighReturnView.as_view()),
    path('negativereturn', views.BuyShareLogNegativeReturnView.as_view()),
    path('testEmailSellIndicator',views.testEmailSellIndicator,name='email_sell_indicator')

]
