create table dw.dim_date as
select d::date as day, date_trunc('month',d)::date month_start,extract(year from d)::int as year,
 to_char(d,'YYYY-MM') period, d::date between date '2017-01-01' and date '2018-07-31' in_scope
from generate_series(timestamp '2016-01-01',timestamp '2018-12-31',interval '1 day') d;
alter table dw.dim_date add primary key(day);
create table dw.dim_customer as select distinct customer_unique_id customer_key from raw.customers;
alter table dw.dim_customer add primary key(customer_key);
create table dw.dim_geography as select distinct customer_state state from raw.customers;
alter table dw.dim_geography add primary key(state);
create table dw.dim_product as select * from staging.products;
alter table dw.dim_product add primary key(product_id);
create table dw.dim_seller as select seller_id,seller_city city,seller_state state from raw.sellers;
alter table dw.dim_seller add primary key(seller_id);

create table dw.fact_reviews as select * from staging.reviews;
alter table dw.fact_reviews add primary key(order_id,review_id),add check(score between 1 and 5);
create table dw.fact_payments as
select order_id,payment_sequential::int seq,payment_type method,
 payment_installments::int installments,payment_value::numeric(14,2) paid
from raw.order_payments;
alter table dw.fact_payments add primary key(order_id,seq),add check(paid>=0);

create table dw.fact_order_items as
select i.order_id,i.order_item_id::int line,i.product_id,i.seller_id,
 i.price::numeric(14,2) price,i.freight_value::numeric(14,2) freight,
 o.purchased::date as day,o.customer_key,o.state,o.status
from raw.order_items i join staging.orders o using(order_id);
alter table dw.fact_order_items add primary key(order_id,line),
 add foreign key(product_id) references dw.dim_product,
 add foreign key(seller_id) references dw.dim_seller,
 add foreign key(customer_key) references dw.dim_customer,
 add foreign key(day) references dw.dim_date,
 add foreign key(state) references dw.dim_geography,add check(price>=0 and freight>=0);

-- Only join order-grain aggregates to the order header.
create table dw.fact_orders as
with items as (
 select order_id,sum(price) merchandise,sum(freight) freight,count(*) items,count(distinct seller_id) sellers
 from dw.fact_order_items group by order_id
), payments as (
 select order_id,sum(paid) paid from dw.fact_payments group by order_id
), base as (
 select o.*,purchased::date as day,i.merchandise,i.freight,i.items,i.sellers,p.paid,
 r.score,r.answered, status='delivered' delivered,
 status='delivered' and arrived is not null and arrived>=purchased
 and promised is not null and promised>=purchased::date eligible
 from staging.orders o left join items i using(order_id)
 left join payments p using(order_id) left join dw.fact_reviews r on r.order_id=o.order_id and r.priority=1
)
select *,case when delivered then merchandise end gmv,
 case when eligible then arrived::date-promised end days_vs_promise,
 case when eligible then extract(epoch from arrived-purchased)/86400 end delivery_days,
 case when eligible then (arrived::date>promised)::int end late,
 case when delivered and score is not null then (score<=2)::int end negative,
 case when delivered and arrived is not null then answered<arrived end early_review
from base;
alter table dw.fact_orders add primary key(order_id),
 add foreign key(day) references dw.dim_date,add foreign key(state) references dw.dim_geography,
 add foreign key(customer_key) references dw.dim_customer, add check(not delivered or gmv is not null);
alter table dw.fact_order_items add foreign key(order_id) references dw.fact_orders;
alter table dw.fact_reviews add foreign key(order_id) references dw.fact_orders;
alter table dw.fact_payments add foreign key(order_id) references dw.fact_orders;
analyze dw.fact_orders;
analyze dw.fact_order_items;
