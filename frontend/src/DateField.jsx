import { useState } from 'react'

export default function DateField({ value, onChange }) {
  const [open, setOpen] = useState(false)
  const [month, setMonth] = useState(Number(value?.slice(5, 7)) || new Date().getMonth() + 1)
  const [year, setYear] = useState(Number(value?.slice(0, 4)) || new Date().getFullYear())
  const days = new Date(year, month, 0).getDate()
  const offset = (new Date(year, month - 1, 1).getDay() + 6) % 7
  return <div className="date-field"><label>Fecha de pago<input required placeholder="AAAA-MM-DD" pattern="[0-9]{4}-[0-9]{2}-[0-9]{2}" value={value} onChange={event => onChange(event.target.value)} /></label><button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>Elegir fecha en calendario</button>{open && <section className="calendar" aria-label="Calendario de fecha de pago"><div className="fields"><label>Mes<select value={month} onChange={event => setMonth(Number(event.target.value))}>{Array.from({ length: 12 }, (_, index) => <option value={index + 1} key={index}>{new Date(2026, index, 1).toLocaleDateString('es-CL', { month: 'long' })}</option>)}</select></label><label>Año del calendario<input type="number" min="1900" max="2200" value={year} onChange={event => setYear(Number(event.target.value))} /></label></div><div className="calendar-days">{['L', 'M', 'X', 'J', 'V', 'S', 'D'].map((day, index) => <span key={index}>{day}</span>)}{Array.from({ length: offset }, (_, index) => <span key={`empty-${index}`} />)}{Array.from({ length: days }, (_, index) => <button type="button" key={index} aria-label={`Elegir día ${index + 1}`} onClick={() => { if (year >= 1900 && year <= 2200) { onChange(`${year}-${String(month).padStart(2, '0')}-${String(index + 1).padStart(2, '0')}`); setOpen(false) } }}>{index + 1}</button>)}</div><button type="button" onClick={() => setOpen(false)}>Cerrar calendario</button></section>}</div>
}
