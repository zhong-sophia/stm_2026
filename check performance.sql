-- select * from shares_findbuyshareslog
-- where open > low and (open-low)/low < 0.005  and close > open and (high-low)/low > 0.06 and (high-low)/low < 0.08

-- select * from shares_findbuyshareslog
-- where close > open and open == low and high == close and (high-low)/low < 0.03 and (high-low)/low > 0.005

-- select * from shares_findbuyshareslog
-- where close > open and high == close and low < open and (high-low)/low > 0.02 and (high-low)/low< 0.06

-- select * from shares_findbuyshareslog
-- where open == close and (low < open and (high-low)/low >= 0.03 and (high-low)/low <= 0.06)
-- select * from shares_findbuyshareslog
-- where (open == low or ((open-low)/low >= 0 and (open-low)/low < 0.025)) and (open == close or ((close-open)/open >= 0 and (close-open)/open < 0.015)) and high > open and (high-low)/low > 0.028 and (high-low)/low < 0.08

-- CREATE TABLE shares_findbuyshareslog_SuggestPrice_min_low_previousclose AS 
--   SELECT *
--   FROM shares_findbuyshareslog

 delete from shares_findbuyshareslog
 --delete from shares_findbuysharesindicatorlog
  

-- select strftime('%Y',breakpoint_date),strftime('%m',breakpoint_date),count(*)  from shares_findbuyshareslog
-- group by strftime('%Y',breakpoint_date),strftime('%m',breakpoint_date)
-- order by breakpoint_date desc

-- select *  from shares_findbuyshareslog
-- where reach15percent_no_days>=1 and reach15percent_no_days<=60
-- 
-- order by breakpoint_date desc

-- select 
-- code,breakpoint_date,suggest_buy_price,reach_suggest_buy_price_no_days,lowest_return_percent,reachLowest_no_days,reach15percent_no_days,reach15percent_day_price,reach20percent_date,reach20percent_no_days,reach20percent_no_days, highest_return_percent,reachHighest_no_days
-- --strftime('%Y',breakpoint_date),strftime('%m',breakpoint_date),count(*)   
-- from shares_findbuyshareslog_SuggestPrice_min_low_previousclose
-- where 
-- --reach15percent_no_days>reach_suggest_buy_price_no_days
-- reach_suggest_buy_price_no_days>0 and reach_suggest_buy_price_no_days<=10
-- and lowest_return_percent<-5.0
-- and reachLowest_no_days<=reach15percent_no_days


--and reach15percent_no_days<60 
--and reach15percent_no_days>=1
--and reach20percent_no_days>=1
--group by strftime('%Y',breakpoint_date),strftime('%m',breakpoint_date)
--order by breakpoint_date desc
-- order by reachLowest_no_days,lowest_return_percent

-- select * from shares_findbuyshareslog
-- where close > open and high > close and (close-low)/low > 0.05 and (close-low)/low < 0.15 and (high-close)/close < 0.1 and (high-close)/close > 0.03
-- AND reach20percent_no_days<=62
-- order by strftime('%m',breakpoint_date)


-- select * from shares_findbuyshareslog_SuggestPrice_remove_bigjump a
-- left join shares_findbuyshareslog b ON B.CODE=A.CODE
-- where b.code is NULL
-- and a.reach20percent_no_days>0 
-- and a.reach20percent_no_days<60
-- and a.reach_suggest_buy_price_no_days<=a.reach15percent_no_days
-- order by a.breakpoint_date desc

-- select count(*) from shares_findbuyshareslog
-- where reach15percent_no_days is null

-- select a.id,a.code,a.market,a.breakpoint_date,a.total_value,a.open,a.close,a.high,a.low,a.volume,a.suggest_buy_price,a.asxsector_id,a.highest_return_percent,a.highestprice_date,a.highestprice_day_price,a.reach20percent_date,a.reach20percent_day_price,a.reach20percent_no_days,a.reachHighest_no_days,a.lowest_return_percent,a.lowestprice_day_price,a.reachLowest_no_days,a.lowestprice_date,a.reach_suggest_buy_price_date,a.reach_suggest_buy_price_no_days,a.reach15percent_date,a.reach15percent_day_price,a.reach15percent_no_days,a.reach_suggest_buy_price from shares_findbuyshareslog_SuggestPrice_remove_bigjump a
-- left join  shares_findbuyshareslog b on a.code=b.code and a.breakpoint_date=b.breakpoint_date
-- where 
-- a.reach15percent_no_days>0 
-- and a.reach15percent_no_days<100
-- and
--  a.reach_suggest_buy_price_no_days<=15
--  and a.reach_suggest_buy_price_no_days<=a.reach15percent_no_days
--  and b.code is NULL
-- order by a.breakpoint_date desc


-- select *  from shares_findbuyshareslog a
-- left join shares_findbuysharesindicatorlog b on a.code=b.code
-- where a.code='STX'