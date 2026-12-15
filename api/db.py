import psycopg, re
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

def connect():
    return psycopg.connect("dbname=postgres user=postgres host=database", row_factory=dict_row)

def query(sql, args=()):
    with connect() as c:
        r=c.execute(sql,args)
        return r.fetchall() if r.description else []

def init():
    with connect() as c:
        c.execute("select pg_advisory_xact_lock(3080)")
        c.execute("""
        create extension if not exists vector;
        create table if not exists examples(id text primary key,kind text,title text,body text,url text,license text,embedding vector(384));
        create table if not exists settings(k text primary key,v jsonb);
        create table if not exists projects(id uuid primary key, data jsonb, updated timestamptz default now());
        create table if not exists docs(id text primary key,title text,body text,official boolean,embedding vector(384));
        create index if not exists words on docs using gin(to_tsvector('portuguese',title||' '||body));
        """)

def get(k, default=None):
    rows=query("select v from settings where k=%s",(k,))
    return rows[0]['v'] if rows else default

def put(k,v):
    query("insert into settings values(%s,%s) on conflict(k) do update set v=excluded.v",(k,Jsonb(v)))

model=None
def embed(texts):
    global model
    if not model:
        from fastembed import TextEmbedding
        model=TextEmbedding("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",threads=2,
            cache_dir='/root/.cache/embeddings',local_files_only=bool(get('vectors')))
    return [str(v.tolist()) for v in model.embed(texts,batch_size=8)]

def search(term,semantic=False):
    words=list(dict.fromkeys(re.findall(r'\w{3,}',term.lower())))[:65]
    if not words:
        return query("select id,title,body,official from docs order by title limit 30")
    vec=None
    if semantic and get('vectors'):
        try: vec=embed([term[:800]])[0]
        except Exception: pass
    return query("""
        with q as (select to_tsquery('portuguese',%s) as t)
        select id,title,body,official from docs,q
        where lower(title)=any(%s) or to_tsvector('portuguese',title||' '||body) @@ t or %s::vector is not null
        order by (lower(title)=any(%s)) desc,
        (ts_rank(to_tsvector('portuguese',title||' '||body),t)+coalesce(1-(embedding <=> %s::vector),0)) desc, official desc limit 24
    """, (' | '.join(words),words,vec,words,vec))
