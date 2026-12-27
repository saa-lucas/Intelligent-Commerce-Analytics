-- Q01 Which months grew? First month has no baseline.
select * from analytics.monthly order by month_start;
-- Q02 What is the trailing three-month mean, excluding incomplete windows?
select month_start,case when count(*) over w=3 then round(avg(gmv) over w,2) end trailing
from analytics.monthly window w as(order by month_start rows between 2 preceding and current row);
-- Q03 How do like months compare a year apart?
select m.month_start,round(100*(m.gmv/nullif(p.gmv,0)-1),2) yoy
from analytics.monthly m join analytics.monthly p on p.month_start=m.month_start-interval '1 year' order by 1;
-- Q04 Which states drive GMV?
select state,gmv,round(100*gmv/sum(gmv) over(),2) share from analytics.states order by gmv desc;
-- Q05 How many observed buyers have multiple delivered orders?
select count(*) buyers,count(*) filter(where orders>1) repeat_buyers from
(select customer_key,count(*) orders from analytics.orders where delivered group by 1) b;
-- Q06 Where does shipping represent the largest share of checkout value?
select state,round(100*sum(freight)/nullif(sum(gmv+freight),0),2) freight_pct
from analytics.orders where delivered group by state order by 2 desc;
-- Q07 Which categories contribute most to merchandise sales?
select category,sum(price) gmv from dw.fact_order_items join dw.dim_product using(product_id)
join dw.dim_date using(day) where in_scope and status='delivered' group by 1 order by 2 desc,1 limit 10;
-- Q08 How many sellers reach 80%? Include the crossing seller.
with s as (select seller_id,sum(price) sales from dw.fact_order_items join dw.dim_date using(day)
where in_scope and status='delivered' group by 1),
p as (select *,sum(sales) over(order by sales desc,seller_id) running,sum(sales) over() total from s)
select count(*) sellers,count(*) filter(where running-sales<total*.8) to_80pct from p;
-- Q09 Which sellers lead each seller state?
with s as (select d.state,i.seller_id,sum(price) sales from dw.fact_order_items i join dw.dim_seller d using(seller_id)
join dw.dim_date using(day) where in_scope and status='delivered' group by 1,2)
select * from (select *,dense_rank() over(partition by state order by sales desc) pos from s) x
where pos<=3 order by state,pos,seller_id;
-- Q10 How are payment amounts distributed? Amounts include freight.
select method,sum(p.paid) amount from dw.fact_payments p join analytics.orders o using(order_id)
where delivered group by 1 order by 2 desc;
-- Q11 Are cancellations concentrated in a month?
select period,round(100*avg((status='canceled')::int),2) cancellation_pct from analytics.orders group by 1 order by 1;
-- Q12 How often is a delivered order fulfilled by multiple sellers?
select sellers>1 multiple,count(*) from analytics.orders where delivered group by 1 order by 1;
-- Q13 Where is the operational backlog in absolute terms?
select state,late_count,timed,late_pct from analytics.states order by late_count desc,state;
-- Q14 How long do the slowest deliveries take?
select state,percentile_cont(array[.5,.9,.95]) within group(order by delivery_days) days
from analytics.orders where eligible group by 1 order by 1;
-- Q15 What share misses by over a week?
select period,round(100*avg((days_vs_promise>7)::int),2) severe_pct from analytics.orders group by 1 order by 1;
-- Q16 Is review coverage comparable for late and on-time orders?
select late,count(*) timed,count(negative) rated,round(100*count(negative)/count(*)::numeric,2) coverage
from analytics.orders where eligible group by 1 order by 1;
-- Q17 Does response timing change the observed negative share?
select service,case when grouping(early_review)=1 then 'All' when early_review then 'Before' else 'At or after' end timing,
 count(*) rated,sum(negative) negatives,round(avg(negative)*100,2) negative_pct
from analytics.bi_orders where late is not null and negative is not null
group by grouping sets ((service),(service,early_review)) order by 1,2;
-- Q18 Does the first vs last answer rule matter?
with first_answer as (select distinct on(order_id) order_id,score from dw.fact_reviews order by order_id,priority desc)
select count(*) filter(where r.score<>o.score) changed,round(avg((r.score<=2)::int)*100,3) earliest_negative_pct,
round(avg(o.negative)*100,3) latest_negative_pct from analytics.orders o join first_answer r using(order_id) where delivered;
-- Q19 How many orders need reconciliation?
select status,count(*) filter(where paid is null) missing,count(*) filter(where abs(paid-merchandise-freight)>.01) gaps
from analytics.orders group by status order by 1;
-- Q20 What explains the change in delivered GMV? Exact sequential decomposition before rounding.
with x as (select month_start,delivered n,gmv/delivered a,lag(delivered) over w n0,lag(gmv/delivered) over w a0
from analytics.monthly window w as(order by month_start))
select month_start,round((n-n0)*a0,2) volume,round((a-a0)*n,2) ticket from x order by 1;
