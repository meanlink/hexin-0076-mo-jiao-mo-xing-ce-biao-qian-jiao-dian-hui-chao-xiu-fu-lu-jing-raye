ALTER TABLE adhesive_cases ADD COLUMN close_minute integer;
UPDATE adhesive_cases SET close_minute=last_minute;
ALTER TABLE adhesive_cases ALTER COLUMN close_minute SET NOT NULL;
ALTER TABLE adhesive_cases ADD CONSTRAINT adhesive_cases_close_minute_check
    CHECK (close_minute BETWEEN 0 AND 10080);
ALTER TABLE adhesive_cases DROP CONSTRAINT adhesive_cases_state_check;
ALTER TABLE adhesive_cases ADD CONSTRAINT adhesive_cases_state_check
    CHECK (state IN ('observing','queued','routing','ready','overnight','filed'));
ALTER TABLE rework_steps ADD COLUMN issued_minute integer;
UPDATE rework_steps SET issued_minute=earliest_minute-CASE issued_action
    WHEN 'air' THEN 18 WHEN 'wait' THEN 30 ELSE 8 END;
ALTER TABLE rework_steps ALTER COLUMN issued_minute SET NOT NULL;
ALTER TABLE rework_steps ADD CONSTRAINT rework_steps_issued_minute_check
    CHECK (issued_minute BETWEEN 0 AND 10080);
