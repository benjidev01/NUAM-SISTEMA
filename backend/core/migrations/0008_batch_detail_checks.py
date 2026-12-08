from django.db import migrations


def install(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    schema_editor.execute('''
        DROP TRIGGER details_integrity ON core_factordetail;

        CREATE FUNCTION nuam_check_queued_details() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE detail_count integer; total numeric;
        BEGIN
          IF EXISTS(SELECT 1 FROM core_qualification WHERE id=NEW.qualification_id) THEN
            SELECT COUNT(*), COALESCE(SUM(factor) FILTER (WHERE "column" BETWEEN 8 AND 19),0)
              INTO detail_count,total FROM core_factordetail WHERE qualification_id=NEW.qualification_id;
            IF detail_count <> 30 OR total > 1 THEN
              RAISE EXCEPTION 'A qualification needs 30 factors and sum 8..19 <= 1';
            END IF;
          END IF;
          RETURN NULL;
        END; $$;

        CREATE FUNCTION nuam_queue_detail_checks() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          -- One queued check per affected event, not thirty equal deferred checks.
          -- The queue is private to the connection and emptied at each commit.
          IF to_regclass('pg_temp.nuam_detail_check_queue') IS NULL THEN
            CREATE TEMP TABLE nuam_detail_check_queue(qualification_id uuid PRIMARY KEY) ON COMMIT DELETE ROWS;
            CREATE CONSTRAINT TRIGGER queued_details_integrity AFTER INSERT OR UPDATE ON nuam_detail_check_queue
              DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_queued_details();
          END IF;
          IF TG_OP IN ('DELETE', 'UPDATE') THEN
            INSERT INTO pg_temp.nuam_detail_check_queue
              SELECT DISTINCT qualification_id FROM old_details
              ON CONFLICT (qualification_id) DO UPDATE SET qualification_id=EXCLUDED.qualification_id;
          END IF;
          IF TG_OP IN ('INSERT', 'UPDATE') THEN
            INSERT INTO pg_temp.nuam_detail_check_queue
              SELECT DISTINCT qualification_id FROM new_details
              ON CONFLICT (qualification_id) DO UPDATE SET qualification_id=EXCLUDED.qualification_id;
          END IF;
          RETURN NULL;
        END; $$;
        CREATE TRIGGER details_insert_queue AFTER INSERT ON core_factordetail
          REFERENCING NEW TABLE AS new_details FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_detail_checks();
        CREATE TRIGGER details_update_queue AFTER UPDATE ON core_factordetail
          REFERENCING OLD TABLE AS old_details NEW TABLE AS new_details FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_detail_checks();
        CREATE TRIGGER details_delete_queue AFTER DELETE ON core_factordetail
          REFERENCING OLD TABLE AS old_details FOR EACH STATEMENT EXECUTE FUNCTION nuam_queue_detail_checks();
    ''')


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    schema_editor.execute('''
        DROP TRIGGER details_insert_queue ON core_factordetail;
        DROP TRIGGER details_update_queue ON core_factordetail;
        DROP TRIGGER details_delete_queue ON core_factordetail;
        DROP TABLE IF EXISTS pg_temp.nuam_detail_check_queue;
        DROP FUNCTION nuam_queue_detail_checks();
        DROP FUNCTION nuam_check_queued_details();
        CREATE CONSTRAINT TRIGGER details_integrity AFTER INSERT OR UPDATE OR DELETE ON core_factordetail
          DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_details();
    ''')


class Migration(migrations.Migration):
    dependencies = [('core', '0007_instrument_domain')]
    operations = [migrations.RunPython(install, uninstall)]
