create view analytics.issues as
select 'delivered_missing_arrival' issue,count(*) n from dw.fact_orders where delivered and arrived is null
union all select 'arrived_before_purchase',count(*) from dw.fact_orders where arrived<purchased
union all select 'approval_after_shipping',count(*) from dw.fact_orders where approved>shipped
union all select 'arrival_before_shipping',count(*) from dw.fact_orders where arrived<shipped
union all select 'orders_multiple_reviews',count(*) from dw.fact_reviews where priority=2
union all select 'extra_reviews',count(*) from dw.fact_reviews where priority>1
union all select 'delivered_no_rating',count(*) from dw.fact_orders where delivered and score is null
union all select 'review_before_arrival',count(*) from dw.fact_orders where early_review
union all select 'missing_payment',count(*) from dw.fact_orders where paid is null
union all select 'payment_gap_over_cent',count(*) from dw.fact_orders where abs(paid-merchandise-freight)>0.01
union all select 'multi_seller',count(*) from dw.fact_orders where sellers>1
union all select 'missing_category',count(*) from raw.products where product_category_name is null
union all select 'unknown_translation',count(*) from raw.products p where product_category_name is not null and not exists(select from raw.translation t where t.product_category_name=p.product_category_name)
union all select 'outside_reporting_window',count(*) from dw.fact_orders where day not between '2017-01-01' and '2018-07-31';

create view analytics.checks as
select 'order_count' test,abs((select count(*) from raw.orders)-count(*)) violations from dw.fact_orders
union all select 'lines',abs((select count(*) from raw.order_items)-count(*)) from dw.fact_order_items
union all select 'reviews',abs((select count(*) from raw.order_reviews)-count(*)) from dw.fact_reviews
union all select 'payments',abs((select count(*) from raw.order_payments)-count(*)) from dw.fact_payments
union all select 'money',abs((select sum(price::numeric) from raw.order_items)-sum(merchandise)) from dw.fact_orders
union all select 'freight',abs((select sum(freight_value::numeric) from raw.order_items)-sum(freight)) from dw.fact_orders
union all select 'paid',abs((select sum(payment_value::numeric) from raw.order_payments)-sum(paid)) from dw.fact_orders
union all select 'gmv_by_month',count(*) from
(select date_trunc('month',o.order_purchase_timestamp::timestamp)::date month_start,sum(i.price::numeric) value
from raw.orders o join raw.order_items i using(order_id)
where order_status='delivered' and order_purchase_timestamp::date between '2017-01-01' and '2018-07-31' group by 1) x
full join analytics.monthly m using(month_start) where value is distinct from gmv
union all select 'missing_month',abs(count(*)-19) from analytics.monthly
union all select 'invalid_flags',count(*) from dw.fact_orders where (late is not null)<>eligible or (negative is not null)<>(delivered and score is not null)
union all select 'primary_review',abs(count(*)-(select count(distinct order_id) from raw.order_reviews)) from dw.fact_orders where score is not null
union all select 'bi_rows',abs(count(*)-(select sum(orders) from analytics.monthly)) from analytics.bi_orders;

-- Optional local reader created by the Windows bootstrap.
do $$
begin
 if exists(select from pg_roles where rolname='ica_bi') then
  grant usage on schema analytics to ica_bi;
  grant select on analytics.bi_orders,analytics.bi_dates,analytics.bi_states to ica_bi;
 end if;
end $$;
