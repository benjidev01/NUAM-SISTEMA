import { useEffect, useRef, useState } from 'react'
import AppLayout from './components/layout/AppLayout.jsx'
import Panel from './components/common/Panel.jsx'
import { api } from './api.js'
import './connected.css'
import catalog from './factors.json'
import DateField from './DateField.jsx'
const markets = catalog.markets
const labelFor = column => catalog.factors[column - 8].name
const emptyFilters = () => ({ market: '', year: '', origin: '', q: '' })

const zeros = () => Array(30).fill('0')
const initial = filters => ({ instrument: '', market: filters?.market || 'Acciones', year: filters?.year || String(new Date().getFullYear()), sequence: '10001', payment_date: '', dividend: '0', historical_value: '0', description: '', isfut: false, update_factor: '0', mode: 'amounts', values: zeros() })
const showError = error => error.message || 'No se pudo completar la operación.'

function Login({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    try { const result = await api('login/', { method: 'POST', body: { username, password } }); setPassword(''); onLogin(result.user) }
    catch (e) { setError(showError(e)) }
    finally { setBusy(false) }
  }
  return <main className="login"><form onSubmit={submit}><div className="brand-mark">N</div><h1>Ingresar a NUAM</h1><p>Consulta y administra las calificaciones de tu corredora.</p><label>Usuario<input autoComplete="username" required value={username} onChange={e => setUsername(e.target.value)} /></label><label>Contraseña<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} /></label>{error && <p role="alert" className="error">{error}</p>}<button className="primary" disabled={busy}>{busy ? 'Ingresando…' : 'Ingresar'}</button></form></main>
}

function Editor({ record, filters, onClose, onSaved }) {
  const [form, setForm] = useState(record ? { instrument: record.instrument, market: record.market, year: String(record.year), sequence: String(record.sequence), payment_date: record.payment_date, dividend: record.dividend, historical_value: record.historical_value, description: record.description, isfut: record.isfut, update_factor: record.update_factor, factor_overrides: record.mode === 'amounts' ? record.details.map(d => d.factor) : null, mode: record.mode, values: record.details.map(d => record.mode === 'amounts' ? d.amount : d.factor) } : initial(filters))
  const [step, setStep] = useState(1)
  const [preview, setPreview] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const change = (key, value) => setForm(old => ({ ...old, [key]: value }))
  async function next(event) {
    event.preventDefault(); setError('')
    if (step === 1 && form.mode === 'amounts') { setStep(2); return }
    if (step === 1 && form.mode === 'factors') { setStep(3); return }
    setBusy(true)
    try { const result = await api('calculate/', { method: 'POST', body: form }); setPreview(result.details); setStep(3) }
    catch (e) { setError(showError(e)) } finally { setBusy(false) }
  }
  async function save(event) {
    event.preventDefault(); setError(''); setBusy(true)
    try { await api(record?.id ? `qualifications/${record.id}/` : 'qualifications/', { method: record?.id ? 'PUT' : 'POST', body: form }); onSaved() }
    catch (e) { setError(showError(e)) } finally { setBusy(false) }
  }
  return <section className="editor" aria-label={record?.id ? 'Editar calificación' : 'Nueva calificación'}><h3>{record?.id ? 'Editar ajuste propio' : 'Nueva calificación'}</h3><p>Paso {step} de 3: {step === 1 ? 'Datos del evento' : step === 2 ? 'Montos' : 'Revisión de factores'}</p><form onSubmit={step === 3 ? save : next}>
    {step === 1 && <div className="fields"><label>Nemotécnico<input disabled={Boolean(record?.id)} required maxLength={50} pattern="[A-Za-z0-9._-]+" value={form.instrument} onChange={e => change('instrument', e.target.value.toUpperCase())} /></label><label>Mercado<select disabled={Boolean(record?.id)} value={form.market} onChange={e => change('market', e.target.value)}>{markets.map(m => <option key={m}>{m}</option>)}</select></label><label>Ejercicio<input type="number" min="1900" max="2200" disabled={Boolean(record?.id)} required value={form.year} onChange={e => change('year', e.target.value)} /></label><label>Secuencia<input type="number" min="10001" max="2147483647" disabled={Boolean(record?.id)} required value={form.sequence} onChange={e => change('sequence', e.target.value)} /></label><label>Tipo de ingreso<select value={form.mode} onChange={e => { change('mode', e.target.value); change('values', zeros()); change('factor_overrides', null); setPreview([]) }}><option value="amounts">Montos: calcular factores</option><option value="factors">Factores directos: saltar montos</option></select></label></div>}
    {step === 1 && <div className="fields"><DateField value={form.payment_date} onChange={value => change('payment_date', value)} /><label>Dividendo<input required inputMode="decimal" pattern="[0-9]+(\.[0-9]{1,8})?" value={form.dividend} onChange={e => change('dividend', e.target.value)} /></label><label>Valor histórico<input required inputMode="decimal" pattern="[0-9]+(\.[0-9]{1,8})?" value={form.historical_value} onChange={e => change('historical_value', e.target.value)} /></label><label>Acogido a ISFUT<input type="checkbox" checked={form.isfut} onChange={e => change('isfut', e.target.checked)} /></label><label>Factor de actualización<input required inputMode="decimal" value={form.update_factor} onChange={e => change('update_factor', e.target.value)} /></label><label>Descripción<input required maxLength={500} value={form.description} onChange={e => change('description', e.target.value)} /></label></div>}
    {(step === 2 || (step === 3 && form.mode === 'factors')) && <div className="factor-grid">{form.values.map((value, i) => <label key={i}>{form.mode === 'amounts' ? 'Monto' : 'Factor'} {i + 8} · {labelFor(i + 8)}<input inputMode="decimal" required pattern="[0-9]+(\.[0-9]{1,8})?" value={value} onChange={e => { change('values', form.values.map((v, n) => n === i ? e.target.value : v)); change('factor_overrides', null) }} /></label>)}</div>}
    {step === 3 && form.mode === 'amounts' && <><p>Factores calculados por el servidor, con ocho decimales. Suma 8–19 ≤ 1.</p><div className="factor-grid">{preview.map(d => <label key={d.column}>Factor {d.column} · {labelFor(d.column)}<input inputMode="decimal" required pattern="[0-9]+(\.[0-9]{1,8})?" value={d.factor} onChange={e => { const adjusted = preview.map(item => item.column === d.column ? { ...item, factor: e.target.value } : item); setPreview(adjusted); change('factor_overrides', adjusted.map(item => item.factor)) }} /></label>)}</div><p>Los factores se pueden ajustar sin borrar los montos originales. Al cambiar un monto y recalcular, se reemplaza el ajuste anterior.</p></>}
    <p className="hint">La corredora se toma de tu sesión. Los datos oficiales no se modifican. Usa punto para los decimales.</p>{error && <p role="alert" className="error">{error}</p>}<div className="actions"><button type="button" onClick={onClose} disabled={busy}>Cancelar</button>{step > 1 && <button type="button" onClick={() => { setStep(step === 3 && form.mode === 'amounts' ? 2 : 1); setError('') }} disabled={busy}>Volver</button>}<button className="primary" disabled={busy}>{busy ? 'Procesando…' : step === 3 ? 'Guardar calificación' : step === 2 ? 'Calcular factores' : 'Continuar'}</button></div></form></section>
}

function Grid({ data, canWrite, onEdit, onDelete }) {
  return <div className="table-wrap factor-table" tabIndex="0" aria-label="Desplazar tabla de factores"><table aria-label="Calificaciones y 30 factores"><thead><tr>{['Ejercicio', 'Instrumento', 'Secuencia', 'Fecha de pago', 'Descripción', 'ISFUT', 'Factor de actualización', 'Mercado', 'Origen', ...catalog.factors.map(f => `${f.column} · ${f.name}`), 'Acciones'].map((h, i) => <th className={i < 3 ? `fixed-${i}` : ''} key={h} scope="col">{h}</th>)}</tr></thead><tbody>{data.map(row => <tr key={row.id}><td className="fixed-0">{row.year}</td><td className="fixed-1"><b>{row.instrument}</b><details><summary>Datos del evento</summary><p>Pago: {row.payment_date}<br />Dividendo: {row.dividend}<br />Valor histórico: {row.historical_value}<br />{row.description}</p></details></td><td className="fixed-2">{row.sequence}</td><td>{row.payment_date}</td><td>{row.description}</td><td>{row.isfut ? 'Sí' : 'No'}</td><td className="numeric">{row.update_factor.replace('.', ',')}</td><td>{row.market}</td><td><span className={`pill ${row.origin === 'Oficial' ? 'validada' : 'borrador'}`}>{row.origin} · {row.source}</span></td>{row.details.map(d => <td key={d.column} className="code numeric">{d.factor.replace('.', ',')}</td>)}<td>{canWrite && row.origin === 'Local' ? <div className="actions"><button onClick={() => onEdit(row)}>Editar {row.instrument}</button><button onClick={() => onDelete(row)}>Eliminar {row.instrument}</button></div> : canWrite ? <button onClick={() => onEdit({ ...row, id: undefined })}>Crear ajuste {row.instrument}</button> : 'Solo lectura'}</td></tr>)}</tbody></table>{data.length === 0 && <p>No se encontraron registros para los filtros seleccionados.</p>}</div>
}

function Importer({ onSaved }) {
  const [previewPage, setPreviewPage] = useState(1)
  const [batch, setBatch] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function preview(event) {
    const file = event.target.files?.[0]; setBatch(null); setError(''); setPreviewPage(1)
    if (!file) return
    if (file.size > 8 * 1024 * 1024 || !file.name.toLowerCase().endsWith('.csv')) { setError('Selecciona un CSV de hasta 8 MiB.'); return }
    const body = new FormData(); body.append('file', file); setBusy(true)
    try { setBatch(await api('imports/preview/', { method: 'POST', body })) } catch (e) { setError(showError(e)) } finally { setBusy(false) }
  }
  async function confirm() { setBusy(true); setError(''); try { const r = await api(`imports/${batch.id}/confirm/`, { method: 'POST', body: {} }); setBatch(old => ({ ...old, done: true })); onSaved(r.detail) } catch (e) { setError(showError(e)) } finally { setBusy(false) } }
  return <Panel title="Importación masiva CSV"><p>UTF-8, coma o punto y coma, máximo 8 MiB y 10000 filas. Una fila por evento y 30 columnas numéricas. Se acepta la plantilla del grupo y el formato docente (MONTOS/FACTORES, ACN/CFI/FM, fecha DD-MM-AAAA y coma decimal). Si hay errores no se guarda ninguna calificación.</p><a href="/plantilla_nuam.csv" download>Descargar plantilla y ejemplo</a><label className="file-control">Seleccionar archivo CSV<input type="file" accept=".csv" onChange={preview} disabled={busy} /></label>{busy && <p role="status">Procesando archivo…</p>}{error && <p className="error" role="alert">{error}</p>}{batch && <><p>Filas válidas: {batch.count}. Errores: {batch.errors.length}.</p><p className="hash">SHA-256: {batch.sha256}</p>{batch.errors.length > 0 && <ul role="alert">{batch.errors.map(e => <li key={e.row}>Fila {e.row}: {JSON.stringify(e.detail)}</li>)}</ul>}<div className="table-wrap"><table><caption>Vista previa de montos y factores calculados · página {previewPage} de {Math.max(1, Math.ceil(batch.preview.length / 10))}</caption><thead><tr><th>Fila</th><th>Instrumento</th><th>Mercado</th><th>Ejercicio</th><th>Secuencia</th><th>Tipo</th><th>ISFUT</th><th>Actualización</th>{catalog.factors.map(f => <th key={f.column} scope="col">{f.column} · {f.name}</th>)}</tr></thead><tbody>{batch.preview.slice((previewPage - 1) * 10, previewPage * 10).map(r => <tr key={r.row}><td>{r.row}</td><td>{r.data.instrument}</td><td>{r.data.market}</td><td>{r.data.year}</td><td>{r.data.sequence}</td><td>{r.data.mode}</td><td>{r.data.isfut ? 'Sí' : 'No'}</td><td>{r.data.update_factor}</td>{r.details.map(d => <td key={d.column}><span>Factor: {d.factor.replace('.', ',')}</span>{d.amount !== null && <small> · Monto: {d.amount}</small>}</td>)}</tr>)}</tbody></table></div><div className="actions"><button disabled={previewPage === 1} onClick={() => setPreviewPage(p => p - 1)}>Filas anteriores</button><button disabled={previewPage * 10 >= batch.preview.length} onClick={() => setPreviewPage(p => p + 1)}>Filas siguientes</button></div><div className="actions"><a href={`/api/imports/${batch.id}/original/`}>Descargar original conservado</a><button className="primary" disabled={busy || batch.errors.length > 0 || batch.done} onClick={confirm}>{batch.done ? 'Carga confirmada' : 'Confirmar carga completa'}</button></div></>}</Panel>
}

function Audit() {
  const [data, setData] = useState({ results: [], page: 1, pages: 1, count: 0 })
  const [error, setError] = useState('')
  async function load(page) { try { setData(await api(`audit/?page=${page}`)); setError('') } catch (e) { setError(showError(e)) } }
  useEffect(() => { load(1) }, [])
  return <Panel title="Registro de auditoría"><p>Eventos de tu corredora. Se conserva el antes y después; no se editan ni eliminan registros del log.</p>{error && <p role="alert">{error}</p>}<div className="table-wrap"><table><thead><tr>{['Fecha y hora', 'Usuario', 'Acción', 'Registro', 'Origen', 'Detalle'].map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{data.results.map(r => <tr key={r.id}><td>{new Date(r.at).toLocaleString('es-CL')}</td><td>{r.user}</td><td>{r.action}</td><td>{r.record_id}</td><td>{r.batch ? 'CSV' : 'Manual'}</td><td><details><summary>Ver antes y después</summary><pre>{JSON.stringify({ antes: r.before, despues: r.after }, null, 2)}</pre></details></td></tr>)}</tbody></table></div><Pager data={data} onPage={load} /></Panel>
}

function Pager({ data, onPage }) { return <div className="actions"><button disabled={data.page <= 1} onClick={() => onPage(data.page - 1)}>Anterior</button><span role="status">Página {data.page} de {data.pages} · {data.count} registros</span><button disabled={data.page >= data.pages} onClick={() => onPage(data.page + 1)}>Siguiente</button></div> }

export default function ConnectedApp() {
  const [user, setUser] = useState(undefined)
  const [page, setPage] = useState('Resumen')
  const [notice, setNotice] = useState('')
  const [data, setData] = useState({ results: [], page: 1, pages: 1, count: 0 })
  const [filters, setFilters] = useState(emptyFilters)
  const [appliedFilters, setAppliedFilters] = useState(emptyFilters)
  const [editor, setEditor] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const [loading, setLoading] = useState(false)
  const requestId = useRef(0)
  const canWrite = user && user.role !== 'auditor'
  useEffect(() => { api('session/').then(r => setUser(r.user)).catch(e => { setUser(null); setNotice(showError(e)) }) }, [])
  async function load(n = 1) { const id = ++requestId.current; setLoading(true); try { const result = await api(`qualifications/?${new URLSearchParams({ ...appliedFilters, page: n })}`); if (id === requestId.current) setData(result) } catch (e) { if (id === requestId.current) setNotice(showError(e)) } finally { if (id === requestId.current) setLoading(false) } }
  useEffect(() => { if (user) load(1) }, [user, appliedFilters])
  async function signOut() { try { ++requestId.current; await api('logout/', { method: 'POST', body: {} }); setUser(null); setData({ results: [], page: 1, pages: 1, count: 0 }); setEditor(null); setDeleting(null); setNotice(''); setFilters(emptyFilters()); setAppliedFilters(emptyFilters()); setPage('Resumen'); await api('session/') } catch (e) { setNotice(showError(e)) } }
  async function remove() { try { await api(`qualifications/${deleting.id}/delete/`, { method: 'POST', body: { confirm: true } }); setDeleting(null); setNotice('Ajuste eliminado y cambio registrado.'); load(1) } catch (e) { setNotice(showError(e)) } }
  if (user === undefined) return <p role="status">Conectando con NUAM…</p>
  if (!user) return <><Login onLogin={setUser} />{notice && <p role="alert">{notice}</p>}</>
  return <AppLayout page={page} user={user} onLogout={signOut} onNavigate={p => { setPage(p); setEditor(null); setDeleting(null) }} notice={notice} onDismissNotice={() => setNotice('')}>
    {page === 'Resumen' && <section className="welcome"><div><p className="eyebrow light">CORREDORA: {user.broker}</p><h2>Bienvenido a NUAM</h2><p>Consulta las calificaciones oficiales y administra los ajustes de tu corredora.</p><button className="primary" onClick={() => setPage('Calificaciones')}>Ver calificaciones</button></div></section>}
    {(page === 'Resumen' || page === 'Calificaciones') && <Panel title="Calificaciones tributarias" action={canWrite && <button className="primary" onClick={() => setEditor({})}>＋ Nueva calificación</button>}>
      <form className="filters" onSubmit={e => { e.preventDefault(); setAppliedFilters({ ...filters }); setEditor(null) }}><label>Buscar instrumento<input value={filters.q} onChange={e => setFilters({ ...filters, q: e.target.value })} /></label><label>Mercado<select value={filters.market} onChange={e => setFilters({ ...filters, market: e.target.value })}><option value="">Todos</option>{markets.map(m => <option key={m}>{m}</option>)}</select></label><label>Ejercicio<input type="number" min="1900" max="2200" value={filters.year} onChange={e => setFilters({ ...filters, year: e.target.value })} /></label><label>Origen<select value={filters.origin} onChange={e => setFilters({ ...filters, origin: e.target.value })}><option value="">Todos</option><option>Oficial</option><option>Local</option></select></label><div className="actions"><button className="primary" type="submit">Buscar</button><button type="button" onClick={() => { setFilters(emptyFilters()); setAppliedFilters(emptyFilters()); setEditor(null) }}>Limpiar</button></div></form>
      {editor && <Editor key={editor.id || editor.instrument || 'new'} record={editor.instrument ? editor : null} filters={filters} onClose={() => setEditor(null)} onSaved={() => { setEditor(null); setNotice('Calificación guardada y cambio registrado.'); load(1) }} />}
      {deleting && <section className="confirm" role="alertdialog" aria-label="Confirmar eliminación"><p>¿Eliminar el ajuste de {deleting.instrument}? El dato oficial se conserva.</p><div className="actions"><button onClick={() => setDeleting(null)}>Cancelar eliminación</button><button className="danger" onClick={remove}>Confirmar eliminación</button></div></section>}
      {loading && <p role="status">Cargando…</p>}<Grid data={data.results} canWrite={canWrite} onEdit={setEditor} onDelete={setDeleting} /><Pager data={data} onPage={load} />
    </Panel>}
    {page === 'Importar CSV' && (canWrite ? <Importer onSaved={message => { setNotice(message); load(1) }} /> : <p>Tu rol de auditor permite consultar, pero no importar archivos.</p>)}
    {page === 'Auditoría' && <Audit />}
  </AppLayout>
}
