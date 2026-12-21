-- Devoirs IA - Database Initialization
-- Extensions et configuration initiale PostgreSQL

-- Activer extensions utiles
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- Pour recherche textuelle
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- Index GIN sur UUID

-- Configuration timezone
SET timezone = 'Europe/Paris';

-- Commentaires sur les tables (seront ajoutés par Alembic)
-- Cette table sera créée par la migration initiale