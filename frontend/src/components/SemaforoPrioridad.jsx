const colors = { baja: "green", media: "yellow", alta: "red", sin_datos: "gray" };
export default function SemaforoPrioridad({ priority, t }) {
  const key = priority || "sin_datos";
  return <div className={`priority-card ${colors[key] || "gray"}`} role="status"><span className="priority-indicator" aria-hidden="true"/><div><span className="eyebrow">{t("priority")}</span><h2>{t(`priorityText.${key}`)}</h2></div></div>;
}
