import { useState } from 'react'
import { NotebookPen, Plus, Sprout } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import PlantCard from '../components/PlantCard.jsx'
import { plantTypes } from '../plantTypes.js'
import { loadPlants, savePlants } from '../services/plantStorage.js'

const emptyForm = { name: '', type: '', location: '', notes: '' }

function validate(form) {
  const errors = {}
  if (!form.name) errors.name = 'Please enter a plant name.'
  if (!form.type) errors.type = 'Please select a plant type.'
  if (form.name.length > 100) errors.name = 'Use 100 characters or fewer.'
  if (form.location.length > 150) errors.location = 'Use 150 characters or fewer.'
  if (form.notes.length > 1000) errors.notes = 'Use 1,000 characters or fewer.'
  return errors
}

export default function MyPlant() {
  const navigate = useNavigate()
  const [plants, setPlants] = useState(loadPlants)
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [viewedId, setViewedId] = useState(null)
  const [pendingDeleteId, setPendingDeleteId] = useState(null)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState('')

  function change(event) {
    const { name, value } = event.target
    setForm(current => ({ ...current, [name]: value }))
    setErrors(current => ({ ...current, [name]: '' }))
  }

  function cancel() {
    setForm(emptyForm)
    setEditingId(null)
    setErrors({})
    setMessage('')
  }

  function submit(event) {
    event.preventDefault()
    const trimmed = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim()]))
    const nextErrors = validate(trimmed)
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length) return

    const nextPlants = editingId
      ? plants.map(plant => plant.id === editingId ? { ...plant, ...trimmed } : plant)
      : [{ id: window.crypto?.randomUUID?.() || `plant-${Date.now()}-${Math.random().toString(36).slice(2)}`, ...trimmed }, ...plants]

    if (!savePlants(nextPlants)) {
      setMessage('Your browser could not save this plant. Please check storage settings and try again.')
      return
    }
    setPlants(nextPlants)
    setMessage(editingId ? 'Plant updated.' : 'Plant added to your collection.')
    setEditingId(null)
    setForm(emptyForm)
    setErrors({})
  }

  function edit(plant) {
    setEditingId(plant.id)
    setForm({ name: plant.name, type: plant.type, location: plant.location, notes: plant.notes })
    setErrors({})
    setMessage('')
    document.getElementById('plant-editor')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  function remove(plant) {
    const nextPlants = plants.filter(item => item.id !== plant.id)
    if (!savePlants(nextPlants)) {
      setMessage('Your browser could not delete this plant. Please try again.')
      return
    }
    setPlants(nextPlants)
    setPendingDeleteId(null)
    if (editingId === plant.id) cancel()
    if (viewedId === plant.id) setViewedId(null)
    setMessage(`${plant.name} was deleted.`)
  }

  return (
    <main>
      <section className="page-hero" aria-labelledby="plants-heading">
        <div className="shell page-hero-inner">
          <span className="section-kicker">YOUR LITTLE GARDEN</span>
          <h1 id="plants-heading">My Plant</h1>
          <p>Keep your plant details together and check their health whenever you need to.</p>
        </div>
      </section>
      <div className="shell page-content">
        <section id="plant-editor" className="form-card collection-form" aria-labelledby="editor-heading">
          <div className="form-heading"><div><span className="section-kicker">PLANT COLLECTION</span><h2 id="editor-heading">{editingId ? 'Edit your plant' : 'Add a plant'}</h2><p>A few details make it easier to care for each plant.</p></div><span className="form-badge"><NotebookPen size={22} aria-hidden="true" /></span></div>
          <form onSubmit={submit} noValidate>
            <div className="form-grid">
              <div className="field"><label htmlFor="saved-name">Plant name <span>*</span></label><input id="saved-name" name="name" value={form.name} onChange={change} maxLength="100" placeholder="e.g. Tomato" aria-invalid={!!errors.name} /><small className="field-error">{errors.name}</small></div>
              <div className="field"><label htmlFor="saved-type">Plant type <span>*</span></label><select id="saved-type" name="type" value={form.type} onChange={change} aria-invalid={!!errors.type}><option value="">Select a type</option>{plantTypes.map(type => <option key={type}>{type}</option>)}</select><small className="field-error">{errors.type}</small></div>
              <div className="field"><label htmlFor="saved-location">Location <em>Optional</em></label><input id="saved-location" name="location" value={form.location} onChange={change} maxLength="150" placeholder="e.g. Jaffna, Sri Lanka" aria-invalid={!!errors.location} /><small className="field-error">{errors.location}</small></div>
              <div className="field"><label htmlFor="saved-notes">Notes <em>Optional</em></label><textarea id="saved-notes" name="notes" rows="3" value={form.notes} onChange={change} maxLength="1000" placeholder="e.g. Grows near the kitchen window" aria-invalid={!!errors.notes} /><small className="field-error">{errors.notes}</small></div>
            </div>
            <div className="form-footer"><p>* Required fields</p><div className="form-buttons"><button className="cancel-button" type="button" onClick={cancel}>Cancel</button><button type="submit"><Plus size={17} aria-hidden="true" /> {editingId ? 'Save Changes' : 'Add Plant'}</button></div></div>
          </form>
          {message && <p className="collection-message" role={message.includes('could not') ? 'alert' : 'status'}>{message}</p>}
        </section>

        <section className="collection-section" aria-labelledby="collection-heading">
          <div className="collection-heading"><div><span className="section-kicker">GROWING WITH YOU</span><h2 id="collection-heading">My plant collection</h2></div><span className="collection-count">{plants.length} {plants.length === 1 ? 'plant' : 'plants'}</span></div>
          {plants.length === 0 ? <div className="empty-collection"><Sprout size={38} aria-hidden="true" /><h3>Your collection starts here</h3><p>Add your first plant above to keep its details close at hand.</p></div> :
            <div className="collection-grid">{plants.map(plant => <PlantCard key={plant.id} plant={plant} expanded={viewedId === plant.id} deletePending={pendingDeleteId === plant.id} onView={() => setViewedId(current => current === plant.id ? null : plant.id)} onEdit={() => edit(plant)} onDelete={() => setPendingDeleteId(plant.id)} onCancelDelete={() => setPendingDeleteId(null)} onConfirmDelete={() => remove(plant)} onCheck={() => navigate('/plant-check', { state: { plant } })} />)}</div>}
        </section>
      </div>
    </main>
  )
}
