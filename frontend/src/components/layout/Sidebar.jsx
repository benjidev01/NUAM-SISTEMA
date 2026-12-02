const navigationItems = [
  { label: 'Resumen', icon: '▦' },
  { label: 'Calificaciones', icon: '▤' },
  { label: 'Importar CSV', icon: '⇧' },
  { label: 'Auditoría', icon: '◷' },
]

function Sidebar({ page, onNavigate }) {
  return (
    <aside className="sidebar" aria-label="Barra lateral">
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">N</div>
        <div>
          <b>NUAM</b>
          <small>GESTIÓN TRIBUTARIA</small>
        </div>
      </div>
      <div className="workspace-label">ESPACIO DE TRABAJO</div>
      <nav aria-label="Navegación principal">
        {navigationItems.map(({ label, icon }) => (
          <button
            key={label}
            className={page === label ? 'nav-item active' : 'nav-item'}
            aria-current={page === label ? 'page' : undefined}
            onClick={() => onNavigate(label)}
          >
            <span aria-hidden="true">{icon}</span>
            {label}
          </button>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="avatar" aria-hidden="true">BF</div>
        <div>
          <b>Benjamín Fuentes</b>
          <small>Administrador · Demo</small>
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
