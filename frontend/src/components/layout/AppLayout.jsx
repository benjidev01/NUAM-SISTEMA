import NoticeBanner from './NoticeBanner.jsx'
import Sidebar from './Sidebar.jsx'
import Topbar from './Topbar.jsx'

function AppLayout({ page, onNavigate, notice, onDismissNotice, user, onLogout, children }) {
  return (
    <div className="app-shell">
      <Sidebar page={page} onNavigate={onNavigate} user={user} onLogout={onLogout} />
      <main className="main">
        <Topbar page={page} user={user} />
        <div className="content">
          {notice && <NoticeBanner message={notice} onDismiss={onDismissNotice} />}
          {children}
        </div>
        <footer>NUAM · Proyecto Integrado · Prototipo académico de implementación</footer>
      </main>
    </div>
  )
}

export default AppLayout
