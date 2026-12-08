from django.db import migrations


def install(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('''
        CREATE FUNCTION nuam_check_qualification() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF (SELECT COUNT(*) FROM core_factordetail WHERE qualification_id=NEW.id) <> 30 THEN
            RAISE EXCEPTION 'A qualification needs 30 detail rows';
          END IF;
          RETURN NULL;
        END; $$;
        CREATE CONSTRAINT TRIGGER qualification_complete AFTER INSERT OR UPDATE ON core_qualification
          DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nuam_check_qualification();
        CREATE FUNCTION nuam_official_detail_read_only() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF EXISTS(SELECT 1 FROM core_qualification WHERE id=OLD.qualification_id AND broker_id IS NULL) THEN
            RAISE EXCEPTION 'Official details are read-only';
          END IF;
          IF TG_OP='DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END; $$;
        CREATE TRIGGER official_detail_read_only BEFORE UPDATE OR DELETE ON core_factordetail
          FOR EACH ROW EXECUTE FUNCTION nuam_official_detail_read_only();
        ''')


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('DROP TRIGGER IF EXISTS qualification_complete ON core_qualification; DROP FUNCTION IF EXISTS nuam_check_qualification(); DROP TRIGGER IF EXISTS official_detail_read_only ON core_factordetail; DROP FUNCTION IF EXISTS nuam_official_detail_read_only();')


class Migration(migrations.Migration):
    dependencies = [('core', '0002_database_guards')]
    operations = [migrations.RunPython(install, uninstall)]
