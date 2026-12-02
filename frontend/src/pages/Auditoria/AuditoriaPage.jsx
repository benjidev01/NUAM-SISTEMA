import Panel from '../../components/common/Panel.jsx'
import './AuditoriaPage.css'

function AuditoriaPage() {
  return (
    <Panel title="Registro de auditoría">
      <p className="audit-description" id="audit-description">
        Consulta los eventos del sistema. Esta vista está preparada para mostrar fecha y hora,
        usuario responsable, acción, módulo afectado y descripción cuando se conecte el servicio
        de auditoría.
      </p>

      <div
        className="audit-table-scroll"
        role="region"
        aria-label="Tabla de registros de auditoría"
        tabIndex={0}
      >
        <table className="audit-table" aria-describedby="audit-description">
          <caption className="audit-visually-hidden">Registros de auditoría</caption>
          <thead>
            <tr>
              <th scope="col">Fecha y hora</th>
              <th scope="col">Usuario responsable</th>
              <th scope="col">Acción realizada</th>
              <th scope="col">Módulo afectado</th>
              <th scope="col">Descripción del evento</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={5}>
                <div className="audit-empty" role="status">
                  <span className="audit-empty-icon" aria-hidden="true">◷</span>
                  <h4>Registros aún no disponibles</h4>
                  <p>
                    Los registros se mostrarán aquí cuando se conecte el servicio de auditoría.
                    Por ahora, no hay eventos disponibles para consultar.
                  </p>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Panel>
  )
}

export default AuditoriaPage
