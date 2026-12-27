create view analytics.orders as
select o.*,d.month_start,d.period from dw.fact_orders o join dw.dim_date d using(day) where d.in_scope;
create view analytics.summary as
select count(*) orders,count(gmv) delivered,sum(gmv) gmv,round(avg(gmv),2) aov,
 count(distinct customer_key) filter(where delivered) buyers,
 count(late) timed,sum(late) late_count,round(avg(late)*100,3) late_pct,
 count(negative) rated,sum(negative) negative_count,round(avg(negative)*100,3) negative_pct,
 count(*) filter(where early_review) early_reviews
from analytics.orders;

create materialized view analytics.monthly as
with m as (
select month_start,count(*) orders,count(gmv) delivered,sum(gmv) gmv,round(avg(gmv),2) aov,
 count(late) timed,sum(late) late_count,count(negative) rated,sum(negative) negative_count
from analytics.orders group by 1)
select *,round(100*(gmv/nullif(lag(gmv) over(order by month_start),0)-1),2) mom_pct
from m;
create unique index monthly_period on analytics.monthly(month_start);

create view analytics.states as select state,count(gmv) delivered,sum(gmv) gmv,count(late) timed,
 sum(late) late_count,round(avg(late)*100,3) late_pct,count(negative) rated,
 round(avg(negative)*100,3) negative_pct from analytics.orders group by state;

create view analytics.bi_orders as
select order_id,day,state,status,gmv,late,negative,delivery_days::double precision delivery_days,
 case late when 1 then 'Late' when 0 then 'On time' else 'Not measured' end service,
 case when delivered then score end score,days_vs_promise,early_review
from analytics.orders;
create view analytics.bi_dates as select day,period,year from dw.dim_date where in_scope;
create view analytics.bi_states as select state from dw.dim_geography;
