import { Fragment } from 'react'
import { Eye, Pencil, Trash2 } from 'lucide-react'

export default function PeopleTable({ people, pendingDeleteId, viewedPersonId, personPlants, onViewPlants, onEdit, onDelete, onCancelDelete, onConfirmDelete }) {
  return (
    <div className="people-table-wrap">
      <table className="people-table">
        <thead><tr><th scope="col">No.</th><th scope="col">Full Name</th><th scope="col">Email Address</th><th scope="col">Plants</th><th scope="col">Actions</th></tr></thead>
        <tbody>
          {people.map((person, index) => (
            <Fragment key={person.id}><tr>
              <td data-label="No.">{index + 1}</td>
              <td data-label="Full Name" className="person-name-cell">{person.name}</td>
              <td data-label="Email Address">{person.email}</td>
              <td data-label="Plants">{person.plant_count}</td>
              <td data-label="Actions">
                {pendingDeleteId === person.id ? (
                  <div className="person-delete-confirm" role="group" aria-label={`Delete ${person.name}?`}>
                    <span>Delete {person.name}?</span>
                    <button type="button" onClick={onCancelDelete}>Cancel</button>
                    <button className="danger-button" type="button" onClick={() => onConfirmDelete(person.id)}>Confirm Delete</button>
                  </div>
                ) : (
                  <div className="person-actions">
                    <button type="button" onClick={() => onViewPlants(person.id)} aria-label={`View ${person.name}'s plants`}><Eye size={15} aria-hidden="true" /> {viewedPersonId === person.id ? 'Hide Plants' : 'View Plants'}</button>
                    <button type="button" onClick={() => onEdit(person)} aria-label={`Edit ${person.name}`}><Pencil size={15} aria-hidden="true" /> Edit</button>
                    <button type="button" onClick={() => onDelete(person.id)} aria-label={`Delete ${person.name}`}><Trash2 size={15} aria-hidden="true" /> Delete</button>
                  </div>
                )}
              </td>
            </tr>{viewedPersonId === person.id && <tr className="person-plants-row"><td colSpan="5" data-label="Plants">{personPlants.length === 0 ? 'No plants added yet.' : <ul>{personPlants.map(plant => <li key={plant.id}>{plant.name} · {plant.type}</li>)}</ul>}</td></tr>}</Fragment>
          ))}
        </tbody>
      </table>
    </div>
  )
}
