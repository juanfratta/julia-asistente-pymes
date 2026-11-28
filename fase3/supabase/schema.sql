-- JulIA · Fase 3 · Esquema de Supabase
-- Correr una sola vez en el SQL Editor de Supabase. Es idempotente: se puede volver a correr.

create extension if not exists vector with schema extensions;

-- ------------------------------------------------------------------
-- 1. Base de conocimiento (RAG)
-- ------------------------------------------------------------------
create table if not exists public.kb_chunks (
  id            bigint generated always as identity primary key,
  doc_id        text not null,
  doc_titulo    text not null,
  seccion       text not null,
  contenido     text not null,
  tokens_aprox  integer not null,
  version       text not null,
  hash          text not null,
  embedding     extensions.vector(768) not null,
  indexado_en   timestamptz not null default now(),
  unique (doc_id, seccion)
);

create index if not exists kb_chunks_embedding_idx
  on public.kb_chunks using hnsw (embedding extensions.vector_cosine_ops);

-- Devuelve los k fragmentos más parecidos, con su similitud coseno (1 = idéntico).
-- El umbral NO se aplica acá: lo aplica n8n, para poder registrar la mejor similitud
-- aunque ningún fragmento lo supere.
create or replace function public.buscar_kb(consulta extensions.vector(768), k integer default 4)
returns table (id bigint, doc_id text, doc_titulo text, seccion text, contenido text, similitud double precision)
language sql stable
set search_path = public, extensions
as $$
  select c.id, c.doc_id, c.doc_titulo, c.seccion, c.contenido,
         1 - (c.embedding <=> consulta) as similitud
  from public.kb_chunks c
  order by c.embedding <=> consulta
  limit k;
$$;

-- ------------------------------------------------------------------
-- 2. Contactos y derivaciones
-- ------------------------------------------------------------------
create table if not exists public.contactos (
  id                 uuid primary key default gen_random_uuid(),
  creado             timestamptz not null default now(),
  actualizado        timestamptz not null default now(),
  entorno            text not null default 'prod' check (entorno in ('prod', 'prueba')),
  canal              text not null check (canal in ('whatsapp', 'web')),
  session_id         text not null,
  telefono           text,
  clave              text not null,          -- teléfono en WhatsApp, email en minúsculas en la web
  nombre             text not null,
  email              text not null,
  rubro              text not null,
  problema_resumen   text not null,
  problema_textual   text not null,
  origen_audio       boolean not null default false,
  consentimiento     boolean not null check (consentimiento),
  consentimiento_en  timestamptz not null default now(),
  estado             text not null default 'nuevo'
                     check (estado in ('nuevo', 'contactado', 'descartado', 'eliminado')),
  unique (entorno, clave)
);

create table if not exists public.derivaciones (
  id          uuid primary key default gen_random_uuid(),
  creado      timestamptz not null default now(),
  entorno     text not null default 'prod' check (entorno in ('prod', 'prueba')),
  canal       text not null check (canal in ('whatsapp', 'web')),
  session_id  text not null,
  telefono    text,
  contacto    text,                     -- en el chat web, el email o WhatsApp que deja la persona
  motivo      text not null check (motivo in ('pedido_del_usuario', 'urgencia', 'fuera_de_alcance', 'error_del_sistema')),
  resumen     text not null,
  estado      text not null default 'pendiente' check (estado in ('pendiente', 'atendida', 'descartada'))
);

-- Alta o actualización idempotente: si la misma clave vuelve a registrarse, se actualiza
-- la ficha en lugar de duplicarla. Devuelve si fue alta nueva o actualización.
create or replace function public.registrar_contacto(
  p_entorno text, p_canal text, p_session_id text, p_telefono text,
  p_nombre text, p_email text, p_rubro text, p_problema_resumen text,
  p_problema_textual text, p_origen_audio boolean
) returns table (id uuid, nuevo boolean)
language sql volatile
set search_path = public
as $$
  insert into public.contactos as c
    (entorno, canal, session_id, telefono, clave, nombre, email, rubro,
     problema_resumen, problema_textual, origen_audio, consentimiento)
  values
    (p_entorno, p_canal, p_session_id, p_telefono,
     coalesce(nullif(p_telefono, ''), lower(p_email)),
     p_nombre, lower(p_email), p_rubro, p_problema_resumen, p_problema_textual, p_origen_audio, true)
  on conflict (entorno, clave) do update set
     actualizado = now(), session_id = excluded.session_id, nombre = excluded.nombre,
     email = excluded.email, rubro = excluded.rubro, problema_resumen = excluded.problema_resumen,
     problema_textual = excluded.problema_textual, origen_audio = excluded.origen_audio,
     consentimiento_en = now(), estado = 'nuevo'
  returning c.id, (c.creado = c.actualizado) as nuevo;
$$;

-- ------------------------------------------------------------------
-- 3. Memoria de sesión (la usa el nodo Postgres Chat Memory de n8n)
-- La creamos nosotros para sumarle la fecha, que n8n no guarda y necesitamos para el vencimiento.
-- ------------------------------------------------------------------
create table if not exists public.n8n_chat_histories (
  id          serial primary key,
  session_id  varchar(255) not null,
  message     jsonb not null,
  created_at  timestamptz not null default now()
);
create index if not exists n8n_chat_histories_session_idx on public.n8n_chat_histories (session_id);

-- Borra las sesiones sin actividad en las últimas 24 horas (ventana de servicio de WhatsApp).
create or replace function public.vencer_sesiones() returns integer
language plpgsql volatile
set search_path = public
as $$
declare borradas integer;
begin
  delete from public.n8n_chat_histories h
  where h.session_id in (
    select session_id from public.n8n_chat_histories
    group by session_id having max(created_at) < now() - interval '24 hours'
  );
  get diagnostics borradas = row_count;
  return borradas;
end;
$$;

-- ------------------------------------------------------------------
-- 4. Observabilidad
-- ------------------------------------------------------------------
create table if not exists public.eventos (
  id               bigint generated always as identity primary key,
  creado           timestamptz not null default now(),
  entorno          text not null default 'prod' check (entorno in ('prod', 'prueba')),
  canal            text not null,
  session_id       text,
  tipo             text not null check (tipo in ('turno', 'rag', 'herramienta', 'guarda', 'validador', 'error', 'mantenimiento')),
  latencia_ms      integer,
  chars_entrada    integer,
  chars_salida     integer,
  rag_top_sim      double precision,
  rag_aceptados    integer,
  detalle          jsonb not null default '{}'::jsonb
);
create index if not exists eventos_creado_idx on public.eventos (creado);
create index if not exists eventos_tipo_idx on public.eventos (tipo, creado);

-- Métricas diarias para el tablero. Una fila por día y entorno.
create or replace view public.v_metricas_dia as
with t as (
  select date_trunc('day', e.creado) as dia, e.* from public.eventos e
)
select
  dia, entorno,
  count(distinct session_id) filter (where tipo = 'turno')                         as conversaciones,
  count(*) filter (where tipo = 'turno')                                           as turnos,
  percentile_cont(0.5)  within group (order by latencia_ms) filter (where tipo = 'turno') as latencia_p50_ms,
  percentile_cont(0.95) within group (order by latencia_ms) filter (where tipo = 'turno') as latencia_p95_ms,
  count(*) filter (where tipo = 'rag')                                             as busquedas_rag,
  round(avg(rag_top_sim) filter (where tipo = 'rag')::numeric, 3)                  as rag_sim_promedio,
  count(*) filter (where tipo = 'rag' and rag_aceptados = 0)                       as rag_sin_resultado,
  count(*) filter (where tipo = 'validador')                                       as validador_disparos,
  count(*) filter (where tipo = 'guarda')                                          as guardas_disparadas,
  count(*) filter (where tipo = 'error')                                           as errores
from t
group by dia, entorno;

create or replace view public.v_negocio_dia as
select d.dia, d.entorno,
  coalesce(c.contactos, 0)    as contactos,
  coalesce(r.derivaciones, 0) as derivaciones
from (select distinct date_trunc('day', creado) as dia, entorno from public.eventos) d
left join (select date_trunc('day', creado) as dia, entorno, count(*) as contactos
           from public.contactos group by 1, 2) c using (dia, entorno)
left join (select date_trunc('day', creado) as dia, entorno, count(*) as derivaciones
           from public.derivaciones group by 1, 2) r using (dia, entorno);

-- ------------------------------------------------------------------
-- 5. Seguridad: sin políticas, solo acceden el rol de servicio y la conexión de Postgres de n8n.
-- ------------------------------------------------------------------
alter table public.kb_chunks          enable row level security;
alter table public.contactos          enable row level security;
alter table public.derivaciones       enable row level security;
alter table public.n8n_chat_histories enable row level security;
alter table public.eventos            enable row level security;
