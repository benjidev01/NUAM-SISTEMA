function QualificationsTable({ rows }) {
  return (
    <div className="table-wrap">
      <table aria-label="Tabla de calificaciones">
        <thead>
          <tr>
            <th scope="col">CÓDIGO</th>
            <th scope="col">NEMOTÉCNICO</th>
            <th scope="col">PERÍODO</th>
            <th scope="col">MERCADO</th>
            <th scope="col">FACTOR</th>
            <th scope="col">ESTADO</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.id}>
              <td className="code">{row.id}</td>
              <td>
                <b>{row.nemotecnico}</b>
                <small className="subcell">{row.instrumento}</small>
              </td>
              <td>{row.periodo}</td>
              <td>{row.mercado}</td>
              <td className="code">{row.factor}</td>
              <td>
                <span className={`pill ${row.estado.toLowerCase()}`}>{row.estado}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length === 0 && <p className="empty-line">No se encontraron registros.</p>}
    </div>
  )
}

export default QualificationsTable
