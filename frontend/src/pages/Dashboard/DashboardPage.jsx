import Panel from '../../components/common/Panel.jsx'
import StatCard from '../../components/common/StatCard.jsx'
import QualificationsTable from '../../components/tables/QualificationsTable.jsx'

function DashboardPage({ rows, onNavigate }) {
  return (
    <>
      <section className="welcome">
        <div>
          <p className="eyebrow light">CENTRO DE OPERACIONES</p>
          <h2>Bienvenido a NUAM</h2>
          <p>Administra y revisa las calificaciones tributarias de dividendos.</p>
        </div>
        <div className="welcome-icon" aria-hidden="true">◈</div>
      </section>
      <div className="stats">
        <StatCard label="Calificaciones" value={rows.length} note="Registros ficticios" />
        <StatCard label="Validadas" value={rows.filter(row => row.estado === 'Validada').length} note="En datos de demostración" />
        <StatCard label="Pendientes" value={rows.filter(row => row.estado === 'Pendiente').length} note="Requieren revisión" />
        <StatCard label="Período activo" value="2026" note="Ejercicio de demostración" />
      </div>
      <Panel
        title="Actividad reciente"
        action={<button className="text-button" onClick={() => onNavigate('Calificaciones')}>Ver calificaciones →</button>}
      >
        <QualificationsTable rows={rows.slice(0, 4)} />
      </Panel>
      <div className="hint">
        <b>Siguiente integración:</b> conectar el inicio de sesión, las calificaciones y los datos con la API Django cuando esté disponible.
      </div>
    </>
  )
}

export default DashboardPage
