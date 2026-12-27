-- Run once using psql as a local administrator. No password stored in this file.
\set ON_ERROR_STOP on
create role ica_owner login nosuperuser nocreatedb nocreaterole;
\password ica_owner
create database intelligent_commerce owner ica_owner encoding 'UTF8' template template0;
create role ica_bi login nosuperuser nocreatedb nocreaterole;
\password ica_bi
