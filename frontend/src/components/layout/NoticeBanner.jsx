function NoticeBanner({ message, onDismiss }) {
  return (
    <div className="notice" role="status">
      <span aria-hidden="true">ⓘ</span>
      <span>{message}</span>
      <button type="button" aria-label="Cerrar aviso" onClick={onDismiss}>×</button>
    </div>
  )
}

export default NoticeBanner
