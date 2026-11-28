import { useMemo, useState } from 'react'
import AppLayout from './components/layout/AppLayout.jsx'
import AuditoriaPage from './pages/Auditoria/AuditoriaPage.jsx'
import CalificacionesPage from './pages/Calificaciones/CalificacionesPage.jsx'
import DashboardPage from './pages/Dashboard/DashboardPage.jsx'
import ImportacionPage from './pages/Importacion/ImportacionPage.jsx'

const seed = [
  { id: 'CAL-001', nemotecnico: 'CHILE', instrumento: 'Acción', periodo: '2026', mercado: 'Nacional', estado: 'Validada', factor: '0.51526078' },
  { id: 'CAL-002', nemotecnico: 'SQM-B', instrumento: 'Acción', periodo: '2026', mercado: 'Nacional', estado: 'Pendiente', factor: '0.48215000' },
  { id: 'CAL-003', nemotecnico: 'COPEC', instrumento: 'Acción', periodo: '2025', mercado: 'Nacional', estado: 'Validada', factor: '0.75000000' },
  { id: 'CAL-004', nemotecnico: 'BCI', instrumento: 'Acción', periodo: '2025', mercado: 'Nacional', estado: 'Borrador', factor: '0.33333333' },
]
function App() {
  const [page, setPage] = useState('Resumen')
  const [rows, setRows] = useState(seed)
  const [query, setQuery] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ nemotecnico: '', periodo: '2026', factor: '' })
  const [notice, setNotice] = useState('Prototipo local: los datos son ficticios y aún no se conectan al servidor.')
  const filtered = useMemo(() => rows.filter(r => `${r.nemotecnico} ${r.id} ${r.periodo}`.toLowerCase().includes(query.toLowerCase())), [rows, query])
  function save(e) {
    e.preventDefault()
    if (!form.nemotecnico.trim() || !/^\d+(\.\d{1,8})?$/.test(form.factor)) {
      setNotice('Completa el nemotécnico y un factor numérico de hasta 8 decimales.')
      return
    }
    setRows([...rows, { id: `CAL-${String(rows.length + 1).padStart(3, '0')}`, nemotecnico: form.nemotecnico.toUpperCase(), instrumento: 'Acción', periodo: form.periodo, mercado: 'Nacional', estado: 'Borrador', factor: Number(form.factor).toFixed(8) }])
    setForm({ nemotecnico: '', periodo: '2026', factor: '' }); setShowForm(false); setPage('Calificaciones')
    setNotice('Registro ficticio agregado en memoria del navegador. Aún no se guarda en PostgreSQL.')
  }
  return (
    <AppLayout
      page={page}
      onNavigate={setPage}
      notice={notice}
      onDismissNotice={() => setNotice('')}
    >
        {page === 'Resumen' && <DashboardPage rows={rows} onNavigate={setPage} />}
        {page === 'Calificaciones' && (
          <CalificacionesPage
            filteredRows={filtered}
            query={query}
            onQueryChange={setQuery}
            showForm={showForm}
            onToggleForm={() => setShowForm(!showForm)}
            form={form}
            onFormChange={setForm}
            onSave={save}
          />
        )}
        {page === 'Importar CSV' && <ImportacionPage onNotice={setNotice} />}
        {page === 'Auditoría' && <AuditoriaPage />}
    </AppLayout>
  )
}
export default App
