from django.db import migrations


def install(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    schema_editor.execute('''
    CREATE FUNCTION nuam_audit_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN RAISE EXCEPTION 'Audit events are append-only'; END; $$;
    CREATE TRIGGER audit_append_only BEFORE UPDATE OR DELETE ON core_auditevent
      FOR EACH ROW EXECUTE FUNCTION nuam_audit_append_only();

    CREATE FUNCTION nuam_official_read_only() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF OLD.broker_id IS NULL THEN RAISE EXCEPTION 'Official data is read-only'; END IF;
      RETURN NEW;
    END; $$;
    CREATE TRIGGER official_read_only BEFORE UPDATE OR DELETE ON core_qualification
      FOR EACH ROW EXECUTE FUNCTION nuam_official_read_only();

    CREATE FUNCTION nuam_check_details() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE target uuid; detail_count integer; total numeric;
    BEGIN
      IF TG_OP = 'DELETE' THEN target := OLD.qualification_id; ELSE target := NEW.qualification_id; END IF;
      IF EXISTS(SELECT 1 FROM core_qualification WHERE id=target) THEN
        SELECT COUNT(*), COALESCE(SUM(factor) FILTER (WHERE "column" BETWEEN 8 AND 19),0)
          INTO detail_count,total FROM core_factordetail WHERE qualification_id=target;
        IF detail_count <> 30 OR total > 1 THEN
          RAISE EXCEPTION 'A qualification needs 30 factors and sum 8..19 <= 1';
        END IF;
      END IF;
      RETURN NULL;
    END; $$;
    CREATE CONSTRAINT TRIGGER details_integrity AFTER INSERT OR UPDATE OR DELETE ON core_factordetail
      DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_details();
    ''')


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('DROP TRIGGER IF EXISTS details_integrity ON core_factordetail; DROP FUNCTION IF EXISTS nuam_check_details(); DROP TRIGGER IF EXISTS official_read_only ON core_qualification; DROP FUNCTION IF EXISTS nuam_official_read_only(); DROP TRIGGER IF EXISTS audit_append_only ON core_auditevent; DROP FUNCTION IF EXISTS nuam_audit_append_only();')


class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]
    operations = [migrations.RunPython(install, uninstall)]
