"""Merge tape fills + API shards -> /home/user/nbadata/poly/fills/ym=YYYY-MM/*.parquet (tape schema + condition_id, source, txh),
and write markets.parquet (final). Wallet ids: tape dense ids (wallets.parquet) where known, else new ids from 2,000,000
(new_wallet_map.parquet holds key->id for those)."""
import glob, os, shutil, sys
import duckdb

ROOT = '/home/user/nbadata/poly'; RAW = f'{ROOT}/_raw'
WAL = '/home/user/poly/polymarket HMM/data/wallets.parquet'
TAPE = '/home/user/v4data_thick/fills/cg=sports/*.parquet'
c = duckdb.connect(); c.execute(f"SET threads=2; SET memory_limit='3GB'; SET temp_directory='{RAW}/duck'; SET preserve_insertion_order=false")
c.execute(f"""CREATE TABLE wmap AS SELECT CAST(('0x' || substr(lower(addr),3,16)) AS UBIGINT)::HUGEINT - 9223372036854775808 AS k, id FROM '{WAL}'""")
print('wmap', c.execute("select count(*), count(distinct k) from wmap").fetchall())
c.execute(f"CREATE TABLE sh AS SELECT * FROM read_parquet('{RAW}/shards/*.parquet')")
print('shard rows', c.execute("select count(*) from sh").fetchone())
c.execute("""CREATE TABLE newk AS SELECT k, 2000000 + row_number() OVER (ORDER BY k) - 1 AS id FROM
  (SELECT maker_w::HUGEINT AS k FROM sh UNION SELECT taker_w::HUGEINT FROM sh) WHERE k NOT IN (SELECT k FROM wmap)""")
print('new wallets', c.execute("select count(*) from newk").fetchone())
c.execute(f"COPY (SELECT printf('%016x', (k + 9223372036854775808)::UBIGINT) AS addr_key_hex, id FROM newk ORDER BY id) TO '{ROOT}/new_wallet_map.parquet' (FORMAT parquet, COMPRESSION zstd)")
c.execute("CREATE TABLE allmap AS SELECT * FROM wmap UNION ALL SELECT * FROM newk")
c.execute("""CREATE TABLE mk AS SELECT market_id, condition_id FROM read_parquet('%s/markets_pre.parquet')""" % ROOT)
c.execute(f"""CREATE TABLE api AS SELECT s.ts, s.market_id, s.yes_price, s.size, s.tby, a.id AS maker_id, b.id AS taker_id, s.mtok,
   CAST(NULL AS INTEGER) AS fk, CAST(NULL AS INTEGER) AS rn, s.txh, 'api' AS source
   FROM sh s LEFT JOIN allmap a ON a.k = s.maker_w::HUGEINT LEFT JOIN allmap b ON b.k = s.taker_w::HUGEINT""")
c.execute("DROP TABLE sh")
c.execute(f"""CREATE TABLE tape AS SELECT ts, market_id, yes_price, size, tby, maker_id, taker_id, mtok, fk, rn, CAST(NULL AS BIGINT) AS txh, 'tape' AS source
   FROM read_parquet('{TAPE}') WHERE market_id IN (SELECT market_id FROM mk)""")
print('tape rows', c.execute("select count(*) from tape").fetchone(), 'api rows', c.execute("select count(*) from api").fetchone())
c.execute("""CREATE TABLE u AS SELECT * FROM (
  SELECT *, row_number() OVER (PARTITION BY market_id, ts, round(yes_price*10000), round(size*100), tby, occ ORDER BY pri) AS rr FROM (
    SELECT *, 0 AS pri, row_number() OVER (PARTITION BY market_id, ts, round(yes_price*10000), round(size*100), tby) AS occ FROM tape
    UNION ALL
    SELECT *, 1 AS pri, row_number() OVER (PARTITION BY market_id, ts, round(yes_price*10000), round(size*100), tby) AS occ FROM api)) WHERE rr = 1""")
print('merged', c.execute("select source, count(*) from u group by 1").fetchall())
c.execute("DROP TABLE tape"); c.execute("DROP TABLE api")
out = f'{ROOT}/fills'
shutil.rmtree(out, ignore_errors=True)
c.execute("ALTER TABLE u ADD COLUMN ym VARCHAR"); c.execute("UPDATE u SET ym = strftime(to_timestamp(ts), '%Y-%m')")
for (ym,) in c.execute("select distinct ym from u order by 1").fetchall():
    os.makedirs(f'{out}/ym={ym}', exist_ok=True)
    c.execute(f"""COPY (SELECT u.ts, u.market_id, m.condition_id, u.yes_price, u.size, u.tby, u.maker_id, u.taker_id, u.mtok, u.fk, u.rn, u.txh, u.source
        FROM u JOIN mk m USING (market_id) WHERE u.ym='{ym}' ORDER BY u.market_id, u.ts)
        TO '{out}/ym={ym}/part_0.parquet' (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 9)""")
    print(ym, flush=True)
print('written', c.execute(f"select count(*), sum(size*yes_price) from read_parquet('{out}/*/*.parquet')").fetchall())
