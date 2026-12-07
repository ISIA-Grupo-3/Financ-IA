export default function Vacio({ titulo, children }) {
  return (
    <div className="vacio">
      <h2>{titulo}</h2>
      {children ? <p>{children}</p> : null}
    </div>
  )
}
