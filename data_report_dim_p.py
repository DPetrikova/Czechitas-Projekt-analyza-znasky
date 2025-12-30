import pandas as pd
import psycopg
from io import StringIO

# Zdrojova DB
SOURCE_DB_HOST =
SOURCE_DB_PORT =
SOURCE_DB_NAME =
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
    pp.p_number,
    ph.h_date,
    li.c_in, 
    li.c_in - ph.h_date as num, 
    pl.l_number,
    lc.h1_id, 
    pp.h2_id
from 
    public.p_h ph 
    left join public.p_p pp on ph.id = pp.hg_id
    left join public.p_l pl on pp.l_id = pl.id
    left join lateral (select * from public.l_i where p_id = pp.p_n order by c_in asc, id desc limit 1) li on true
    left join public.l_c lc on li.c_id = lc.id
where
    li.c_in > '20xx-01-01'"""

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
        cur.execute("DROP TABLE IF EXISTS public.data_report_dim_p")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS public.data_report_dim_p (
                p_number int4 NOT NULL,
                h_date date NOT NULL,
                c_in date NOT NULL,
                num int2 NOT NULL,
                l_number int2 NOT NULL,
                h1_id int2 NOT NULL, 
                h2_id float
            );
        """)
                    
        buffer = StringIO()
        df.to_csv(buffer, index=False, header=False)
        buffer.seek(0)

        # Rychle vlozeni dat pomoci COPY
        with cur.copy("COPY public.data_report_dim_pedigree (p_number, h_date, c_in, num, l_number, h1_id, h2_id) FROM STDIN WITH (FORMAT CSV)") as copy:
            copy.write(buffer.getvalue())
        conn_target.commit()