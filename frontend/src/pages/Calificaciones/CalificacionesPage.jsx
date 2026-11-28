import Panel from '../../components/common/Panel.jsx'
import QualificationsTable from '../../components/tables/QualificationsTable.jsx'

function CalificacionesPage({
  filteredRows,
  query,
  onQueryChange,
  showForm,
  onToggleForm,
  form,
  onFormChange,
  onSave,
}) {
  return (
    <Panel
      title="Calificaciones tributarias"
      action={<button className="primary" onClick={onToggleForm}>＋ Nueva calificación</button>}
    >
      <div className="toolbar">
        <input
          value={query}
          onChange={event => onQueryChange(event.target.value)}
          aria-label="Buscar calificaciones"
          placeholder="Buscar por nemotécnico, código o período..."
        />
        <span>{filteredRows.length} resultados</span>
      </div>
      {showForm && (
        <form className="form-row" onSubmit={onSave}>
          <label>
            Nemotécnico
            <input
              value={form.nemotecnico}
              onChange={event => onFormChange({ ...form, nemotecnico: event.target.value })}
              placeholder="Ej. CHILE"
            />
          </label>
          <label>
            Período
            <input
              value={form.periodo}
              onChange={event => onFormChange({ ...form, periodo: event.target.value })}
            />
          </label>
          <label>
            Factor (8 decimales)
            <input
              value={form.factor}
              onChange={event => onFormChange({ ...form, factor: event.target.value })}
              placeholder="0.50000000"
            />
          </label>
          <button className="primary">Guardar demo</button>
        </form>
      )}
      <QualificationsTable rows={filteredRows} />
    </Panel>
  )
}

export default CalificacionesPage
