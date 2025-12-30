import pandas as pd
import psycopg
from io import StringIO

# Zdrojova DB
SOURCE_DB_HOST = 
SOURCE_DB_PORT = "
SOURCE_DB_NAME = "
SOURCE_DB_USER = 
SOURCE_DB_PASS =

# Cilova DB (datovy sklad)
TARGET_DB_HOST = 
TARGET_DB_PORT = 
TARGET_DB_NAME = 
TARGET_DB_USER = 
TARGET_DB_PASS = 

# Dotaz pro vytazeni dat ze zdrojove DB
query = """select
    -ri.id as id,
    ri.c as c_number,
    ri.e_p,
    ri.e as e_c,
    ri.k,
    ri.b,
    ri.d,
    ri.t,
    ri.v,
    ri2."day",
    ll.h_code,
    ll.h_name,
    li.ex_f_b,
    li.p_id
from
    public.r_i ri 
    join public.r_ir ri2 on ri.rid = ri2.id 
    join public.l_l ll on ri2.l_c = ll.l_code
    join public.l_c lc on ri.c = lc.c_number and ri2.l_code = lc.l_id and lc.c_t_id = 2
    join public.l_i li   on li.c_id = lc.id and li.egg_p = ri.egg_p and ri2.day >= li.c_in and ri2.day <= li.c_out 
    left join public.l_i li2 on li2.cage_id = li.c_id and li2.egg_p = li.egg_p and li2.c_in <= li.c_out and li2.c_out >= li.c_out and ri2.day >= li2.c_in and li.id <> li2.id
    join public.p_p pp on pp.p_number = li.p_id 
where
    li2.id is null"""

with psycopg.connect(
    host=SOURCE_DB_HOST,
    port=SOURCE_DB_PORT,
    dbname=SOURCE_DB_NAME,
    user=SOURCE_DB_USER,
    password=SOURCE_DB_PASS
    ) as conn_source:
    with conn_source.cursor() as cur:
        # Vytazeni dat do Pandas dataframu
        df = pd.read_sql(query, conn_source)
        
# Tady se daji data nejak predzpracovat, pokud je treba
# print(df.head())
# print(df.dtypes)

# Pripojeni k cilove DB
with psycopg.connect(
    host=TARGET_DB_HOST,
    port=TARGET_DB_PORT,
    dbname=TARGET_DB_NAME,
    user=TARGET_DB_USER,
    password=TARGET_DB_PASS
    ) as conn_target:
    with conn_target.cursor() as cur:
        # Zahozeni a vytvoreni tabulky
        cur.execute("DROP TABLE IF EXISTS public.data_report_fact_znaska")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS data_report_fact_znaska (
                id int8 NOT NULL,
                c_number int4 NOT NULL,
                e_p BOOLEAN NOT NULL,
                e_c int2 NOT NULL,
                k BOOLEAN NOT NULL,
	            b BOOLEAN NOT NULL,
	            d BOOLEAN NOT NULL,
	            t BOOLEAN NOT NULL,
	            v BOOLEAN NOT NULL,
	            day DATE NOT NULL,
                h_code int2 NOT NULL,
                h_name varchar(50) NOT NULL,
                ex_f_b BOOLEAN,
                p_id float8
            );
        """)

                    
        buffer = StringIO()
        df.to_csv(buffer, index=False, header=False)
        buffer.seek(0)

        # Rychle vlozeni dat pomoci COPY
        with cur.copy("COPY data_report_fact_znaska (id, c_number, e_p, e_c, k, b, d, t, v, day, h_code, h_name, ex_f_b, p_id) FROM STDIN WITH (FORMAT CSV)") as copy:
            copy.write(buffer.getvalue())
        conn_target.commit()


