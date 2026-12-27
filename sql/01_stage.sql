-- Exact source hashes pin column types. Unexpected values fail the transaction.
create view staging.orders as
select o.order_id, c.customer_unique_id customer_key,c.customer_state state,
 o.order_status status, o.order_purchase_timestamp::timestamp purchased,
 o.order_approved_at::timestamp approved, o.order_delivered_carrier_date::timestamp shipped,
 o.order_delivered_customer_date::timestamp arrived, o.order_estimated_delivery_date::date promised
from raw.orders o join raw.customers c using(customer_id);

create view staging.reviews as
select order_id,review_id,review_score::int score,review_answer_timestamp::timestamp answered,
 row_number() over(partition by order_id order by review_answer_timestamp desc nulls last,review_id collate "C") priority
from raw.order_reviews;

create view staging.products as
select p.product_id, coalesce(t.product_category_name_english,p.product_category_name,'Unknown') category,
 p.product_weight_g::numeric weight_g
from raw.products p left join raw.translation t using(product_category_name);

-- Prefix is not a location key. Keep state, remove repeated coordinate pairs.
create table staging.geo as
select zip,state,avg(lat) lat,avg(lon) lon,count(*) points from
(select distinct geolocation_zip_code_prefix zip,geolocation_state state,
 geolocation_lat::double precision lat,geolocation_lng::double precision lon
 from raw.geolocation) x
where lat between -90 and 90 and lon between -180 and 180
group by zip,state;
alter table staging.geo add primary key(zip,state);
