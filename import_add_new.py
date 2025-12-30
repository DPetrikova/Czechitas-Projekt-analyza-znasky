import pandas as pd
import psycopg
from datetime import datetime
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


last_id_query = """SELECT MAX("id") FROM data_report_fact_z"""

with psycopg.connect(
    host=TARGET_DB_HOST,
    port=TARGET_DB_PORT,
    dbname=TARGET_DB_NAME,
    user=TARGET_DB_USER,
    password=TARGET_DB_PASS
) as conn_target:
    with conn_target.cursor() as cur:
        cur.execute(last_id_query)
        last_id = cur.fetchone()[0]

print(last_id)

# Dotaz pro vytazeni dat ze zdrojove DB
query = f"""select
    egi.id,
    egi.c_number,
    egi.e_p,
    egi.e_c,
    egi.k,
    egi.b,
    egi.d,
    egi.t,
    egi.v,
    egi."timestamp",
    ll.h_code,
    ll.h_name,
    li.ex_f_b,
    li.p_id
from 
    public.e_g_i egi 
    join public.l_l ll on egi.l_id = ll.l_code 
    join public.l_c lc on ll.l_code = lc.l_id
                          and egi.c_number = lc.c_number
                          and lc.c_t_id = 2
    join public.l_i li   on li.c_id = lc.id 
                            and li.e_pos = egi.egg_p
                            and egi.day >= li.c_in
                            and egi.day <= li.c_out
    left join public.l_i li2 on li2.c_id = li.c_id
                                and li2.e_p = li.e_p
                                and li2.c_in <= li.c_out 
                                and li2.c_out >= li.c_out
                                and egi."timestamp" >= li2.c_in
                                and li.id <> li2.id
    join public.p_p pp on pp.p_number = li.p_id 
where
    li2.id is null AND egi."id" > {last_id}"""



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
    
        buffer = StringIO()
        df.to_csv(buffer, index=False, header=False)
        buffer.seek(0)

        # Rychle vlozeni dat pomoci COPY
        with cur.copy("COPY data_report_fact_znaska "
                            "(id, c_number, e_p, e_c, k,b, d, t, v, day," 
                            " h_code, h_name, ex_f_b, p_id)" 
                      "FROM STDIN WITH (FORMAT CSV)") as copy:
            copy.write(buffer.getvalue())
        conn_target.commit()
