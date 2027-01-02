CREATE ROLE lab_migrator LOGIN PASSWORD 'CHANGE_ME_MIGRATOR';
CREATE ROLE lab_api      LOGIN PASSWORD 'CHANGE_ME_API';
CREATE ROLE lab_worker   LOGIN PASSWORD 'CHANGE_ME_WORKER';

GRANT CONNECT ON DATABASE labdb TO lab_migrator, lab_api, lab_worker;
GRANT USAGE ON SCHEMA public TO lab_migrator, lab_api, lab_worker;
GRANT CREATE ON SCHEMA public TO lab_migrator;

GRANT SELECT, INSERT ON TABLE events TO lab_api;
GRANT SELECT, UPDATE (status, result, processed_at) ON TABLE events TO lab_worker;
