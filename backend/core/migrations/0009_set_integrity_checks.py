from django.db import migrations


FORWARD = '''
CREATE FUNCTION nuam_flush_integrity_queue() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  -- Serialize changes to a qualification before checking the final set. This
  -- also prevents two concurrent detail updates from passing separate sums.
  PERFORM q.id FROM core_qualification q
    JOIN pg_temp.nuam_integrity_ids p ON p.qualification_id=q.id
    ORDER BY q.id FOR UPDATE OF q;
  IF EXISTS (
    SELECT q.id FROM core_qualification q
    JOIN pg_temp.nuam_integrity_ids p ON p.qualification_id=q.id
    LEFT JOIN core_factordetail d ON d.qualification_id=q.id
    GROUP BY q.id HAVING COUNT(d.id) <> 30 OR
      COALESCE(SUM(d.factor) FILTER (WHERE d."column" BETWEEN 8 AND 19),0) > 1
  ) THEN
    RAISE EXCEPTION 'A qualification needs 30 factors and sum 8..19 <= 1';
  END IF;
  DELETE FROM pg_temp.nuam_integrity_ids;
  RETURN NULL;
END; $$;

CREATE FUNCTION nuam_prepare_integrity_queue() RETURNS void LANGUAGE plpgsql AS $$
BEGIN
  IF to_regclass('pg_temp.nuam_integrity_ids') IS NULL THEN
    CREATE TEMP TABLE nuam_integrity_ids(qualification_id uuid PRIMARY KEY) ON COMMIT DELETE ROWS;
    CREATE TEMP TABLE nuam_integrity_ticket(id boolean PRIMARY KEY) ON COMMIT DELETE ROWS;
    CREATE CONSTRAINT TRIGGER integrity_set_check AFTER INSERT OR UPDATE ON nuam_integrity_ticket
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_flush_integrity_queue();
  END IF;
END; $$;

CREATE OR REPLACE FUNCTION nuam_queue_detail_checks() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM nuam_prepare_integrity_queue();
  IF TG_OP IN ('DELETE','UPDATE') THEN
    INSERT INTO pg_temp.nuam_integrity_ids SELECT DISTINCT qualification_id FROM old_details ON CONFLICT DO NOTHING;
  END IF;
  IF TG_OP IN ('INSERT','UPDATE') THEN
    INSERT INTO pg_temp.nuam_integrity_ids SELECT DISTINCT qualification_id FROM new_details ON CONFLICT DO NOTHING;
  END IF;
  INSERT INTO pg_temp.nuam_integrity_ticket VALUES(true) ON CONFLICT(id) DO UPDATE SET id=EXCLUDED.id;
  RETURN NULL;
END; $$;

CREATE FUNCTION nuam_queue_event_checks() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM nuam_prepare_integrity_queue();
  IF TG_OP IN ('DELETE','UPDATE') THEN
    INSERT INTO pg_temp.nuam_integrity_ids SELECT id FROM old_events ON CONFLICT DO NOTHING;
  END IF;
  IF TG_OP IN ('INSERT','UPDATE') THEN
    INSERT INTO pg_temp.nuam_integrity_ids SELECT id FROM new_events ON CONFLICT DO NOTHING;
  END IF;
  INSERT INTO pg_temp.nuam_integrity_ticket VALUES(true) ON CONFLICT(id) DO UPDATE SET id=EXCLUDED.id;
  RETURN NULL;
END; $$;

DROP TRIGGER qualification_complete ON core_qualification;
CREATE TRIGGER event_insert_queue AFTER INSERT ON core_qualification
  REFERENCING NEW TABLE AS new_events FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_event_checks();
CREATE TRIGGER event_update_queue AFTER UPDATE ON core_qualification
  REFERENCING OLD TABLE AS old_events NEW TABLE AS new_events FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_event_checks();
CREATE TRIGGER event_delete_queue AFTER DELETE ON core_qualification
  REFERENCING OLD TABLE AS old_events FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_event_checks();
'''

REVERSE = '''
DROP TRIGGER event_insert_queue ON core_qualification;
DROP TRIGGER event_update_queue ON core_qualification;
DROP TRIGGER event_delete_queue ON core_qualification;
CREATE CONSTRAINT TRIGGER qualification_complete AFTER INSERT OR UPDATE ON core_qualification
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_qualification();
CREATE OR REPLACE FUNCTION nuam_queue_detail_checks() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF to_regclass('pg_temp.nuam_detail_check_queue') IS NULL THEN
    CREATE TEMP TABLE nuam_detail_check_queue(qualification_id uuid PRIMARY KEY) ON COMMIT DELETE ROWS;
    CREATE CONSTRAINT TRIGGER queued_details_integrity AFTER INSERT OR UPDATE ON nuam_detail_check_queue
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_queued_details();
  END IF;
  IF TG_OP IN ('DELETE','UPDATE') THEN
    INSERT INTO pg_temp.nuam_detail_check_queue SELECT DISTINCT qualification_id FROM old_details
      ON CONFLICT(qualification_id) DO UPDATE SET qualification_id=EXCLUDED.qualification_id;
  END IF;
  IF TG_OP IN ('INSERT','UPDATE') THEN
    INSERT INTO pg_temp.nuam_detail_check_queue SELECT DISTINCT qualification_id FROM new_details
      ON CONFLICT(qualification_id) DO UPDATE SET qualification_id=EXCLUDED.qualification_id;
  END IF;
  RETURN NULL;
END; $$;
DROP FUNCTION nuam_queue_event_checks();
DROP FUNCTION nuam_prepare_integrity_queue();
DROP TABLE IF EXISTS pg_temp.nuam_integrity_ticket;
DROP TABLE IF EXISTS pg_temp.nuam_integrity_ids;
DROP FUNCTION nuam_flush_integrity_queue();
'''


def forward(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute(FORWARD)


def reverse(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute(REVERSE)


class Migration(migrations.Migration):
    dependencies = [('core', '0008_batch_detail_checks')]
    operations = [migrations.RunPython(forward, reverse)]
