function Topbar({ page, user }) {
  return (
    <header className="topbar">
      <div>
        <span className="eyebrow">NUAM / {page.toUpperCase()}</span>
        <h1>{page === 'Resumen' ? 'Panel general' : page}</h1>
      </div>
      <div className="top-actions">
        <span className="status-dot" aria-hidden="true"></span>
        <span className="session-label">{user?.broker}</span>
        <span className="user-chip" aria-label={`Usuario ${user?.username}`}>{user?.username?.slice(0, 2).toUpperCase()}</span>
      </div>
    </header>
  )
}

export default Topbar
