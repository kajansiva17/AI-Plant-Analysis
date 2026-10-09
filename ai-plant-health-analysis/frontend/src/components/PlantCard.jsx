import { MapPin, Pencil, ScanSearch, Trash2, Eye } from 'lucide-react'

export default function PlantCard({ plant, expanded, deletePending, onView, onEdit, onDelete, onCancelDelete, onConfirmDelete, onCheck }) {
  return (
    <article className="collection-card">
      <div className="collection-card-top">
        <span className="collection-icon" aria-hidden="true">✿</span>
        <span className="plant-type-pill">{plant.type}</span>
      </div>
      <h3>{plant.name}</h3>
      <p className="plant-owner">Owner: {plant.owner_name || 'Unassigned'}</p>
      {plant.location && <p className="plant-location"><MapPin size={15} aria-hidden="true" /> {plant.location}</p>}
      {plant.notes && <p className="plant-notes">{plant.notes}</p>}
      {expanded && <div className="plant-details"><strong>Plant overview</strong><dl><div><dt>Name</dt><dd>{plant.name}</dd></div><div><dt>Owner</dt><dd>{plant.owner_name || 'Unassigned'}</dd></div><div><dt>Type</dt><dd>{plant.type}</dd></div><div><dt>Location</dt><dd>{plant.location || 'Not provided'}</dd></div><div><dt>Notes</dt><dd>{plant.notes || 'No notes yet'}</dd></div></dl></div>}
      <div className="plant-actions">
        <button type="button" onClick={onView}><Eye size={15} />{expanded ? 'Hide Details' : 'View Plant'}</button>
        <button type="button" onClick={onEdit}><Pencil size={15} />Edit Plant</button>
        <button type="button" onClick={onDelete}><Trash2 size={15} />Delete Plant</button>
        <button className="check-action" type="button" onClick={onCheck}><ScanSearch size={15} />Check Plant Health</button>
      </div>
      {deletePending && <div className="delete-confirm" role="group" aria-label={`Delete ${plant.name}?`}><span>Delete this plant from your collection?</span><div><button type="button" onClick={onCancelDelete}>Keep Plant</button><button className="delete-confirm-button" type="button" onClick={onConfirmDelete}>Yes, Delete</button></div></div>}
    </article>
  )
}
