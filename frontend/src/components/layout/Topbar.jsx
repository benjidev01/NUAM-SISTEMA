function Topbar({ page }) {
  return (
    <header className="topbar">
      <div>
        <span className="eyebrow">NUAM / {page.toUpperCase()}</span>
        <h1>{page === 'Resumen' ? 'Panel general' : page}</h1>
      </div>
      <div className="top-actions">
        <span className="status-dot" aria-hidden="true"></span>
        <span>Entorno de demostración</span>
        <span className="user-chip" role="img" aria-label="Usuario de demostración, iniciales BF">BF</span>
      </div>
    </header>
  )
}

export default Topbar
