import { useRef, useState } from 'react'
import Panel from '../../components/common/Panel.jsx'
import './ImportacionPage.css'

const DELIMITERS = [',', ';', '\t', '|']

function parseRecords(content, delimiter) {
  const records = []
  let record = []
  let field = ''
  let insideQuotes = false
  let afterClosingQuote = false

  for (let index = 0; index < content.length; index += 1) {
    const character = content[index]

    if (insideQuotes) {
      if (character === '"' && content[index + 1] === '"') {
        field += '"'
        index += 1
      } else if (character === '"') {
        insideQuotes = false
        afterClosingQuote = true
      } else {
        field += character
      }
      continue
    }

    if (
      afterClosingQuote
      && character !== delimiter
      && character !== '\r'
      && character !== '\n'
    ) {
      throw new Error('El CSV contiene texto después de cerrar un campo entrecomillado.')
    }

    if (character === '"') {
      if (field.length > 0) {
        throw new Error('El CSV contiene comillas dentro de un campo no entrecomillado.')
      }
      insideQuotes = true
    } else if (character === delimiter) {
      record.push(field)
      field = ''
      afterClosingQuote = false
    } else if (character === '\r' || character === '\n') {
      record.push(field)
      if (record.some(value => value.trim() !== '')) {
        records.push(record)
      }
      record = []
      field = ''
      afterClosingQuote = false
      if (character === '\r' && content[index + 1] === '\n') {
        index += 1
      }
    } else {
      field += character
    }
  }

  if (insideQuotes) {
    throw new Error('El CSV contiene un campo con comillas sin cerrar.')
  }

  record.push(field)
  if (record.some(value => value.trim() !== '')) {
    records.push(record)
  }

  return records
}

function parseCsv(content) {
  let parseError
  const candidates = DELIMITERS.flatMap(delimiter => {
    let records
    try {
      records = parseRecords(content, delimiter)
    } catch (error) {
      if (!parseError && error instanceof Error) {
        parseError = error
      }
      return []
    }

    const columnCounts = records.map(record => record.length)
    const columnCountFrequencies = new Map()
    columnCounts.forEach(count => {
      columnCountFrequencies.set(count, (columnCountFrequencies.get(count) ?? 0) + 1)
    })
    const mostCommonCount = Math.max(0, ...columnCountFrequencies.values())
    const mostCommonColumnCount = Math.max(
      1,
      ...Array.from(columnCountFrequencies.entries())
        .filter(([, frequency]) => frequency === mostCommonCount)
        .map(([count]) => count),
    )
    const multiColumnCount = columnCounts.filter(count => count > 1).length

    return [{
      delimiter,
      records,
      score: multiColumnCount * 1000 + mostCommonCount * 10 + mostCommonColumnCount / 100,
    }]
  })

  if (candidates.length === 0) {
    throw parseError ?? new Error('No se pudo interpretar el formato CSV.')
  }

  return candidates.reduce((best, candidate) => candidate.score > best.score ? candidate : best)
}

function delimiterName(delimiter) {
  if (delimiter === ',') return 'coma'
  if (delimiter === ';') return 'punto y coma'
  if (delimiter === '\t') return 'tabulación'
  return 'barra vertical'
}

function ImportacionPage() {
  const inputRef = useRef(null)
  const readIdRef = useRef(0)
  const [selectedFile, setSelectedFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [message, setMessage] = useState('')
  const [messageType, setMessageType] = useState('status')
  const previewRows = preview?.rows.slice(0, 5) ?? []
  const hasExtraFields = Boolean(preview && previewRows.some(row => row.length > preview.headers.length))
  const hasUnevenRows = Boolean(preview && previewRows.some(row => row.length !== preview.headers.length))

  async function handleFileChange(event) {
    const file = event.currentTarget.files?.[0]
    if (!file) return

    const readId = readIdRef.current + 1
    readIdRef.current = readId
    setSelectedFile(null)
    setPreview(null)

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setMessage('El archivo debe tener la extensión .csv.')
      setMessageType('error')
      event.currentTarget.value = ''
      return
    }

    setSelectedFile(file)
    setMessage('Leyendo el archivo localmente…')
    setMessageType('status')

    let content
    try {
      content = await file.text()
    } catch {
      if (readId !== readIdRef.current) return
      setMessage('No se pudo leer el archivo. Prueba con otro archivo CSV.')
      setMessageType('error')
      return
    }

    if (readId !== readIdRef.current) return

    const normalizedContent = content.replace(/^\uFEFF/, '')
    if (!normalizedContent.trim()) {
      setMessage('El archivo está vacío o no contiene filas con datos.')
      setMessageType('error')
      return
    }

    try {
      const parsed = parseCsv(normalizedContent)
      if (parsed.records.length === 0) {
        setMessage('El archivo está vacío o no contiene filas con datos.')
        setMessageType('error')
        return
      }

      const [headers, ...rows] = parsed.records
      setPreview({
        headers,
        rows,
        delimiter: parsed.delimiter,
      })
      setMessage('Lectura local completada. No se enviaron datos al servidor.')
      setMessageType('success')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'No se pudo interpretar el archivo CSV.')
      setMessageType('error')
    }
  }

  function removeFile() {
    readIdRef.current += 1
    setSelectedFile(null)
    setPreview(null)
    setMessage('Archivo quitado. Puedes seleccionar otro archivo.')
    setMessageType('status')
    if (inputRef.current) {
      inputRef.current.value = ''
      inputRef.current.focus()
    }
  }

  return (
    <Panel title="Importación masiva CSV">
      <div className="upload">
        <div className="upload-icon" aria-hidden="true">⇧</div>
        <h3>Preparar archivo CSV</h3>
        <p>Selecciona un archivo para leerlo localmente y revisar una vista previa. El contenido no se envía al servidor.</p>

        <label className="csv-file-label" htmlFor="csv-file">Seleccionar archivo CSV</label>
        <input
          ref={inputRef}
          id="csv-file"
          type="file"
          accept=".csv,text/csv"
          onChange={handleFileChange}
          aria-describedby="csv-format-help"
        />
        <small id="csv-format-help">Se valida la extensión .csv. El formato definitivo está pendiente de acuerdo con el equipo.</small>

        {message && (
          <p className={`csv-message csv-message-${messageType}`} role={messageType === 'error' ? 'alert' : 'status'}>
            {message}
          </p>
        )}

        {selectedFile && (
          <div className="csv-selected-file">
            <span>Archivo seleccionado: <strong>{selectedFile.name}</strong></span>
            <button type="button" className="csv-remove-button" onClick={removeFile}>
              Quitar archivo
            </button>
          </div>
        )}
      </div>

      {preview && (
        <section className="csv-preview" aria-labelledby="csv-preview-title">
          <h3 id="csv-preview-title">Vista previa del contenido</h3>
          <p className="csv-preview-note">
            La primera fila se muestra provisionalmente como encabezados. Separador detectado: {delimiterName(preview.delimiter)}.
          </p>
          <p className="csv-row-count" aria-live="polite">
            Filas de datos detectadas (sin contar la primera fila): <strong>{preview.rows.length}</strong>
          </p>
          {hasUnevenRows && (
            <p className="csv-preview-note">
              Algunas filas no coinciden con la cantidad de encabezados. Los valores adicionales se muestran como campos sin encabezado y los faltantes quedan vacíos.
            </p>
          )}

          {preview.rows.length > 0 ? (
            <div className="csv-table-wrap">
              <table className="csv-table">
                <caption>Primeras 5 filas de datos</caption>
                <thead>
                  <tr>
                    {preview.headers.map((header, index) => (
                      <th key={`${header}-${index}`} scope="col">{header}</th>
                    ))}
                    {hasExtraFields && <th scope="col">Valores sin encabezado</th>}
                  </tr>
                </thead>
                <tbody>
                  {previewRows.map((row, rowIndex) => (
                    <tr key={rowIndex}>
                      {preview.headers.map((_, columnIndex) => (
                        <td key={columnIndex}>{row[columnIndex] ?? ''}</td>
                      ))}
                      {hasExtraFields && (
                        <td>
                          {row.length > preview.headers.length && (
                            <ul className="csv-extra-values">
                              {row.slice(preview.headers.length).map((value, index) => (
                                <li key={index}>{value}</li>
                              ))}
                            </ul>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="csv-no-rows">Se detectaron encabezados, pero no hay filas de datos para mostrar.</p>
          )}

          <p className="csv-local-warning">
            Vista previa local únicamente. Todavía no existe importación real ni guardado en PostgreSQL.
          </p>
        </section>
      )}
    </Panel>
  )
}

export default ImportacionPage
