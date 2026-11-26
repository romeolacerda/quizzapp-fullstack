-- Runs once, on the first start of the container (empty volume).
-- Separate database so tests never touch development data.
CREATE DATABASE quiz_test OWNER quiz;
