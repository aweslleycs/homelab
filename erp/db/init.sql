CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
CREATE TABLE clientes (id serial PRIMARY KEY, nome text, cidade text, segmento text, limite numeric(12,2));
CREATE TABLE produtos (id serial PRIMARY KEY, sku text UNIQUE, nome text, categoria text, preco numeric(10,2), estoque int);
CREATE TABLE pedidos (id serial PRIMARY KEY, cliente_id int, criado_em timestamptz, status text, total numeric(12,2));
CREATE TABLE itens (id serial PRIMARY KEY, pedido_id int, produto_id int, qtd int, preco numeric(10,2));
INSERT INTO clientes(nome,cidade,segmento,limite)
 SELECT 'Cliente '||g, (ARRAY['São Paulo','Rio de Janeiro','Belo Horizonte','Curitiba','Porto Alegre','Recife','Salvador','Goiânia'])[1+g%8],
        (ARRAY['Varejo','Indústria','Serviços','Atacado'])[1+g%4], 5000+(g%50)*1000 FROM generate_series(1,5000) g;
INSERT INTO produtos(sku,nome,categoria,preco,estoque)
 SELECT 'SKU-'||lpad(g::text,5,'0'),'Produto '||g,(ARRAY['Informática','Escritório','Eletro','Ferramentas','Papelaria'])[1+g%5], round((10+random()*990)::numeric,2), 100000 FROM generate_series(1,2000) g;
INSERT INTO pedidos(cliente_id,criado_em,status,total)
 SELECT 1+(random()*4999)::int, now()-(random()*365||' days')::interval, (ARRAY['faturado','faturado','faturado','entregue','cancelado'])[1+(random()*4)::int], 0 FROM generate_series(1,150000);
INSERT INTO itens(pedido_id,produto_id,qtd,preco)
 SELECT p.id, 1+(random()*1999)::int, 1+(random()*9)::int, round((10+random()*990)::numeric,2) FROM pedidos p, generate_series(1,3);
UPDATE pedidos p SET total=s.t FROM (SELECT pedido_id, sum(qtd*preco) t FROM itens GROUP BY pedido_id) s WHERE s.pedido_id=p.id;
CREATE INDEX ON itens(pedido_id);
ANALYZE;
