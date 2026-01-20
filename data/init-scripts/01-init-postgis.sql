-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Create spatial index function
CREATE OR REPLACE FUNCTION create_spatial_indexes() RETURNS void AS $$
BEGIN
    -- This will be run automatically by Alembic migrations
    -- Just a placeholder for any custom PostGIS initialization
    RAISE NOTICE 'PostGIS extension enabled successfully';
END;
$$ LANGUAGE plpgsql;
