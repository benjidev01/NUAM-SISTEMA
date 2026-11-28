import NoticeBanner from './NoticeBanner.jsx'
import Sidebar from './Sidebar.jsx'
import Topbar from './Topbar.jsx'

function AppLayout({ page, onNavigate, notice, onDismissNotice, children }) {
  return (
    <div className="app-shell">
      <Sidebar page={page} onNavigate={onNavigate} />
      <main className="main">
        <Topbar page={page} />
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
